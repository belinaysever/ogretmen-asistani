"""Veritabanını oluşturur ve boşsa sentetik örnek veriyi yükler.

Kullanım (backend klasöründe):  python scripts/ornek_veri_yukle.py
"""
import sys
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parents[1]))

from app import models  # noqa: E402,F401
from app.db import gecis  # noqa: E402
from app.db.session import SessionLocal  # noqa: E402
from app.seed import ornek_veri_yukle  # noqa: E402

gecis.guncelle()
with SessionLocal() as db:
    print("Örnek veri yüklendi." if ornek_veri_yukle(db) else "Veritabanı dolu; yükleme atlandı.")
