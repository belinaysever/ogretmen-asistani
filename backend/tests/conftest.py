import os
import tempfile
from pathlib import Path

_tmp = tempfile.mkdtemp(prefix="oa_test_")
os.environ["DATABASE_URL"] = f"sqlite:///{_tmp}/test.db"
os.environ["UPLOAD_DIR"] = f"{_tmp}/uploads"
os.environ["LLM_PROVIDER"] = "fake"
os.environ["VECTOR_STORE"] = "yerel"
os.environ["ORNEK_VERI"] = "false"
os.environ["DIS_LLM_OGRENCI_VERISI_IZNI"] = "false"
os.environ["LLM_RATE_LIMIT_DAKIKA"] = "0"
os.environ["LLM_YEDEK_FAKE"] = "false"
# Testlerin çoğu kısa yol olarak X-Kullanici-Id başlığını kullanır; giriş akışı test_oturum.py'de sınanır.
os.environ["GELISTIRME_KIMLIK_BASLIGI"] = "true"

import pytest  # noqa: E402
from fastapi.testclient import TestClient  # noqa: E402

from app.db.session import Base, SessionLocal, engine  # noqa: E402
from app.main import app  # noqa: E402
from app.seed import ornek_veri_yukle  # noqa: E402

# Örnek veride kullanıcı kimlikleri
OGRETMEN, OGRETMEN2, YONETICI, OGRENCI1, OGRENCI2 = 1, 2, 3, 4, 5
FEN, MAT, TURKCE = 1, 2, 3


@pytest.fixture()
def db():
    Base.metadata.drop_all(bind=engine)
    Base.metadata.create_all(bind=engine)
    with SessionLocal() as s:
        ornek_veri_yukle(s)
        yield s


@pytest.fixture()
def client(db, monkeypatch):
    # Şema db fiksturunda kuruluyor; geçiş sistemi ayrıca test_gecis.py'de sınanıyor.
    monkeypatch.setattr("app.main.gecis.guncelle", lambda: None)
    with TestClient(app) as c:
        yield c


def h(kullanici_id: int) -> dict:
    return {"X-Kullanici-Id": str(kullanici_id)}


def basit_pdf(sayfalar: list[str]) -> bytes:
    """Testler için metin içeren küçük bir PDF üretir (yalnız ASCII)."""
    nesneler = ["<< /Type /Catalog /Pages 2 0 R >>", None,
                "<< /Type /Font /Subtype /Type1 /BaseFont /Helvetica >>"]
    kids = []
    for metin in sayfalar:
        akis = f"BT /F1 11 Tf 40 780 Td ({metin}) Tj ET".encode()
        nesneler.append(f"<< /Length {len(akis)} >>\nstream\n{akis.decode()}\nendstream")
        icerik_no = len(nesneler)
        nesneler.append(f"<< /Type /Page /Parent 2 0 R /MediaBox [0 0 595 842] "
                        f"/Resources << /Font << /F1 3 0 R >> >> /Contents {icerik_no} 0 R >>")
        kids.append(f"{len(nesneler)} 0 R")
    nesneler[1] = f"<< /Type /Pages /Kids [{' '.join(kids)}] /Count {len(kids)} >>"
    cikti = b"%PDF-1.4\n"
    ofsetler = []
    for i, n in enumerate(nesneler, start=1):
        ofsetler.append(len(cikti))
        cikti += f"{i} 0 obj\n{n}\nendobj\n".encode()
    xref = len(cikti)
    cikti += f"xref\n0 {len(nesneler) + 1}\n0000000000 65535 f \n".encode()
    cikti += "".join(f"{o:010d} 00000 n \n" for o in ofsetler).encode()
    cikti += f"trailer\n<< /Size {len(nesneler) + 1} /Root 1 0 R >>\nstartxref\n{xref}\n%%EOF".encode()
    return cikti


Path(_tmp, "uploads").mkdir(exist_ok=True)
