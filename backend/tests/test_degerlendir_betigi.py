"""scripts/degerlendir.py uçtan uca çalışıyor mu? (Uygulamadaki değişiklikler betiği sessizce bozmasın.)"""
import os
import subprocess
import sys
from pathlib import Path

KOK = Path(__file__).resolve().parents[1]


def test_betik_rq1_rq4(tmp_path):
    cikti = tmp_path / "sonuc.md"
    ortam = {k: v for k, v in os.environ.items() if k not in ("DATABASE_URL", "GELISTIRME_KIMLIK_BASLIGI")}
    ortam["LLM_PROVIDER"] = "fake"
    r = subprocess.run([sys.executable, "scripts/degerlendir.py", "--rq", "1", "4", "--cikti", str(cikti)],
                       cwd=KOK, env=ortam, capture_output=True, text=True, timeout=300)
    assert r.returncode == 0, r.stderr[-2000:]
    metin = cikti.read_text(encoding="utf-8")
    assert "## RQ1" in metin and "## RQ4" in metin and "❌" not in metin
