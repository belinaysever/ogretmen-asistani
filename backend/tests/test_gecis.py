"""Alembic geçişleri modellerle aynı şemayı üretiyor mu? (Model değişip geçiş yazılmazsa bu test düşer.)"""
from alembic import command
from alembic.autogenerate import compare_metadata
from alembic.migration import MigrationContext
from sqlalchemy import create_engine

from app.db.gecis import alembic_config
from app.db.session import Base


def test_gecisler_modellerle_uyumlu(tmp_path):
    motor = create_engine(f"sqlite:///{tmp_path}/g.db")
    with motor.begin() as conn:
        cfg = alembic_config()
        cfg.attributes["connection"] = conn
        command.upgrade(cfg, "head")
    with motor.connect() as conn:
        farklar = compare_metadata(MigrationContext.configure(conn), Base.metadata)
    assert farklar == [], f"Yeni geçiş gerekli: alembic revision --autogenerate -m '...'\n{farklar}"


def test_eski_veritabani_acik_mesaj_verir(tmp_path, monkeypatch):
    import pytest

    from app.db import gecis

    motor = create_engine(f"sqlite:///{tmp_path}/eski.db")
    Base.metadata.create_all(motor)  # Alembic öncesi oluşturulmuş gibi
    monkeypatch.setattr(gecis, "engine", motor)
    with pytest.raises(gecis.EskiVeritabani, match="dev.db"):
        gecis.guncelle()
