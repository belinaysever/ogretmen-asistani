"""Rapor §8 değerlendirmesini çalıştırır ve docs/degerlendirme_sonuclari.md dosyasını üretir.

Kullanım (backend klasöründe):
    python scripts/degerlendir.py                 # tümü
    python scripts/degerlendir.py --rq 1 4        # yalnız RQ1 ve RQ4
    LLM_PROVIDER=ollama python scripts/degerlendir.py --rq 1

RQ1 ve RQ4 her seferinde sentetik örnek veriyle kurulan GEÇİCİ veritabanında çalışır (tekrarlanabilir).
RQ2 ve RQ3, öğretmenlerin gerçekten kullandığı veritabanından (--db) okunur.
"""
import argparse
import json
import os
import sys
import tempfile
from pathlib import Path

KOK = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(KOK))

ap = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
ap.add_argument("--rq", nargs="+", default=["1", "2", "3", "4"], choices=["1", "2", "3", "4"])
ap.add_argument("--db", default=None, help="RQ2/RQ3 veritabanı (varsayılan: .env'deki DATABASE_URL)")
ap.add_argument("--veri", default=str(KOK.parent / "data" / "eval"))
ap.add_argument("--cikti", default=str(KOK.parent / "docs" / "degerlendirme_sonuclari.md"))
args = ap.parse_args()

# Gerçek veritabanı adresini, geçici veritabanına geçmeden önce oku
from app.core.config import settings as _gercek  # noqa: E402

gercek_db = args.db or _gercek.database_url
if gercek_db.startswith("sqlite:///./"):
    gercek_db = f"sqlite:///{KOK / gercek_db.removeprefix('sqlite:///./')}"

gecici = tempfile.mkdtemp(prefix="oa_eval_")
os.environ.update(DATABASE_URL=f"sqlite:///{gecici}/eval.db", UPLOAD_DIR=f"{gecici}/uploads",
                  ORNEK_VERI="false", APP_ENV="development")
for mod in [m for m in sys.modules if m.startswith("app")]:
    del sys.modules[mod]

from sqlalchemy import create_engine, text  # noqa: E402
from sqlalchemy.orm import Session  # noqa: E402

from app.core.config import settings  # noqa: E402
from app.db import gecis  # noqa: E402
from app.db.session import Base, SessionLocal, engine  # noqa: E402
from app.eval import rapor, rq1, rq2_rq3, rq4  # noqa: E402
from app.llm.base import get_llm  # noqa: E402
from app.main import app  # noqa: E402
from app.seed import ornek_veri_yukle  # noqa: E402

veri = Path(args.veri)
db_etiket = args.db or _gercek.database_url
sonuc: dict = {"meta": {"model": settings.llm_provider, "arama": settings.vector_store, "db": db_etiket}}


def taze_db():
    Base.metadata.drop_all(bind=engine)
    with engine.begin() as conn:
        conn.execute(text("DROP TABLE IF EXISTS alembic_version"))
    gecis.guncelle()  # uygulamanın kendisiyle aynı yoldan (Alembic) kurulur
    with SessionLocal() as s:
        ornek_veri_yukle(s)


if "1" in args.rq:
    print("RQ1: RAG vs belgesiz ...")
    taze_db()
    with SessionLocal() as s:
        sonuc["rq1"] = rq1.calistir(s, get_llm(), veri / "rq1_sorular.json")

if "4" in args.rq:
    print("RQ4: güvenlik senaryoları ...")
    taze_db()
    sonuc["rq4"] = rq4.calistir(app)

if {"2", "3"} & set(args.rq):
    print(f"RQ2/RQ3: {gercek_db}")
    g_engine = create_engine(gercek_db)
    try:
        with Session(g_engine) as s:
            if "2" in args.rq:
                sonuc["rq2"] = rq2_rq3.rq2(s)
                sonuc["uyum"] = rq2_rq3.degerlendirici_uyumu(veri / "degerlendirici_puanlari.csv")
            if "3" in args.rq:
                sonuc["rq3"] = rq2_rq3.rq3(s, veri / "is_yuku.csv")
    except Exception as e:  # veritabanı yok / eski şema
        print(f"  RQ2/RQ3 atlandı: {e.__class__.__name__}: {str(e).splitlines()[0]}")
        print("  Sunucuyu bir kez çalıştırıp (uvicorn) portalda birkaç taslak onaylayın/reddedin.")

cikti = Path(args.cikti)
cikti.write_text(rapor.olustur(sonuc), encoding="utf-8")
ham = veri / "sonuclar"
ham.mkdir(exist_ok=True)
(ham / "son_calistirma.json").write_text(json.dumps(sonuc, ensure_ascii=False, indent=1, default=str),
                                         encoding="utf-8")
print(f"Rapor: {cikti}\nHam sonuçlar: {ham / 'son_calistirma.json'}")
