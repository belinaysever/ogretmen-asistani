"""Soru taslağı üretimi ve yayımlanmış soru havuzu (rapor §5a, §7 aşama 3)."""
from fastapi import APIRouter, Depends, HTTPException
from pydantic import BaseModel, Field
from sqlalchemy.orm import Session

from app.agents.base import AjanHatasi, YetersizKaynak
from app.agents.soru_ajani import SORU_TURLERI, ZORLUKLAR, SoruAjani
from app.api.deps import Aktor, aktif_kullanici, yetki_gerekli
from app.core.config import settings
from app.core.guvenlik import llm_hiz_siniri
from app.core.roles import Yetki
from app.db.session import get_db
from app.llm.base import get_llm
from app.models import Kazanim, Soru, Taslak, TaslakDurumu
from app.rag.metin import normalize
from app.rag.store import depo
from app.schemas.ders import SoruIstegi, SoruOut
from app.schemas.taslak import TaslakOut
from app.services import denetim, erisim

router = APIRouter(tags=["sorular"])


@router.post("/dersler/{ders_id}/soru-taslagi", response_model=TaslakOut, status_code=201)
def soru_taslagi(
    ders_id: int, istek: SoruIstegi,
    aktor: Aktor = Depends(yetki_gerekli(Yetki.SORU_TASLAGI_OLUSTUR)), db: Session = Depends(get_db),
):
    ders = erisim.ders_ogretmeni(db, aktor, ders_id)
    if istek.soru_turu not in SORU_TURLERI or istek.zorluk not in ZORLUKLAR:
        raise HTTPException(422, f"soru_turu {sorted(SORU_TURLERI)}, zorluk {sorted(ZORLUKLAR)} olmalı")
    kazanim = db.get(Kazanim, istek.kazanim_id)
    if kazanim is None or kazanim.ders_id != ders_id:
        raise HTTPException(404, "Kazanım bu derse ait değil")

    llm_hiz_siniri.kontrol_ve_kaydet(f"u:{aktor.kullanici_id}", settings.llm_rate_limit_dakika)
    llm = get_llm()
    vdepo = depo(db)
    ajan = SoruAjani(llm, vdepo.ara)
    girdi = {
        "ders_id": ders_id, "kazanim_id": kazanim.id, "kazanim_kodu": kazanim.kod,
        "kazanim_metni": kazanim.kazanim_metni, "sinif": ders.sinif, **istek.model_dump(),
    }
    ortak = dict(gorev="soru", ders_id=ders_id, olusturan_ajan=ajan.ad, model=llm.name,
                 olusturan_id=aktor.kullanici_id)
    try:
        sonuc = ajan.calistir(girdi)
        uyarilar = ([ajan.yedek_uyarisi] if ajan.yedek_uyarisi else []) + list(sonuc.uyarilar)
        taslak = Taslak(**{**ortak, "model": llm.name}, taslak_metni=sonuc.taslak, kaynaklar=sonuc.kaynaklar,
                        uyarilar=uyarilar, belirsiz=sonuc.belirsiz or bool(ajan.yedek_uyarisi),
                        durum=TaslakDurumu.ONAY_BEKLIYOR)
    except YetersizKaynak as e:
        # Yanıtsız kalma da kaydedilir (rapor §8: "yanıtsız kalma hatası" ölçümü)
        taslak = Taslak(**ortak, taslak_metni={"girdi": istek.model_dump()}, uyarilar=[str(e)],
                        durum=TaslakDurumu.YETERSIZ_KAYNAK)
    except AjanHatasi as e:
        denetim.kaydet(db, "soru_taslagi_olustur", aktor.rol, aktor.kullanici_id,
                       hedef=f"ders:{ders_id}", sonuc="reddedildi", ayrinti={"neden": str(e)})
        raise HTTPException(502, str(e)) from e

    db.add(taslak)
    db.commit()
    denetim.kaydet(db, "soru_taslagi_olustur", aktor.rol, aktor.kullanici_id,
                   hedef=f"taslak:{taslak.id}", onay=taslak.durum,
                   ayrinti={"llm_cagri": ajan.llm_cagri_sayisi, "model": llm.name})
    return taslak


@router.get("/dersler/{ders_id}/sorular", response_model=list[SoruOut])
def soru_havuzu(ders_id: int, arsiv: bool = False, aktor: Aktor = Depends(aktif_kullanici),
                db: Session = Depends(get_db)):
    erisim.ders_ogretmeni(db, aktor, ders_id)
    q = db.query(Soru).filter_by(ders_id=ders_id)
    if not arsiv:
        q = q.filter(Soru.aktif.is_(True))
    return q.order_by(Soru.id.desc()).all()


class SoruGuncelle(BaseModel):
    metin: str = Field(min_length=5)
    secenekler: list[str] = []
    cevap: str = Field(min_length=1)
    degisiklik_notu: str = Field("", max_length=300)


def _ogretmen_sorusu(db: Session, aktor: Aktor, soru_id: int) -> Soru:
    soru = db.get(Soru, soru_id)
    if soru is None:
        raise HTTPException(404, "Soru bulunamadı")
    erisim.ders_ogretmeni(db, aktor, soru.ders_id)
    return soru


@router.put("/sorular/{soru_id}", response_model=SoruOut)
def soru_duzenle(soru_id: int, veri: SoruGuncelle,
                 aktor: Aktor = Depends(yetki_gerekli(Yetki.SORU_YAYIMLA)), db: Session = Depends(get_db)):
    """Yayımlanmış soru yerinde değişmez: yeni sürüm açılır, eskisi arşive düşer, kaynak korunur."""
    eski = _ogretmen_sorusu(db, aktor, soru_id)
    if not eski.aktif:
        raise HTTPException(409, "Yalnız güncel sürüm düzenlenebilir")
    secenekler = [s.strip() for s in veri.secenekler if s.strip()]
    if secenekler and normalize(veri.cevap) not in map(normalize, secenekler):
        raise HTTPException(422, "Cevap seçeneklerden biri olmalı")
    yeni = Soru(
        ders_id=eski.ders_id, kazanim_id=eski.kazanim_id, taslak_id=eski.taslak_id,
        soru_turu=eski.soru_turu, zorluk=eski.zorluk, metin=veri.metin.strip(), secenekler=secenekler,
        cevap=veri.cevap.strip(), kaynak=eski.kaynak, yayimlayan_id=aktor.kullanici_id,
        kok_id=eski.kok_id or eski.id, surum=eski.surum + 1, onceki_id=eski.id,
        degisiklik_notu=veri.degisiklik_notu,
    )
    eski.aktif = False
    db.add(yeni)
    db.commit()
    denetim.kaydet(db, "soru_surum", aktor.rol, aktor.kullanici_id, hedef=f"soru:{yeni.id}",
                   kaynak_surumu=f"v{eski.surum}->v{yeni.surum}", ayrinti={"onceki": eski.id})
    return yeni


@router.delete("/sorular/{soru_id}", status_code=204)
def soru_arsivle(soru_id: int, aktor: Aktor = Depends(yetki_gerekli(Yetki.SORU_YAYIMLA)),
                 db: Session = Depends(get_db)):
    """Soru silinmez, arşivlenir: geçmiş sınavlarda kullanılmış olabilir."""
    soru = _ogretmen_sorusu(db, aktor, soru_id)
    soru.aktif = False
    db.commit()
    denetim.kaydet(db, "soru_arsivle", aktor.rol, aktor.kullanici_id, hedef=f"soru:{soru_id}")


@router.get("/sorular/{soru_id}/surumler", response_model=list[SoruOut])
def soru_surumleri(soru_id: int, aktor: Aktor = Depends(yetki_gerekli(Yetki.SORU_YAYIMLA)),
                   db: Session = Depends(get_db)):
    soru = _ogretmen_sorusu(db, aktor, soru_id)
    return db.query(Soru).filter(Soru.kok_id == (soru.kok_id or soru.id)).order_by(Soru.surum).all()
