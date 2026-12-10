"""Dersler, kazanımlar, ders belgeleri, RAG araması ve kaynaklı yanıt (rapor §4, §7 aşama 2, §10 çıktı 4)."""
import re

from fastapi import APIRouter, Depends, File, Form, HTTPException, Request, UploadFile
from pydantic import BaseModel, Field
from sqlalchemy.orm import Session

from app.agents.base import AjanHatasi
from app.api.deps import Aktor, aktif_kullanici, yetki_gerekli
from app.core.config import settings
from app.core.guvenlik import llm_hiz_siniri
from app.core.roles import Rol, Yetki
from app.db.session import get_db
from app.llm.base import get_llm
from app.models import (
    Ders, DersBelgesi, DersKaydi, Kazanim, NotKaydi, Odev, Soru, Taslak, TaslakDurumu, Teslim,
)
from app.rag.store import depo
from app.schemas.ders import BelgeOut, DersIn, DersOut, KazanimIn, KazanimOut, TopluKazanimIn
from app.services import denetim, erisim
from app.services.belge_servisi import MAX_BOYUT, BelgeHatasi, belge_sil, pdf_yukle
from app.services.kaynakli_yanit import kaynakli_yanit_uret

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


@router.post("/dersler", response_model=DersOut, status_code=201)
def ders_olustur(
    veri: DersIn,
    aktor: Aktor = Depends(yetki_gerekli(Yetki.ODEV_OLUSTUR)),
    db: Session = Depends(get_db),
):
    ders = Ders(ad=veri.ad.strip(), sinif=veri.sinif, ogretmen_id=aktor.kullanici_id)
    db.add(ders)
    db.commit()
    denetim.kaydet(db, "ders_olustur", aktor.rol, aktor.kullanici_id, hedef=f"ders:{ders.id}")
    return ders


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


_KAZANIM_SATIR_RE = re.compile(r"^([A-Za-zÇĞİÖŞÜçğıöşü0-9._-]{2,35})\s*(?:\||:|—|–|\s-\s)\s*(.+)$")


@router.post("/dersler/{ders_id}/kazanimlar/toplu", status_code=201)
def kazanim_toplu_ekle(
    ders_id: int,
    veri: TopluKazanimIn,
    aktor: Aktor = Depends(yetki_gerekli(Yetki.SORU_TASLAGI_OLUSTUR)),
    db: Session = Depends(get_db),
):
    """Yıllık plandan çok satırlı kazanım listesini topluca içe alır (rapor §4, §6)."""
    ders = erisim.ders_ogretmeni(db, aktor, ders_id)
    mevcut_metinler = {
        k.kazanim_metni.strip().lower()
        for k in db.query(Kazanim).filter_by(ders_id=ders_id).all()
    }
    eklenen: list[Kazanim] = []
    atlanan = 0
    for ham in veri.satirlar_metni.splitlines():
        satir = re.sub(r"^\s*(?:[-•*]|\d+[.)])\s*", "", ham).strip()
        if len(satir) < 5:
            continue
        eslesme = _KAZANIM_SATIR_RE.match(satir)
        if eslesme:
            kod, metin = eslesme.group(1).strip(), eslesme.group(2).strip()
        else:
            kod, metin = "", satir
        if len(metin) < 5 or metin.lower() in mevcut_metinler:
            atlanan += 1
            continue
        mevcut_metinler.add(metin.lower())
        yeni = Kazanim(ders_id=ders_id, sinif=ders.sinif, kod=kod[:40], kazanim_metni=metin)
        db.add(yeni)
        eklenen.append(yeni)
    if not eklenen and atlanan == 0:
        raise HTTPException(422, "Geçerli kazanım satırı bulunamadı (en az 5 karakterli satırlar girin).")
    db.commit()
    for y in eklenen:
        db.refresh(y)
    denetim.kaydet(
        db, "kazanim_toplu_ekle", aktor.rol, aktor.kullanici_id, hedef=f"ders:{ders_id}",
        ayrinti={"eklenen": len(eklenen), "atlanan": atlanan},
    )
    return {
        "eklenen_sayisi": len(eklenen),
        "atlanan_sayisi": atlanan,
        "eklenen": [KazanimOut.model_validate(k).model_dump() for k in eklenen],
    }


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
    materyal_turu: str = Form("ders_notu"),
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
        belge = pdf_yukle(
            db, ders, dosya.filename or "belge.pdf", bytes(parcalar),
            kaynak_haklari, aktor.kullanici_id, materyal_turu=materyal_turu,
        )
    except BelgeHatasi as e:
        denetim.kaydet(db, "belge_yukle", aktor.rol, aktor.kullanici_id, hedef=f"ders:{ders_id}",
                       sonuc="reddedildi", ayrinti={"neden": str(e)})
        request.state.denetlendi = True
        raise HTTPException(e.kod, str(e)) from e
    denetim.kaydet(db, "belge_yukle", aktor.rol, aktor.kullanici_id, hedef=f"belge:{belge.id}",
                   kaynak_surumu=f"{belge.dosya_adi} v{belge.surum}",
                   ayrinti={"materyal_turu": belge.materyal_turu})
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


class KaynakliYanitIn(BaseModel):
    soru: str = Field(min_length=4, max_length=600)


@router.post("/dersler/{ders_id}/kaynakli-yanit")
def kaynakli_yanit(
    ders_id: int,
    istek: KaynakliYanitIn,
    aktor: Aktor = Depends(yetki_gerekli(Yetki.SORU_TASLAGI_OLUSTUR)),
    db: Session = Depends(get_db),
):
    """Müfredat sorusuna yalnız yüklü ders belgelerinden sayfa atıflı yanıt üretir (rapor §10 çıktı 4)."""
    erisim.ders_ogretmeni(db, aktor, ders_id)
    llm_hiz_siniri.kontrol_ve_kaydet(f"u:{aktor.kullanici_id}", settings.llm_rate_limit_dakika)
    llm = get_llm()
    try:
        sonuc = kaynakli_yanit_uret(llm, depo(db).ara, ders_id, istek.soru.strip())
    except AjanHatasi as e:
        denetim.kaydet(
            db, "kaynakli_yanit", aktor.rol, aktor.kullanici_id,
            hedef=f"ders:{ders_id}", sonuc="reddedildi", ayrinti={"neden": str(e)},
        )
        raise HTTPException(502, str(e)) from e

    k = sonuc.get("kaynak")
    kaynak_surumu = f"{k['dosya_adi']} v{k['surum']} s.{k['sayfa']}" if k else ""
    denetim.kaydet(
        db, "kaynakli_yanit", aktor.rol, aktor.kullanici_id,
        hedef=f"ders:{ders_id}",
        kaynak_surumu=kaynak_surumu,
        onay="yanitsiz" if sonuc["yanitsiz"] else "kaynakli",
        ayrinti={"llm_cagri": sonuc["llm_cagri"], "model": sonuc["model"], "sadakat": sonuc["sadakat_gostergesi"]},
    )
    return sonuc
