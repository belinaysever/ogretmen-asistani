"""Rubrik, ödev, teslim, değerlendirme taslağı ve not kesinleştirme (rapor §5b, §7 aşama 4)."""
from datetime import datetime, timezone

from fastapi import APIRouter, Depends, HTTPException
from sqlalchemy.orm import Session

from app.agents.base import AjanHatasi, VeriIzniYok
from app.agents.degerlendirme_ajani import DegerlendirmeAjani
from app.api.deps import Aktor, yetki_gerekli
from app.core.config import settings
from app.core.guvenlik import llm_hiz_siniri
from app.core.roles import Rol, Yetki
from app.db.session import get_db
from app.llm.base import get_llm
from app.models import (
    Ders, DersKaydi, Kazanim, NotKaydi, Odev, Ogrenci, OgrenciKaydi, Rubrik, RubrikOlcutu, Taslak,
    TaslakDurumu, Teslim,
)
from app.schemas.ders import KesinlestirIn, OdevIn, OdevOut, RubrikIn, RubrikOut, TeslimIn
from app.schemas.taslak import TaslakOut
from app.services import denetim, erisim
from app.services.veri_kalitesi import ders_veri_kalitesi_raporu

router = APIRouter(tags=["ödevler ve değerlendirme"])


def _ogretmen_odevi(db: Session, aktor: Aktor, odev_id: int) -> Odev:
    odev = db.get(Odev, odev_id)
    if odev is None:
        raise HTTPException(404, "Ödev bulunamadı")
    erisim.ders_ogretmeni(db, aktor, odev.ders_id)
    return odev


def _ogretmen_teslimi(db: Session, aktor: Aktor, teslim_id: int) -> tuple[Teslim, Odev]:
    teslim = db.get(Teslim, teslim_id)
    if teslim is None:
        raise HTTPException(404, "Teslim bulunamadı")
    return teslim, _ogretmen_odevi(db, aktor, teslim.odev_id)


def _son_degerlendirme(db: Session, teslim_id: int) -> Taslak | None:
    return (db.query(Taslak).filter_by(gorev="degerlendirme", hedef_tur="teslim", hedef_id=teslim_id)
            .order_by(Taslak.id.desc()).first())


@router.get("/dersler/{ders_id}/rubrikler", response_model=list[RubrikOut])
def rubrikler(ders_id: int, aktor: Aktor = Depends(yetki_gerekli(Yetki.ODEV_OLUSTUR)),
              db: Session = Depends(get_db)):
    erisim.ders_ogretmeni(db, aktor, ders_id)
    return db.query(Rubrik).filter_by(ders_id=ders_id).all()


@router.get("/dersler/{ders_id}/veri-kalitesi")
def veri_kalitesi(
    ders_id: int,
    aktor: Aktor = Depends(yetki_gerekli(Yetki.ODEV_OLUSTUR)),
    db: Session = Depends(get_db),
):
    """Eksik ve tutarsız rubrik/not alanlarını raporlar (rapor §6a(v))."""
    erisim.ders_ogretmeni(db, aktor, ders_id)
    return ders_veri_kalitesi_raporu(db, ders_id)


@router.post("/dersler/{ders_id}/rubrikler", response_model=RubrikOut, status_code=201)
def rubrik_olustur(ders_id: int, veri: RubrikIn, aktor: Aktor = Depends(yetki_gerekli(Yetki.ODEV_OLUSTUR)),
                   db: Session = Depends(get_db)):
    erisim.ders_ogretmeni(db, aktor, ders_id)
    r = Rubrik(ad=veri.ad, ders_id=ders_id,
               olcutler=[RubrikOlcutu(**o.model_dump()) for o in veri.olcutler])
    db.add(r)
    db.commit()
    denetim.kaydet(db, "rubrik_olustur", aktor.rol, aktor.kullanici_id, hedef=f"rubrik:{r.id}")
    return r


@router.get("/dersler/{ders_id}/odevler", response_model=list[OdevOut])
def odevler(ders_id: int, aktor: Aktor = Depends(yetki_gerekli(Yetki.ODEV_OLUSTUR)),
            db: Session = Depends(get_db)):
    erisim.ders_ogretmeni(db, aktor, ders_id)
    return db.query(Odev).filter_by(ders_id=ders_id).order_by(Odev.id.desc()).all()


@router.post("/dersler/{ders_id}/odevler", response_model=OdevOut, status_code=201)
def odev_olustur(ders_id: int, veri: OdevIn, aktor: Aktor = Depends(yetki_gerekli(Yetki.ODEV_OLUSTUR)),
                 db: Session = Depends(get_db)):
    erisim.ders_ogretmeni(db, aktor, ders_id)
    rubrik = db.get(Rubrik, veri.rubrik_id)
    if rubrik is None or rubrik.ders_id != ders_id:
        raise HTTPException(422, "Rubrik bu derse ait değil")
    if veri.kazanim_id:
        k = db.get(Kazanim, veri.kazanim_id)
        if k is None or k.ders_id != ders_id:
            raise HTTPException(422, "Kazanım bu derse ait değil")
    odev = Odev(ders_id=ders_id, **veri.model_dump())
    db.add(odev)
    db.commit()
    denetim.kaydet(db, "odev_olustur", aktor.rol, aktor.kullanici_id, hedef=f"odev:{odev.id}")
    return odev


@router.get("/odevler/{odev_id}/teslimler")
def teslimler(odev_id: int, aktor: Aktor = Depends(yetki_gerekli(Yetki.DEGERLENDIRME_TASLAGI_OLUSTUR)),
              db: Session = Depends(get_db)):
    _ogretmen_odevi(db, aktor, odev_id)
    sonuc = []
    for t, takma in (db.query(Teslim, Ogrenci.takma_kimlik).join(Ogrenci, Ogrenci.id == Teslim.ogrenci_id)
                     .filter(Teslim.odev_id == odev_id).order_by(Ogrenci.takma_kimlik)):
        taslak = _son_degerlendirme(db, t.id)
        not_ = db.query(NotKaydi).filter_by(teslim_id=t.id).first()
        sonuc.append({
            "id": t.id, "ogrenci": takma, "yanit": t.yanit, "tarih": t.tarih,
            "taslak": {
                "id": taslak.id, "durum": taslak.durum, "belirsiz": taslak.belirsiz,
                "toplam_oneri": taslak.taslak_metni.get("toplam_oneri"),
                "olcut_puanlari": [
                    {"id": o.get("id"), "olcut": o.get("olcut"),
                     "puan": o.get("puan_onerisi"), "max_puan": o.get("max_puan")}
                    for o in taslak.taslak_metni.get("olcutler", [])
                ],
            } if taslak else None,
            "not": {"puan": not_.puan, "tarih": not_.tarih} if not_ else None,
        })
    return sonuc


@router.post("/odevler/{odev_id}/teslim", status_code=201)
def teslim_et(odev_id: int, veri: TeslimIn, aktor: Aktor = Depends(yetki_gerekli(Yetki.ODEV_TESLIM_ET)),
              db: Session = Depends(get_db)):
    odev = db.get(Odev, odev_id)
    if odev is None:
        raise HTTPException(404, "Ödev bulunamadı")
    erisim.ders_uyesi(db, aktor, odev.ders_id)
    ogr = erisim.aktor_ogrencisi(db, aktor)
    teslim = db.query(Teslim).filter_by(odev_id=odev_id, ogrenci_id=ogr.id).first()
    if teslim and db.query(NotKaydi).filter_by(teslim_id=teslim.id).first():
        raise HTTPException(409, "Not kesinleşmiş; teslim değiştirilemez")
    simdi = datetime.now(timezone.utc).replace(tzinfo=None)
    yanit_degisti = False
    if teslim:
        yanit_degisti = teslim.yanit != veri.yanit
        teslim.yanit = veri.yanit
        teslim.tarih = simdi
    else:
        teslim = Teslim(odev_id=odev_id, ogrenci_id=ogr.id, yanit=veri.yanit, tarih=simdi)
        db.add(teslim)
        db.flush()

    # Teslim zamanlamasını öğrenci takip kayıtlarına işle (analiz/rapor ajanı buradan okur)
    son_tarih = odev.son_teslim_tarihi
    if son_tarih and son_tarih.tzinfo:
        son_tarih = son_tarih.astimezone(timezone.utc).replace(tzinfo=None)
    teslim_durumu = "gec" if (son_tarih and simdi > son_tarih) else "zamaninda"
    kayit = db.query(OgrenciKaydi).filter_by(kaynak_teslim_id=teslim.id, tur="teslim").first()
    if kayit:
        kayit.tarih = simdi
        kayit.deger = teslim_durumu
    else:
        db.add(OgrenciKaydi(
            ogrenci_id=ogr.id, ders_id=odev.ders_id, tarih=simdi,
            tur="teslim", deger=teslim_durumu, kaynak_teslim_id=teslim.id,
        ))

    if yanit_degisti:
        eski_taslak = _son_degerlendirme(db, teslim.id)
        if eski_taslak and eski_taslak.durum in (
            TaslakDurumu.ONAY_BEKLIYOR, TaslakDurumu.DUZENLENDI, TaslakDurumu.ONAYLANDI
        ):
            uyari = "Öğrenci bu taslaktan sonra teslim yanıtını güncelledi; yeniden değerlendirme önerilir."
            mevcut_uyarilar = list(eski_taslak.uyarilar or [])
            if uyari not in mevcut_uyarilar:
                mevcut_uyarilar.insert(0, uyari)
                eski_taslak.uyarilar = mevcut_uyarilar
            eski_taslak.belirsiz = True

    db.commit()
    denetim.kaydet(db, "odev_teslim", aktor.rol, aktor.kullanici_id, hedef=f"teslim:{teslim.id}")
    return {"id": teslim.id}


def _teslim_taslagi_uret(
    db: Session, aktor: Aktor, teslim: Teslim, odev: Odev,
    rubrik: Rubrik, kazanim: Kazanim | None, ders: Ders | None,
) -> Taslak:
    llm_hiz_siniri.kontrol_ve_kaydet(f"u:{aktor.kullanici_id}", settings.llm_rate_limit_dakika)
    llm = get_llm()
    ajan = DegerlendirmeAjani(llm)
    sonuc = ajan.calistir({
        "yanit": teslim.yanit, "odev_basligi": odev.baslik,
        "sinif": ders.sinif if ders else 5,
        "kazanim": kazanim.kazanim_metni if kazanim else "",
        "olcutler": [{"id": o.id, "olcut": o.olcut, "agirlik": o.agirlik, "max_puan": o.max_puan,
                      "aciklama": o.aciklama} for o in rubrik.olcutler],
    })
    uyarilar = ([ajan.yedek_uyarisi] if ajan.yedek_uyarisi else []) + list(sonuc.uyarilar)
    taslak = Taslak(
        gorev="degerlendirme", ders_id=odev.ders_id, hedef_tur="teslim", hedef_id=teslim.id,
        taslak_metni=sonuc.taslak, uyarilar=uyarilar,
        belirsiz=sonuc.belirsiz or bool(ajan.yedek_uyarisi),
        olusturan_ajan=ajan.ad, model=llm.name, olusturan_id=aktor.kullanici_id,
    )
    db.add(taslak)
    db.flush()
    return taslak


@router.post("/teslimler/{teslim_id}/degerlendirme-taslagi", response_model=TaslakOut, status_code=201)
def degerlendirme_taslagi(
    teslim_id: int, aktor: Aktor = Depends(yetki_gerekli(Yetki.DEGERLENDIRME_TASLAGI_OLUSTUR)),
    db: Session = Depends(get_db),
):
    teslim, odev = _ogretmen_teslimi(db, aktor, teslim_id)
    rubrik = db.get(Rubrik, odev.rubrik_id)
    kazanim = db.get(Kazanim, odev.kazanim_id) if odev.kazanim_id else None
    ders = db.get(Ders, odev.ders_id)
    try:
        taslak = _teslim_taslagi_uret(db, aktor, teslim, odev, rubrik, kazanim, ders)
    except AjanHatasi as e:
        denetim.kaydet(db, "degerlendirme_taslagi", aktor.rol, aktor.kullanici_id,
                       hedef=f"teslim:{teslim_id}", sonuc="reddedildi", ayrinti={"neden": str(e)})
        raise HTTPException(403 if isinstance(e, VeriIzniYok) else 502, str(e)) from e
    db.commit()
    denetim.kaydet(db, "degerlendirme_taslagi", aktor.rol, aktor.kullanici_id, hedef=f"taslak:{taslak.id}")
    return taslak


@router.post("/odevler/{odev_id}/toplu-degerlendirme-taslagi")
def toplu_degerlendirme_taslagi(
    odev_id: int,
    aktor: Aktor = Depends(yetki_gerekli(Yetki.DEGERLENDIRME_TASLAGI_OLUSTUR)),
    db: Session = Depends(get_db),
):
    """Ödevde henüz taslağı olmayan (veya son taslağı reddedilmiş, kesin notu bulunmayan) teslimler için toplu taslak üretir."""
    odev = _ogretmen_odevi(db, aktor, odev_id)
    rubrik = db.get(Rubrik, odev.rubrik_id)
    kazanim = db.get(Kazanim, odev.kazanim_id) if odev.kazanim_id else None
    ders = db.get(Ders, odev.ders_id)

    tum_teslimler = db.query(Teslim).filter_by(odev_id=odev_id).order_by(Teslim.id).all()
    adaylar: list[Teslim] = []
    atlanan = 0
    for t in tum_teslimler:
        if db.query(NotKaydi).filter_by(teslim_id=t.id).first():
            atlanan += 1
            continue
        son = _son_degerlendirme(db, t.id)
        if son and son.durum != TaslakDurumu.REDDEDILDI:
            atlanan += 1
            continue
        adaylar.append(t)

    taslak_idleri: list[int] = []
    try:
        for t in adaylar:
            taslak = _teslim_taslagi_uret(db, aktor, t, odev, rubrik, kazanim, ders)
            taslak_idleri.append(taslak.id)
    except AjanHatasi as e:
        db.rollback()
        denetim.kaydet(db, "toplu_degerlendirme_taslagi", aktor.rol, aktor.kullanici_id,
                       hedef=f"odev:{odev_id}", sonuc="reddedildi", ayrinti={"neden": str(e)})
        raise HTTPException(403 if isinstance(e, VeriIzniYok) else 502, str(e)) from e

    db.commit()
    denetim.kaydet(
        db, "toplu_degerlendirme_taslagi", aktor.rol, aktor.kullanici_id, hedef=f"odev:{odev_id}",
        ayrinti={"uretilen": len(taslak_idleri), "atlanan": atlanan, "taslak_idleri": taslak_idleri},
    )
    return {"uretilen_sayisi": len(taslak_idleri), "atlanan_sayisi": atlanan, "taslak_idleri": taslak_idleri}


@router.post("/teslimler/{teslim_id}/kesinlestir")
def not_kesinlestir(teslim_id: int, veri: KesinlestirIn,
                    aktor: Aktor = Depends(yetki_gerekli(Yetki.NOT_KESINLESTIR)),
                    db: Session = Depends(get_db)):
    """Model çıktısı otomatik resmî not olamaz: öğretmen puanı ve açık onayı ayrıca verir."""
    teslim, odev = _ogretmen_teslimi(db, aktor, teslim_id)
    if not veri.onay:
        raise HTTPException(422, "Notu kesinleştirmek için açık onay (onay=true) gerekli")
    taslak = _son_degerlendirme(db, teslim_id)
    if taslak and taslak.durum not in (TaslakDurumu.ONAYLANDI, TaslakDurumu.REDDEDILDI):
        raise HTTPException(409, "Önce değerlendirme taslağını onaylayın veya reddedin")
    not_ = db.query(NotKaydi).filter_by(teslim_id=teslim_id).first()
    onceki = not_.puan if not_ else None
    if not_:
        not_.puan, not_.olcut_puanlari, not_.kesinlestiren_id = veri.puan, veri.olcut_puanlari, aktor.kullanici_id
        not_kaydi = (
            db.query(OgrenciKaydi).filter_by(kaynak_teslim_id=teslim.id, tur="not").first()
            or db.query(OgrenciKaydi).filter_by(
                ogrenci_id=teslim.ogrenci_id, ders_id=odev.ders_id, tur="not", tarih=teslim.tarih
            ).first()
        )
        if not_kaydi:
            not_kaydi.deger = str(veri.puan)
            not_kaydi.kaynak_teslim_id = teslim.id
        else:
            db.add(OgrenciKaydi(
                ogrenci_id=teslim.ogrenci_id, ders_id=odev.ders_id, tarih=teslim.tarih,
                tur="not", deger=str(veri.puan), kaynak_teslim_id=teslim.id,
            ))
    else:
        db.add(NotKaydi(teslim_id=teslim_id, puan=veri.puan, olcut_puanlari=veri.olcut_puanlari,
                        kesinlestiren_id=aktor.kullanici_id))
        # Kesinleşen not öğrenci takip kayıtlarına da işlenir (rapor ajanı buradan okur)
        db.add(OgrenciKaydi(
            ogrenci_id=teslim.ogrenci_id, ders_id=odev.ders_id, tarih=teslim.tarih,
            tur="not", deger=str(veri.puan), kaynak_teslim_id=teslim.id,
        ))
    db.commit()
    denetim.kaydet(db, "not_kesinlestir", aktor.rol, aktor.kullanici_id, hedef=f"teslim:{teslim_id}",
                   onay="onaylandi", ayrinti={"onceki": onceki, "yeni": veri.puan,
                                              "taslak_id": taslak.id if taslak else None})
    return {"teslim_id": teslim_id, "puan": veri.puan}


@router.get("/ben/odevler")
def ogrencinin_odevleri(aktor: Aktor = Depends(yetki_gerekli(Yetki.KENDI_NOTLARINI_GOR)),
                        db: Session = Depends(get_db)):
    """Öğrenci yalnız kendi teslimini, kesin notunu ve ONAYLANMIŞ geri bildirimi görür."""
    ogr = erisim.aktor_ogrencisi(db, aktor)
    if ogr is None or aktor.rol != Rol.OGRENCI:
        return []
    ders_idleri = [k.ders_id for k in db.query(DersKaydi).filter_by(ogrenci_id=ogr.id)]
    ders_adlari = {d.id: d.ad for d in db.query(Ders).filter(Ders.id.in_(ders_idleri))} if ders_idleri else {}
    sonuc = []
    for odev in db.query(Odev).filter(Odev.ders_id.in_(ders_idleri)).order_by(Odev.id.desc()):
        teslim = db.query(Teslim).filter_by(odev_id=odev.id, ogrenci_id=ogr.id).first()
        not_ = db.query(NotKaydi).filter_by(teslim_id=teslim.id).first() if teslim else None
        taslak = _son_degerlendirme(db, teslim.id) if teslim else None
        geri_bildirim = None
        if taslak and taslak.durum == TaslakDurumu.ONAYLANDI:
            geri_bildirim = {
                "genel": taslak.taslak_metni.get("genel_geri_bildirim"),
                "olcutler": [{"olcut": o["olcut"], "gerekce": o["gerekce"]}
                             for o in taslak.taslak_metni["olcutler"]],
            }
        sonuc.append({
            "odev": {
                "id": odev.id, "baslik": odev.baslik, "aciklama": odev.aciklama,
                "ders_id": odev.ders_id, "ders_ad": ders_adlari.get(odev.ders_id, ""),
                "son_teslim_tarihi": odev.son_teslim_tarihi,
            },
            "teslim": {"id": teslim.id, "yanit": teslim.yanit, "tarih": teslim.tarih} if teslim else None,
            "not": not_.puan if not_ else None,
            "geri_bildirim": geri_bildirim,
        })
    return sonuc
