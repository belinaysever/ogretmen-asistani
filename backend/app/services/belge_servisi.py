"""Ders belgesi yönetimi (rapor §4, §6a): PDF / yıllık plan / kitap tür kontrolü, mükerrer ayıklama, sürüm, indeksleme, silme."""
import io
import xml.etree.ElementTree as ET
import zipfile
from pathlib import Path

from sqlalchemy.orm import Session

from app.core.config import settings
from app.models import Ders, DersBelgesi, Pasaj
from app.rag.ingest import bos_sayfalar, dosya_ozeti, pasajlara_bol, pdf_sayfalari, turkce_metin_onar
from app.rag.store import depo

MAX_BOYUT = 25 * 1024 * 1024
MATERYAL_TURLERI = {"ders_notu", "ders_kitabi", "yillik_plan"}


class BelgeHatasi(Exception):
    def __init__(self, mesaj: str, kod: int = 400):
        super().__init__(mesaj)
        self.kod = kod


def _metni_sayfalara_bol(metin: str, sayfa_boyutu: int = 2400) -> list[str]:
    """Düz metin veya DOCX yıllık planlarını sayfa/bölüm izi korunacak biçimde sayfalara ayırır."""
    temiz = turkce_metin_onar(metin).strip()
    if not temiz:
        return [""]
    paragraflar = [p.strip() for p in temiz.splitlines() if p.strip()]
    sayfalar: list[str] = []
    tampon: list[str] = []
    uzunluk = 0
    for p in paragraflar:
        if tampon and uzunluk + len(p) + 1 > sayfa_boyutu:
            sayfalar.append("\n".join(tampon))
            tampon, uzunluk = [], 0
        tampon.append(p)
        uzunluk += len(p) + 1
    if tampon:
        sayfalar.append("\n".join(tampon))
    return sayfalar or [""]


def _docx_sayfalari(veri: bytes) -> list[str]:
    if not zipfile.is_zipfile(io.BytesIO(veri)):
        raise BelgeHatasi("Geçersiz DOCX dosyası.", 415)
    with zipfile.ZipFile(io.BytesIO(veri)) as zf:
        if "word/document.xml" not in zf.namelist():
            raise BelgeHatasi("Geçersiz DOCX yapısı (word/document.xml bulunamadı).", 415)
        xml_veri = zf.read("word/document.xml")
    kok = ET.fromstring(xml_veri)
    w_ns = "{http://schemas.openxmlformats.org/wordprocessingml/2006/main}"
    satirlar: list[str] = []
    for p in kok.iter(f"{w_ns}p"):
        parcalar = [t.text for t in p.iter(f"{w_ns}t") if t.text]
        satir = "".join(parcalar).strip()
        if satir:
            satirlar.append(satir)
    return _metni_sayfalara_bol("\n".join(satirlar))


def belge_ekle(
    db: Session,
    ders: Ders,
    dosya_adi: str,
    sayfalar: list[str],
    sha: str,
    kaynak_haklari: str,
    yukleyen_id: int,
    materyal_turu: str = "ders_notu",
) -> DersBelgesi:
    if not kaynak_haklari.strip():
        raise BelgeHatasi("Kaynak/kullanım hakkı bilgisi zorunludur (telif ve izin kontrolü).")
    if materyal_turu not in MATERYAL_TURLERI:
        raise BelgeHatasi(f"Geçersiz materyal türü: {materyal_turu}. İzin verilenler: {sorted(MATERYAL_TURLERI)}", 422)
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
        ders_id=ders.id, dosya_adi=dosya_adi, materyal_turu=materyal_turu,
        surum=(onceki.surum + 1 if onceki else 1),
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
    db: Session,
    ders: Ders,
    dosya_adi: str,
    veri: bytes,
    kaynak_haklari: str,
    yukleyen_id: int,
    materyal_turu: str = "ders_notu",
) -> DersBelgesi:
    """Ders materyali (PDF, DOCX veya TXT/MD yıllık plan/ders notu) doğrular ve indeksler."""
    if len(veri) > MAX_BOYUT:
        raise BelgeHatasi("Dosya 25 MB sınırını aşıyor.", 413)
    saf_ad = Path(dosya_adi).name
    uzanti = Path(saf_ad).suffix.lower()
    if uzanti == ".pdf" or not uzanti:
        if not veri.startswith(b"%PDF"):
            raise BelgeHatasi("Yalnız geçerli PDF, DOCX veya TXT/MD ders materyali yüklenebilir.", 415)
        try:
            sayfalar = pdf_sayfalari(veri)
        except Exception as e:  # bozuk/şifreli PDF
            raise BelgeHatasi(f"PDF okunamadı: {e}", 422) from e
        kayit_uzanti = ".pdf"
    elif uzanti == ".docx":
        sayfalar = _docx_sayfalari(veri)
        kayit_uzanti = ".docx"
    elif uzanti in {".txt", ".md"}:
        if b"\x00" in veri:
            raise BelgeHatasi("Metin dosyası ikili (binary) veri içeremez.", 415)
        try:
            metin = veri.decode("utf-8")
        except UnicodeDecodeError:
            metin = veri.decode("cp1254", errors="replace")
        sayfalar = _metni_sayfalara_bol(metin)
        kayit_uzanti = uzanti
    else:
        raise BelgeHatasi("Desteklenmeyen dosya türü. PDF, DOCX veya TXT/MD yükleyin.", 415)

    sha = dosya_ozeti(veri)
    belge = belge_ekle(
        db, ders, saf_ad, sayfalar, sha, kaynak_haklari, yukleyen_id, materyal_turu=materyal_turu
    )
    hedef = Path(settings.upload_dir) / str(ders.id)
    hedef.mkdir(parents=True, exist_ok=True)
    dosya_yolu = hedef / f"{belge.id}_{sha[:12]}{kayit_uzanti}"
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
    for f in (Path(settings.upload_dir) / str(belge.ders_id)).glob(f"{belge.id}_*.*"):
        f.unlink(missing_ok=True)
    db.delete(belge)
    db.commit()
