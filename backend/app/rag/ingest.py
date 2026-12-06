"""PDF içe alma: sayfa ve ders etiketleri korunur (rapor §6a)."""
import hashlib
import io
from dataclasses import dataclass

from pypdf import PdfReader

from app.rag.metin import cumleler


@dataclass
class PasajTaslagi:
    sayfa: int
    sira: int
    metin: str


def dosya_ozeti(veri: bytes) -> str:
    return hashlib.sha256(veri).hexdigest()


def pdf_sayfalari(veri: bytes) -> list[str]:
    reader = PdfReader(io.BytesIO(veri))
    return [(p.extract_text() or "").strip() for p in reader.pages]


def pasajlara_bol(sayfalar: list[str], max_karakter: int = 900) -> list[PasajTaslagi]:
    """Her sayfayı cümle sınırlarında, sayfa numarasını kaybetmeden parçalar."""
    pasajlar: list[PasajTaslagi] = []
    for no, metin in enumerate(sayfalar, start=1):
        if not metin.strip():
            continue
        parca = ""
        sira = 0
        for cumle in cumleler(metin):
            if parca and len(parca) + len(cumle) > max_karakter:
                pasajlar.append(PasajTaslagi(no, sira, parca.strip()))
                sira += 1
                parca = ""
            parca += cumle + " "
        if parca.strip():
            pasajlar.append(PasajTaslagi(no, sira, parca.strip()))
    return pasajlar


def bos_sayfalar(sayfalar: list[str]) -> list[int]:
    """Metin çıkarılamayan (taranmış olabilecek) sayfalar: OCR gerektirir."""
    return [i for i, s in enumerate(sayfalar, start=1) if not s.strip()]
