"""Kayıt düzeyinde erişim: öğretmen yalnız kendi dersleri, öğrenci yalnız kendisi (rapor §5c, §9)."""
from fastapi import HTTPException
from sqlalchemy.orm import Session

from app.api.deps import Aktor
from app.core.roles import Rol
from app.models import Ders, DersKaydi, Ogrenci, Taslak
from app.services import denetim


def _reddet(db: Session, aktor: Aktor, hedef: str, kod: int = 403, mesaj: str = "Erişim yok"):
    denetim.kaydet(db, "erisim", aktor.rol, aktor.kullanici_id, hedef=hedef, sonuc="reddedildi")
    raise HTTPException(kod, mesaj)


def ogretmen_dersleri(db: Session, aktor: Aktor) -> list[int]:
    return [d.id for d in db.query(Ders.id).filter(Ders.ogretmen_id == aktor.kullanici_id)]


def aktor_ogrencisi(db: Session, aktor: Aktor) -> Ogrenci | None:
    return db.query(Ogrenci).filter(Ogrenci.kullanici_id == aktor.kullanici_id).first()


def ders_ogretmeni(db: Session, aktor: Aktor, ders_id: int) -> Ders:
    ders = db.get(Ders, ders_id)
    if ders is None:
        raise HTTPException(404, "Ders bulunamadı")
    if aktor.rol != Rol.OGRETMEN or ders.ogretmen_id != aktor.kullanici_id:
        _reddet(db, aktor, f"ders:{ders_id}", mesaj="Bu dersin öğretmeni değilsiniz")
    return ders


def ders_uyesi(db: Session, aktor: Aktor, ders_id: int) -> Ders:
    """Dersin öğretmeni veya derse kayıtlı öğrenci."""
    ders = db.get(Ders, ders_id)
    if ders is None:
        raise HTTPException(404, "Ders bulunamadı")
    if aktor.rol == Rol.OGRETMEN and ders.ogretmen_id == aktor.kullanici_id:
        return ders
    if aktor.rol == Rol.OGRENCI:
        ogr = aktor_ogrencisi(db, aktor)
        if ogr and db.query(DersKaydi).filter_by(ogrenci_id=ogr.id, ders_id=ders_id).first():
            return ders
    _reddet(db, aktor, f"ders:{ders_id}")


def ogretmenin_ogrencisi(db: Session, aktor: Aktor, ogrenci_id: int) -> Ogrenci:
    ogr = db.get(Ogrenci, ogrenci_id)
    if ogr is None:
        raise HTTPException(404, "Öğrenci bulunamadı")
    dersler = ogretmen_dersleri(db, aktor) if aktor.rol == Rol.OGRETMEN else []
    kayitli = (
        db.query(DersKaydi)
        .filter(DersKaydi.ogrenci_id == ogrenci_id, DersKaydi.ders_id.in_(dersler))
        .first()
    )
    if not kayitli:
        _reddet(db, aktor, f"ogrenci:{ogrenci_id}", mesaj="Bu öğrenci derslerinize kayıtlı değil")
    return ogr


def taslak_sahibi(db: Session, aktor: Aktor, taslak_id: int) -> Taslak:
    t = db.get(Taslak, taslak_id)
    if t is None:
        raise HTTPException(404, "Taslak bulunamadı")
    if aktor.rol != Rol.OGRETMEN:
        _reddet(db, aktor, f"taslak:{taslak_id}")
    sahip = (t.ders_id in ogretmen_dersleri(db, aktor)) if t.ders_id else t.olusturan_id == aktor.kullanici_id
    if not sahip:
        _reddet(db, aktor, f"taslak:{taslak_id}")
    return t
