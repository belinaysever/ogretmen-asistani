"""Uygulama açılışında veritabanını en son şemaya getirir (Alembic)."""
from pathlib import Path

from alembic import command
from alembic.config import Config
from sqlalchemy import inspect

from app.db.session import engine

KOK = Path(__file__).resolve().parents[2]


class EskiVeritabani(RuntimeError):
    pass


def alembic_config() -> Config:
    cfg = Config(str(KOK / "alembic.ini"))
    cfg.set_main_option("script_location", str(KOK / "migrations"))
    return cfg


def guncelle() -> None:
    tablolar = set(inspect(engine).get_table_names())
    if tablolar and "alembic_version" not in tablolar:
        raise EskiVeritabani(
            "Veritabanı geçiş sistemi (Alembic) öncesinde oluşturulmuş. Geliştirme verisi sentetik "
            "olduğu için backend/dev.db dosyasını silip sunucuyu yeniden başlatın. "
            "Bundan sonraki şema değişiklikleri otomatik uygulanır."
        )
    with engine.begin() as conn:
        cfg = alembic_config()
        cfg.attributes["connection"] = conn
        command.upgrade(cfg, "head")
