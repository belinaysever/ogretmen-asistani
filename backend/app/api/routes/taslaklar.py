"""Öğretmen onay kuyruğu (rapor §4 Öğretmen onayı).

Onay etkileri:
- soru taslağı onaylanırsa sorular soru havuzuna yayımlanır (SORU_YAYIMLA yetkisi)
- değerlendirme taslağı onaylanırsa geri bildirim öğrenciye görünür; NOT KESİNLEŞMEZ
- rapor taslağı onaylanırsa önizleme/dışa aktarım açılır; veliye otomatik gönderilmez
"""
from datetime import datetime, timezone

from fastapi import APIRouter, Depends, HTTPException
from sqlalchemy.orm import Session

from app.agents.degerlendirme_ajani import agirlikli_toplam
from app.agents.rapor_ajani import _sayilar
from app.api.deps import Aktor, yetki_gerekli
from app.core.roles import Yetki, yetkisi_var
from app.db.session import get_db
from app.models import Soru, Taslak, TaslakDurumu
from app.rag.metin import normalize
from app.schemas.taslak import TaslakGuncelle, TaslakOut
from app.services import denetim, erisim
from app.services.maskeleme import kisisel_veri_turleri
from app.services.onay import gecis_gecerli_mi
from app.services.pedagoji import onyargi_ve_etiket_denetle

router = APIRouter(prefix="/taslaklar", tags=["onay kuyruğu"])

ONAY_YETKISI = {
    "soru": Yetki.SORU_YAYIMLA,
    "degerlendirme": Yetki.DEGERLENDIRME_TASLAGI_OLUSTUR,
    "rapor": Yetki.RAPOR_ONAYLA,
}


@router.get("", response_model=list[TaslakOut])
def listele(
    durum: str | None = None, gorev: str | None = None,
    aktor: Aktor = Depends(yetki_gerekli(Yetki.SORU_TASLAGI_OLUSTUR)), db: Session = Depends(get_db),
):
    dersler = erisim.ogretmen_dersleri(db, aktor)
    q = db.query(Taslak).filter(
        (Taslak.ders_id.in_(dersler))
        | (Taslak.ders_id.is_(None) & (Taslak.olusturan_id == aktor.kullanici_id))
    )
    if durum:
        q = q.filter(Taslak.durum == durum)
    if gorev:
        q = q.filter(Taslak.gorev == gorev)
    return q.order_by(Taslak.id.desc()).limit(200).all()


@router.get("/{taslak_id}", response_model=TaslakOut)
def getir(
    taslak_id: int,
    aktor: Aktor = Depends(yetki_gerekli(Yetki.SORU_TASLAGI_OLUSTUR)), db: Session = Depends(get_db),
):
    return erisim.taslak_sahibi(db, aktor, taslak_id)


def _duzenlemeyi_dogrula(taslak: Taslak, yeni: dict) -> dict:
    """Öğretmen düzenlemesinde de yapı korunur; kaynak bilgisi öğretmen tarafından değiştirilemez."""
    if taslak.gorev == "soru":
        eski = taslak.taslak_metni.get("sorular", [])
        yeni_sorular = yeni.get("sorular")
        if not isinstance(yeni_sorular, list) or len(yeni_sorular) > len(eski):
            raise HTTPException(422, "sorular listesi geçersiz (yeni soru eklenemez, silinebilir)")
        kaynaklar = {q["kaynak"]["pasaj_id"]: q["kaynak"] for q in eski}
        for q in yeni_sorular:
            if not str(q.get("soru", "")).strip() or not str(q.get("cevap_anahtari", "")).strip():
                raise HTTPException(422, "Her soruda soru ve cevap_anahtari dolu olmalı")
            secenekler = [str(s).strip() for s in q.get("secenekler", []) if str(s).strip()]
            if secenekler and normalize(str(q["cevap_anahtari"])) not in map(normalize, secenekler):
                raise HTTPException(422, "Çoktan seçmeli soruda cevap anahtarı seçeneklerden biri olmalı")
            if q.get("kaynak", {}).get("pasaj_id") not in kaynaklar:
                raise HTTPException(422, "Soru kaynağı değiştirilemez")
            q["secenekler"] = secenekler
            q["kaynak"] = kaynaklar[q["kaynak"]["pasaj_id"]]
        return {**taslak.taslak_metni, "sorular": yeni_sorular}
    if taslak.gorev == "degerlendirme":
        olcutler = yeni.get("olcutler")
        eski = taslak.taslak_metni["olcutler"]
        if not isinstance(olcutler, list) or len(olcutler) != len(eski):
            raise HTTPException(422, "Rubrik ölçütleri eksiksiz olmalı")
        for o, e in zip(olcutler, eski):
            p = o.get("puan_onerisi")
            if p is None or not 0 <= float(p) <= e["max_puan"]:
                raise HTTPException(422, f"'{e['olcut']}' puanı 0-{e['max_puan']} aralığında olmalı")
            o.update({k: e[k] for k in ("id", "olcut", "agirlik", "max_puan", "aciklama")})
        return {**taslak.taslak_metni, "olcutler": olcutler,
                "toplam_oneri": agirlikli_toplam(olcutler),
                "genel_geri_bildirim": yeni.get("genel_geri_bildirim",
                                                taslak.taslak_metni["genel_geri_bildirim"])}
    if taslak.gorev == "rapor":
        veli_metni = str(yeni.get("veli_metni", "")).strip()
        if not veli_metni:
            raise HTTPException(422, "veli_metni boş olamaz")
        turler = kisisel_veri_turleri(veli_metni, taslak.taslak_metni.get("ogrenci"))
        if turler:
            raise HTTPException(
                422,
                "Veli metni kişisel veri içeriyor (" + ", ".join(turler) + "). Lütfen çıkarıp tekrar kaydedin.",
            )
        return {**taslak.taslak_metni, "veli_metni": veli_metni}
    raise HTTPException(422, "Bilinmeyen görev")


@router.patch("/{taslak_id}", response_model=TaslakOut)
def karar_ver(
    taslak_id: int, g: TaslakGuncelle,
    aktor: Aktor = Depends(yetki_gerekli(Yetki.SORU_TASLAGI_OLUSTUR)), db: Session = Depends(get_db),
):
    taslak = erisim.taslak_sahibi(db, aktor, taslak_id)
    hedef_durum = g.durum
    mevcut = taslak.durum
    if g.taslak_metni is not None and hedef_durum == TaslakDurumu.ONAYLANDI and \
            mevcut == TaslakDurumu.ONAY_BEKLIYOR:
        mevcut = TaslakDurumu.DUZENLENDI  # "düzenleyip onayla" = düzenlendi → onaylandı
    if not gecis_gecerli_mi(mevcut, hedef_durum):
        raise HTTPException(409, f"'{taslak.durum}' → '{hedef_durum}' geçişine izin yok")

    if hedef_durum == TaslakDurumu.ONAYLANDI:
        gerekli = ONAY_YETKISI[taslak.gorev]
        if not yetkisi_var(aktor.rol, gerekli):
            denetim.kaydet(db, str(gerekli), aktor.rol, aktor.kullanici_id,
                           hedef=f"taslak:{taslak.id}", sonuc="reddedildi")
            raise HTTPException(403, f"'{gerekli}' yetkisi gerekli")

    if g.taslak_metni is not None:
        taslak.taslak_metni = _duzenlemeyi_dogrula(taslak, g.taslak_metni)
        taslak.duzenleme_sayisi += 1
        if taslak.gorev == "rapor" and "ozet" in taslak.taslak_metni:
            izinli = _sayilar(str(taslak.taslak_metni["ozet"]))
            dogrulanamayan = _sayilar(taslak.taslak_metni["veli_metni"]) - izinli
            pedagoji_uyari = onyargi_ve_etiket_denetle(taslak.taslak_metni["veli_metni"])
            uyarilar = [
                u for u in (taslak.uyarilar or [])
                if not u.startswith("Veli metninde kayıtlarda karşılığı olmayan")
                and not u.startswith("Pedagojik önyargı/etiketleme uyarısı:")
            ]
            eklenecekler = []
            if dogrulanamayan:
                eklenecekler.append(
                    "Veli metninde kayıtlarda karşılığı olmayan sayılar var: "
                    + ", ".join(sorted(dogrulanamayan)) + ". Kontrol edin."
                )
            eklenecekler.extend(pedagoji_uyari)
            taslak.uyarilar = eklenecekler + uyarilar
            taslak.belirsiz = bool(dogrulanamayan) or bool(pedagoji_uyari)
        elif taslak.gorev == "degerlendirme":
            pedagoji_uyari = onyargi_ve_etiket_denetle(taslak.taslak_metni.get("genel_geri_bildirim", ""))
            uyarilar = [
                u for u in (taslak.uyarilar or [])
                if not u.startswith("Pedagojik önyargı/etiketleme uyarısı:")
            ]
            taslak.uyarilar = pedagoji_uyari + uyarilar
            if pedagoji_uyari:
                taslak.belirsiz = True
    taslak.durum = hedef_durum
    if hedef_durum in (TaslakDurumu.ONAYLANDI, TaslakDurumu.REDDEDILDI):
        taslak.karar_tarihi = datetime.now(timezone.utc).replace(tzinfo=None)

    if hedef_durum == TaslakDurumu.ONAYLANDI:
        taslak.onaylayan_id = aktor.kullanici_id
        if taslak.gorev == "soru":
            m = taslak.taslak_metni
            for q in m["sorular"]:
                soru = Soru(
                    ders_id=taslak.ders_id, kazanim_id=m.get("kazanim_id"), taslak_id=taslak.id,
                    soru_turu=m["soru_turu"], zorluk=m["zorluk"], metin=q["soru"],
                    secenekler=q.get("secenekler", []), cevap=q["cevap_anahtari"],
                    kaynak=q["kaynak"], yayimlayan_id=aktor.kullanici_id,
                )
                db.add(soru)
                db.flush()
                soru.kok_id = soru.id
    db.commit()
    denetim.kaydet(db, f"taslak_{taslak.gorev}", aktor.rol, aktor.kullanici_id,
                   hedef=f"taslak:{taslak.id}", onay=hedef_durum,
                   ayrinti={"duzenlendi": g.taslak_metni is not None, "aciklama": g.aciklama})
    return taslak
