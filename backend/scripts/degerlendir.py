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
ap.add_argument(
    "--sentetik-pilot",
    action="store_true",
    help="Geçici veritabanında rapor §8 pilot ölçeğinde (≥60 soru, ≥45 teslim değerlendirmesi, ≥30 veli raporu) sentetik çalışma üretir.",
)
ap.add_argument(
    "--max-soru",
    type=int,
    default=None,
    help="Ücretsiz API günlük kotaları (ör. Groq 100 istek/gün) için kazanım dengeli RQ1 alt örneklem boyutu.",
)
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
                  ORNEK_VERI="false", APP_ENV="development", LLM_RATE_LIMIT_DAKIKA="0")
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
_aktif_model = (
    f"groq ({settings.groq_model})" if settings.llm_provider == "groq"
    else f"openai ({settings.openai_model})" if settings.llm_provider == "openai"
    else f"ollama ({settings.ollama_model})" if settings.llm_provider == "ollama"
    else settings.llm_provider
)
sonuc: dict = {"meta": {"model": _aktif_model, "arama": settings.vector_store, "db": db_etiket}}


def taze_db():
    Base.metadata.drop_all(bind=engine)
    with engine.begin() as conn:
        conn.execute(text("DROP TABLE IF EXISTS alembic_version"))
    gecis.guncelle()  # uygulamanın kendisiyle aynı yoldan (Alembic) kurulur
    with SessionLocal() as s:
        ornek_veri_yukle(s)


if "1" in args.rq:
    print("RQ1: RAG vs belgesiz ...", flush=True)
    taze_db()
    with SessionLocal() as s:
        sonuc["rq1"] = rq1.calistir(s, get_llm(), veri / "rq1_sorular.json", max_soru=args.max_soru)

if "4" in args.rq:
    print("RQ4: güvenlik senaryoları ...")
    taze_db()
    sonuc["rq4"] = rq4.calistir(app)

def sentetik_pilot_doldur():
    """Rapor §8 asgari pilot örneklem ölçeklerini (≥60 soru, ≥45 teslim, ≥30 rapor) geçici DB'de sınar."""
    from fastapi.testclient import TestClient

    from app.core.guvenlik import token_uret
    from app.models import Ders, Kazanim, Kullanici, Odev, Ogrenci, Rubrik, RubrikOlcutu, Teslim

    with SessionLocal() as s:
        ayse = s.query(Kullanici).filter_by(kullanici_adi="ayse").one()
        token = token_uret(ayse.id)
        fen = s.query(Ders).filter_by(ad="Fen Bilimleri").one()
        mat = s.query(Ders).filter_by(ad="Matematik").one()
        mat_kaz = s.query(Kazanim).filter_by(ders_id=mat.id).first()
        mat_rubrik = Rubrik(
            ad="Kesirler pilot rubriği", ders_id=mat.id,
            olcutler=[
                RubrikOlcutu(olcut="Kavram", agirlik=0.6, max_puan=10, aciklama="Kesir kavramı doğru."),
                RubrikOlcutu(olcut="İşlem", agirlik=0.4, max_puan=10, aciklama="İşlem adımı doğru."),
            ],
        )
        s.add(mat_rubrik)
        s.flush()
        mat_odev = Odev(
            ders_id=mat.id, baslik="Kesirler pilot ödevi",
            aciklama="Denk kesir ve toplama adımlarını açıklayınız.",
            kazanim_id=mat_kaz.id if mat_kaz else None, rubrik_id=mat_rubrik.id,
        )
        s.add(mat_odev)
        s.flush()
        fen_odev = s.query(Odev).filter_by(ders_id=fen.id).first()
        ogrenciler = s.query(Ogrenci).order_by(Ogrenci.id).all()
        # Fen (30 öğrenci) + Matematik (20 öğrenci) = 50 teslim (rapor hedefi ≥45)
        for ogr in ogrenciler:
            if not s.query(Teslim).filter_by(odev_id=fen_odev.id, ogrenci_id=ogr.id).first():
                s.add(Teslim(
                    odev_id=fen_odev.id, ogrenci_id=ogr.id,
                    yanit="Hücre zarı madde alışverişini kontrol eder, çekirdek hücreyi yönetir.",
                ))
        for ogr in ogrenciler[:20]:
            s.add(Teslim(
                odev_id=mat_odev.id, ogrenci_id=ogr.id,
                yanit="2/3 kesri 2 ile genişletilince 4/6 olur ve ortak paydada toplanır.",
            ))
        s.commit()
        kazanimlar = [k for k in s.query(Kazanim).all() if k.kod != "FEN-5-4"]
        teslim_idleri = [t.id for t in s.query(Teslim).order_by(Teslim.id).limit(46).all()]
        ogrenci_idleri = [o.id for o in ogrenciler[:30]]

    baslik = {"Authorization": f"Bearer {token}"}
    with TestClient(app) as c:
        # ≥60 soru üret (6 kazanım x 2 tur x 5 soru = 60 soru)
        for _ in range(2):
            for k in kazanimlar[:6]:
                r = c.post(
                    f"/dersler/{k.ders_id}/soru-taslagi", headers=baslik,
                    json={"kazanim_id": k.id, "adet": 5, "soru_turu": "coktan_secmeli"},
                )
                if r.status_code == 201:
                    c.patch(f"/taslaklar/{r.json()['id']}", headers=baslik, json={"durum": "onaylandi"})
        # ≥45 ödev teslimi değerlendir
        for tid in teslim_idleri:
            r = c.post(f"/teslimler/{tid}/degerlendirme-taslagi", headers=baslik)
            if r.status_code == 201:
                t_json = r.json()
                c.patch(f"/taslaklar/{t_json['id']}", headers=baslik, json={"durum": "onaylandi"})
                puan = float(t_json["taslak_metni"].get("toplam_oneri") or 75.0)
                c.post(f"/teslimler/{tid}/kesinlestir", headers=baslik, json={"puan": puan, "onay": True})
        # ≥30 öğrenci gelişim raporu üret
        for oid in ogrenci_idleri:
            r = c.post(f"/ogrenciler/{oid}/rapor-taslagi", headers=baslik, json={"sablon": "genel_gelisim"})
            if r.status_code == 201:
                c.patch(f"/taslaklar/{r.json()['id']}", headers=baslik, json={"durum": "onaylandi"})


if {"2", "3"} & set(args.rq):
    if args.sentetik_pilot:
        print("RQ2/RQ3: sentetik pilot ölçeği (≥60 soru, ≥45 teslim, ≥30 rapor) hazırlanıyor ...")
        taze_db()
        sentetik_pilot_doldur()
        hedef_db = f"sqlite:///{gecici}/eval.db"
        sonuc["meta"]["db"] = "sentetik_pilot (n_soru≥60, n_teslim≥45, n_rapor≥30)"
    else:
        hedef_db = gercek_db
        print(f"RQ2/RQ3: {hedef_db}")
    g_engine = create_engine(hedef_db)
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
varsayilan_cikti = (KOK.parent / "docs" / "degerlendirme_sonuclari.md").resolve()
if cikti.resolve() == varsayilan_cikti:
    ham = veri / "sonuclar"
    ham.mkdir(exist_ok=True)
    (ham / "son_calistirma.json").write_text(
        json.dumps(sonuc, ensure_ascii=False, indent=1, default=str), encoding="utf-8"
    )
    print(f"Rapor: {cikti}\nHam sonuçlar: {ham / 'son_calistirma.json'}")
else:
    print(f"Rapor: {cikti}")
