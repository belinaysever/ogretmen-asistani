"""Dersler, kazanımlar, ders belgeleri ve RAG araması (rapor §7 aşama 2)."""
from fastapi import APIRouter, Depends, File, Form, HTTPException, Request, UploadFile
from sqlalchemy.orm import Session

from app.api.deps import Aktor, aktif_kullanici, yetki_gerekli
from app.core.config import settings
from app.core.roles import Rol, Yetki
from app.db.session import get_db
from app.models import (
    Ders, DersBelgesi, DersKaydi, Kazanim, NotKaydi, Odev, Soru, Taslak, TaslakDurumu, Teslim,
)
from app.rag.store import depo
from app.schemas.ders import BelgeOut, DersOut, KazanimIn, KazanimOut
from app.services import denetim, erisim
from app.services.belge_servisi import MAX_BOYUT, BelgeHatasi, belge_sil, pdf_yukle

router = APIRouter(tags=["dersler ve belgeler"])


@router.get("/ozet")
def ogretmen_ozeti(
    aktor: Aktor = Depends(yetki_gerekli(Yetki.SORU_TASLAGI_OLUSTUR)),
    db: Session = Depends(get_db),
):
    """Öğretmen genel bakış ekranı için özet istatistikler (yalnız kendi dersleri)."""
    ders_idleri = erisim.ogretmen_dersleri(db, aktor)
    bekleyen_durumlar = (TaslakDurumu.ONAY_BEKLIYOR, TaslakDurumu.DUZENLENDI)
    taslak_q = db.query(Taslak).filter(
        (Taslak.ders_id.in_(ders_idleri))
        | (Taslak.ders_id.is_(None) & (Taslak.olusturan_id == aktor.kullanici_id))
    )
    bekleyenler = taslak_q.filter(Taslak.durum.in_(bekleyen_durumlar)).all()
    odev_idleri = [o.id for o in db.query(Odev.id).filter(Odev.ders_id.in_(ders_idleri))] if ders_idleri else []
    teslim_sayisi = db.query(Teslim).filter(Teslim.odev_id.in_(odev_idleri)).count() if odev_idleri else 0
    kesin_not_sayisi = (
        db.query(NotKaydi).join(Teslim, Teslim.id == NotKaydi.teslim_id)
        .filter(Teslim.odev_id.in_(odev_idleri)).count()
        if odev_idleri else 0
    )
    return {
        "ders_sayisi": len(ders_idleri),
        "belge_sayisi": db.query(DersBelgesi).filter(
            DersBelgesi.ders_id.in_(ders_idleri), DersBelgesi.aktif.is_(True)
        ).count() if ders_idleri else 0,
        "aktif_soru_sayisi": db.query(Soru).filter(
            Soru.ders_id.in_(ders_idleri), Soru.aktif.is_(True)
        ).count() if ders_idleri else 0,
        "ogrenci_sayisi": db.query(DersKaydi.ogrenci_id).filter(
            DersKaydi.ders_id.in_(ders_idleri)
        ).distinct().count() if ders_idleri else 0,
        "odev_sayisi": len(odev_idleri),
        "teslim_sayisi": teslim_sayisi,
        "kesin_not_sayisi": kesin_not_sayisi,
        "bekleyen_taslak": len(bekleyenler),
        "bekleyen_dagilim": {
            "soru": sum(1 for t in bekleyenler if t.gorev == "soru"),
            "degerlendirme": sum(1 for t in bekleyenler if t.gorev == "degerlendirme"),
            "rapor": sum(1 for t in bekleyenler if t.gorev == "rapor"),
        },
    }


@router.get("/dersler", response_model=list[DersOut])
def dersler(aktor: Aktor = Depends(aktif_kullanici), db: Session = Depends(get_db)):
    if aktor.rol == Rol.OGRETMEN:
        return db.query(Ders).filter(Ders.ogretmen_id == aktor.kullanici_id).all()
    if aktor.rol == Rol.OGRENCI:
        ogr = erisim.aktor_ogrencisi(db, aktor)
        if not ogr:
            return []
        return db.query(Ders).join(DersKaydi, DersKaydi.ders_id == Ders.id).filter(
            DersKaydi.ogrenci_id == ogr.id).all()
    return []


@router.get("/dersler/{ders_id}/kazanimlar", response_model=list[KazanimOut])
def kazanimlar(ders_id: int, aktor: Aktor = Depends(aktif_kullanici), db: Session = Depends(get_db)):
    erisim.ders_uyesi(db, aktor, ders_id)
    return db.query(Kazanim).filter_by(ders_id=ders_id).order_by(Kazanim.kod).all()


@router.post("/dersler/{ders_id}/kazanimlar", response_model=KazanimOut, status_code=201)
def kazanim_ekle(
    ders_id: int, veri: KazanimIn,
    aktor: Aktor = Depends(yetki_gerekli(Yetki.SORU_TASLAGI_OLUSTUR)), db: Session = Depends(get_db),
):
    ders = erisim.ders_ogretmeni(db, aktor, ders_id)
    k = Kazanim(ders_id=ders_id, sinif=ders.sinif, **veri.model_dump())
    db.add(k)
    db.commit()
    return k


@router.get("/dersler/{ders_id}/belgeler", response_model=list[BelgeOut])
def belgeler(
    ders_id: int, aktor: Aktor = Depends(yetki_gerekli(Yetki.BELGE_YUKLE)), db: Session = Depends(get_db)
):
    erisim.ders_ogretmeni(db, aktor, ders_id)
    return (db.query(DersBelgesi).filter_by(ders_id=ders_id)
            .order_by(DersBelgesi.dosya_adi, DersBelgesi.surum.desc()).all())


@router.post("/dersler/{ders_id}/belgeler", response_model=BelgeOut, status_code=201)
async def belge_yukle(
    ders_id: int,
    request: Request,
    dosya: UploadFile = File(...),
    kaynak_haklari: str = Form(...),
    aktor: Aktor = Depends(yetki_gerekli(Yetki.BELGE_YUKLE)),
    db: Session = Depends(get_db),
):
    ders = erisim.ders_ogretmeni(db, aktor, ders_id)
    parcalar = bytearray()
    while chunk := await dosya.read(1024 * 1024):
        parcalar.extend(chunk)
        if len(parcalar) > MAX_BOYUT:
            denetim.kaydet(db, "belge_yukle", aktor.rol, aktor.kullanici_id, hedef=f"ders:{ders_id}",
                           sonuc="reddedildi", ayrinti={"neden": "Dosya 25 MB sınırını aşıyor."})
            request.state.denetlendi = True
            raise HTTPException(413, "Dosya 25 MB sınırını aşıyor.")
    try:
        belge = pdf_yukle(db, ders, dosya.filename or "belge.pdf", bytes(parcalar),
                          kaynak_haklari, aktor.kullanici_id)
    except BelgeHatasi as e:
        denetim.kaydet(db, "belge_yukle", aktor.rol, aktor.kullanici_id, hedef=f"ders:{ders_id}",
                       sonuc="reddedildi", ayrinti={"neden": str(e)})
        request.state.denetlendi = True
        raise HTTPException(e.kod, str(e)) from e
    denetim.kaydet(db, "belge_yukle", aktor.rol, aktor.kullanici_id, hedef=f"belge:{belge.id}",
                   kaynak_surumu=f"{belge.dosya_adi} v{belge.surum}")
    return belge


@router.delete("/belgeler/{belge_id}", status_code=204)
def belge_kaldir(
    belge_id: int, aktor: Aktor = Depends(yetki_gerekli(Yetki.BELGE_YUKLE)), db: Session = Depends(get_db)
):
    belge = db.get(DersBelgesi, belge_id)
    if belge is None:
        raise HTTPException(404, "Belge bulunamadı")
    erisim.ders_ogretmeni(db, aktor, belge.ders_id)
    surum = f"{belge.dosya_adi} v{belge.surum}"
    belge_sil(db, belge)
    denetim.kaydet(db, "belge_sil", aktor.rol, aktor.kullanici_id, hedef=f"belge:{belge_id}",
                   kaynak_surumu=surum)


@router.get("/dersler/{ders_id}/ara")
def ara(
    ders_id: int, q: str, k: int = 5,
    aktor: Aktor = Depends(yetki_gerekli(Yetki.SORU_TASLAGI_OLUSTUR)), db: Session = Depends(get_db),
):
    """RAG aramasını doğrudan denemek için (hangi sayfalar getiriliyor?)."""
    erisim.ders_ogretmeni(db, aktor, ders_id)
    bulgular = depo(db).ara(q, ders_id, min(k, 20))
    return {
        "yeterli": bool(bulgular) and bulgular[0].kapsam >= settings.rag_min_kapsam,
        "bulgular": [b.__dict__ for b in bulgular],
    }
