"""Sentetik öğrenci kayıtlarını JSON olarak dışa aktarır (gerçek veri kullanılmaz, rapor §6)."""
import json
import sys
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parents[1]))

from app.seed import sentetik_kayitlar  # noqa: E402

CIKTI = Path(__file__).resolve().parents[2] / "data" / "samples" / "ogrenci_kayitlari.json"

if __name__ == "__main__":
    CIKTI.parent.mkdir(parents=True, exist_ok=True)
    CIKTI.write_text(json.dumps(sentetik_kayitlar(), ensure_ascii=False, indent=2), encoding="utf-8")
    print(f"Yazıldı: {CIKTI}")
