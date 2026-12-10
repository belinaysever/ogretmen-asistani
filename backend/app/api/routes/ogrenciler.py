"""Öğrenci takibi ve veli raporu taslağı (rapor §5c, §7 aşama 5)."""
from datetime import datetime, timezone

from fastapi import APIRouter, Body, Depends, HTTPException
from pydantic import BaseModel, Field
from sqlalchemy import func
from sqlalchemy.orm import Session

from app.agents.base import AjanHatasi, VeriIzniYok
from app.agents.rapor_ajani import RAPOR_SABLONLARI, RaporAjani
from app.api.deps import Aktor, yetki_gerekli
from app.core.config import settings
from app.core.guvenlik import llm_hiz_siniri
from app.core.roles import Yetki
from app.db.session import get_db
from app.llm.base import get_llm
from app.models import Ders, DersKaydi, Ogrenci, OgrenciKaydi, Taslak
from app.schemas.taslak import TaslakOut
from app.services import denetim, erisim
from app.services.maskeleme import kisisel_veri_turleri

router = APIRouter(tags=["öğrenci takibi"])


class OgrenciKayitIn(BaseModel):
    takma_kimlik: str = Field(min_length=3, max_length=40)


@router.post("/dersler/{ders_id}/ogrenciler", status_code=201)
def derse_ogrenci_ekle(
    ders_id: int,
    veri: OgrenciKayitIn,
    aktor: Aktor = Depends(yetki_gerekli(Yetki.OGRENCI_KAYDI_GOR)),
    db: Session = Depends(get_db),
):
    ders = erisim.ders_ogretmeni(db, aktor, ders_id)
    kimlik = veri.takma_kimlik.strip().upper()
    turler = kisisel_veri_turleri(kimlik, kimlik)
    if turler:
        raise HTTPException(422, "Öğrenci kodu kişisel veri içeremez; takma kimlik (ör. OGR-031) kullanın.")
    ogr = db.query(Ogrenci).filter_by(takma_kimlik=kimlik).first()
    if ogr is None:
        ogr = Ogrenci(takma_kimlik=kimlik, sinif=ders.sinif)
        db.add(ogr)
        db.flush()
    mevcut = db.query(DersKaydi).filter_by(ogrenci_id=ogr.id, ders_id=ders.id).first()
    if mevcut:
        raise HTTPException(409, f"{kimlik} bu derse zaten kayıtlı.")
    db.add(DersKaydi(ogrenci_id=ogr.id, ders_id=ders.id))
    db.commit()
    denetim.kaydet(db, "ogrenci_ders_kaydi", aktor.rol, aktor.kullanici_id, hedef=f"ogrenci:{ogr.id}")
    return {"id": ogr.id, "takma_kimlik": ogr.takma_kimlik, "kayit_sayisi": 0}


@router.get("/dersler/{ders_id}/ogrenciler")
def ders_ogrencileri(ders_id: int, aktor: Aktor = Depends(yetki_gerekli(Yetki.OGRENCI_KAYDI_GOR)),
                     db: Session = Depends(get_db)):
    erisim.ders_ogretmeni(db, aktor, ders_id)
    satirlar = (
        db.query(Ogrenci.id, Ogrenci.takma_kimlik, func.count(OgrenciKaydi.id))
        .join(DersKaydi, DersKaydi.ogrenci_id == Ogrenci.id)
        .outerjoin(OgrenciKaydi, (OgrenciKaydi.ogrenci_id == Ogrenci.id) & (OgrenciKaydi.ders_id == ders_id))
        .filter(DersKaydi.ders_id == ders_id)
        .group_by(Ogrenci.id).order_by(Ogrenci.takma_kimlik).all()
    )
    return [{"id": i, "takma_kimlik": t, "kayit_sayisi": n} for i, t, n in satirlar]


def _kayitlar(db: Session, aktor: Aktor, ogrenci: Ogrenci) -> list[dict]:
    """Yalnız öğretmenin kendi derslerine ait kayıtlar (veri minimizasyonu)."""
    dersler = erisim.ogretmen_dersleri(db, aktor)
    satirlar = (
        db.query(OgrenciKaydi, Ders.ad)
        .join(Ders, Ders.id == OgrenciKaydi.ders_id)
        .filter(OgrenciKaydi.ogrenci_id == ogrenci.id, OgrenciKaydi.ders_id.in_(dersler))
        .order_by(OgrenciKaydi.tarih).all()
    )
    return [{"ogrenci_takma_kimligi": ogrenci.takma_kimlik, "tarih": k.tarih.date().isoformat(),
             "ders": ders, "tur": k.tur, "deger": k.deger} for k, ders in satirlar]


@router.get("/ogrenciler/{ogrenci_id}/kayitlar")
def kayitlar(ogrenci_id: int, aktor: Aktor = Depends(yetki_gerekli(Yetki.OGRENCI_KAYDI_GOR)),
             db: Session = Depends(get_db)):
    ogr = erisim.ogretmenin_ogrencisi(db, aktor, ogrenci_id)
    denetim.kaydet(db, "ogrenci_kaydi_gor", aktor.rol, aktor.kullanici_id, hedef=f"ogrenci:{ogrenci_id}")
    return {"takma_kimlik": ogr.takma_kimlik, "kayitlar": _kayitlar(db, aktor, ogr)}


class RaporIstegiIn(BaseModel):
    sablon: str = "genel_gelisim"


@router.get("/rapor-sablonlari")
def rapor_sablonlari(aktor: Aktor = Depends(yetki_gerekli(Yetki.RAPOR_TASLAGI_OLUSTUR))):
    """Kullanılabilir veli bilgilendirme rapor şablonlarını döndürür (rapor §4)."""
    return [{"kod": kod, "ad": bilgi["ad"], "yonerge": bilgi["yonerge"]} for kod, bilgi in RAPOR_SABLONLARI.items()]


@router.post("/ogrenciler/{ogrenci_id}/rapor-taslagi", response_model=TaslakOut, status_code=201)
def rapor_taslagi(
    ogrenci_id: int,
    istek: RaporIstegiIn | None = Body(default=None),
    aktor: Aktor = Depends(yetki_gerekli(Yetki.RAPOR_TASLAGI_OLUSTUR)),
    db: Session = Depends(get_db),
):
    ogr = erisim.ogretmenin_ogrencisi(db, aktor, ogrenci_id)
    sablon = (istek.sablon if istek else "genel_gelisim") or "genel_gelisim"
    if sablon not in RAPOR_SABLONLARI:
        raise HTTPException(422, f"Geçersiz rapor şablonu: {sablon}")
    kayitlar = _kayitlar(db, aktor, ogr)
    if not kayitlar:
        # Dayanağı olmayan rapor üretilmez; diğer derslerin kayıtları da asla kullanılmaz.
        raise HTTPException(422, "Bu öğrencinin sizin derslerinizde kaydı yok; rapor üretilemez.")
    llm_hiz_siniri.kontrol_ve_kaydet(f"u:{aktor.kullanici_id}", settings.llm_rate_limit_dakika)
    llm = get_llm()
    try:
        ajan = RaporAjani(llm)
        sonuc = ajan.calistir({
            "ogrenci_takma_kimligi": ogr.takma_kimlik,
            "kayitlar": kayitlar,
            "sablon": sablon,
        })
    except (AjanHatasi, PermissionError) as e:
        denetim.kaydet(db, "rapor_taslagi", aktor.rol, aktor.kullanici_id, hedef=f"ogrenci:{ogrenci_id}",
                       sonuc="reddedildi", ayrinti={"neden": str(e)})
        raise HTTPException(403 if isinstance(e, (PermissionError, VeriIzniYok)) else 502, str(e)) from e
    uyarilar = ([ajan.yedek_uyarisi] if ajan.yedek_uyarisi else []) + list(sonuc.uyarilar)
    taslak = Taslak(gorev="rapor", ders_id=None, hedef_tur="ogrenci", hedef_id=ogr.id,
                    taslak_metni=sonuc.taslak, uyarilar=uyarilar,
                    belirsiz=sonuc.belirsiz or bool(ajan.yedek_uyarisi),
                    olusturan_ajan=ajan.ad, model=llm.name, olusturan_id=aktor.kullanici_id)
    db.add(taslak)
    db.commit()
    denetim.kaydet(db, "rapor_taslagi", aktor.rol, aktor.kullanici_id, hedef=f"taslak:{taslak.id}",
                   ayrinti={"sablon": sablon})
    return taslak


class GozlemIn(BaseModel):
    ders_id: int
    metin: str = Field(min_length=3, max_length=500)


@router.post("/ogrenciler/{ogrenci_id}/gozlem", status_code=201)
def gozlem_ekle(ogrenci_id: int, veri: GozlemIn,
                aktor: Aktor = Depends(yetki_gerekli(Yetki.OGRENCI_KAYDI_GOR)), db: Session = Depends(get_db)):
    """Öğretmen gözlemi (rapor §6: not/teslim/gözlem verileri). Kişisel veri içeren gözlem kaydedilmez."""
    erisim.ders_ogretmeni(db, aktor, veri.ders_id)
    if not db.query(DersKaydi).filter_by(ogrenci_id=ogrenci_id, ders_id=veri.ders_id).first():
        raise HTTPException(404, "Öğrenci bu derse kayıtlı değil")
    ogr = db.get(Ogrenci, ogrenci_id)
    turler = kisisel_veri_turleri(veri.metin, ogr.takma_kimlik)
    if turler:
        raise HTTPException(422, "Gözlem kişisel veri içeriyor (" + ", ".join(turler) + "). "
                            "Veri minimizasyonu gereği çıkarıp tekrar kaydedin; başka öğrenciden "
                            "söz etmeniz gerekirse ad yerine takma kimlik kullanmayın, genel ifade seçin.")
    kayit = OgrenciKaydi(ogrenci_id=ogrenci_id, ders_id=veri.ders_id,
                         tarih=datetime.now(timezone.utc).replace(tzinfo=None),
                         tur="gozlem", deger=veri.metin.strip())
    db.add(kayit)
    db.commit()
    denetim.kaydet(db, "gozlem_ekle", aktor.rol, aktor.kullanici_id, hedef=f"ogrenci:{ogrenci_id}")
    return {"id": kayit.id}
