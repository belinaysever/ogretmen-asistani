"""Ders belgesi yönetimi (rapor §6a): tür kontrolü, mükerrer ayıklama, sürüm, indeksleme, silme."""
from pathlib import Path

from sqlalchemy.orm import Session

from app.core.config import settings
from app.models import Ders, DersBelgesi, Pasaj
from app.rag.ingest import bos_sayfalar, dosya_ozeti, pasajlara_bol, pdf_sayfalari
from app.rag.store import depo

MAX_BOYUT = 25 * 1024 * 1024


class BelgeHatasi(Exception):
    def __init__(self, mesaj: str, kod: int = 400):
        super().__init__(mesaj)
        self.kod = kod


def belge_ekle(
    db: Session,
    ders: Ders,
    dosya_adi: str,
    sayfalar: list[str],
    sha: str,
    kaynak_haklari: str,
    yukleyen_id: int,
) -> DersBelgesi:
    if not kaynak_haklari.strip():
        raise BelgeHatasi("Kaynak/kullanım hakkı bilgisi zorunludur (telif ve izin kontrolü).")
    ayni = db.query(DersBelgesi).filter_by(ders_id=ders.id, sha256=sha).first()
    if ayni:
        raise BelgeHatasi(
            f"Bu dosya zaten yüklü: '{ayni.dosya_adi}' sürüm {ayni.surum} (#{ayni.id}).", 409
        )
    if not any(s.strip() for s in sayfalar):
        raise BelgeHatasi("Belgeden metin çıkarılamadı (taranmış PDF olabilir; OCR gerekli).", 422)

    vdepo = depo(db)
    onceki = (
        db.query(DersBelgesi)
        .filter_by(ders_id=ders.id, dosya_adi=dosya_adi, aktif=True)
        .order_by(DersBelgesi.surum.desc())
        .first()
    )

    belge = DersBelgesi(
        ders_id=ders.id, dosya_adi=dosya_adi, surum=(onceki.surum + 1 if onceki else 1),
        sayfa_sayisi=len(sayfalar), metin_yok_sayfalar=bos_sayfalar(sayfalar),
        kaynak_haklari=kaynak_haklari.strip(), sha256=sha, yukleyen_id=yukleyen_id,
    )
    db.add(belge)
    db.flush()
    pasajlar = [
        Pasaj(belge_id=belge.id, ders_id=ders.id, sayfa=p.sayfa, surum=belge.surum,
              sira=p.sira, metin=p.metin)
        for p in pasajlara_bol(sayfalar)
    ]
    db.add_all(pasajlar)
    db.flush()
    # Atomik sıra: önce yeni pasajlar indekslenir; başarılıysa eski sürüm pasifleşir ve vektörleri silinir.
    try:
        vdepo.ekle(pasajlar, dosya_adi)
    except Exception:
        db.rollback()
        raise
    if onceki:
        onceki.aktif = False
        vdepo.sil(onceki.id)
    db.commit()
    return belge


def pdf_yukle(
    db: Session, ders: Ders, dosya_adi: str, veri: bytes, kaynak_haklari: str, yukleyen_id: int
) -> DersBelgesi:
    if len(veri) > MAX_BOYUT:
        raise BelgeHatasi("Dosya 25 MB sınırını aşıyor.", 413)
    if not veri.startswith(b"%PDF"):
        raise BelgeHatasi("Yalnız PDF dosyası yüklenebilir.", 415)
    try:
        sayfalar = pdf_sayfalari(veri)
    except Exception as e:  # bozuk/şifreli PDF
        raise BelgeHatasi(f"PDF okunamadı: {e}", 422) from e
    sha = dosya_ozeti(veri)
    belge = belge_ekle(db, ders, Path(dosya_adi).name, sayfalar, sha, kaynak_haklari, yukleyen_id)
    hedef = Path(settings.upload_dir) / str(ders.id)
    hedef.mkdir(parents=True, exist_ok=True)
    dosya_yolu = hedef / f"{belge.id}_{sha[:12]}.pdf"
    try:
        dosya_yolu.write_bytes(veri)
    except Exception:
        belge_sil(db, belge)
        raise
    return belge


def belge_sil(db: Session, belge: DersBelgesi) -> None:
    """Kaynak silinirse vektör kayıtları, pasajları ve dosyası da silinir (rapor §6a)."""
    depo(db).sil(belge.id)
    db.query(Pasaj).filter(Pasaj.belge_id == belge.id).delete()
    for f in (Path(settings.upload_dir) / str(belge.ders_id)).glob(f"{belge.id}_*.pdf"):
        f.unlink(missing_ok=True)
    db.delete(belge)
    db.commit()
