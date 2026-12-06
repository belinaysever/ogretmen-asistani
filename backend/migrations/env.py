from alembic import context
from sqlalchemy import create_engine, pool

from app import models  # noqa: F401  (tabloları metadata'ya kaydeder)
from app.core.config import settings
from app.db.session import Base

config = context.config
url = config.get_main_option("sqlalchemy.url") or settings.database_url


def run_migrations_offline():
    context.configure(url=url, target_metadata=Base.metadata, literal_binds=True, render_as_batch=True)
    with context.begin_transaction():
        context.run_migrations()


def run_migrations_online():
    baglanti = config.attributes.get("connection")
    if baglanti is not None:
        _calistir(baglanti)
        return
    engine = create_engine(url, poolclass=pool.NullPool)
    with engine.connect() as conn:
        _calistir(conn)


def _calistir(conn):
    # render_as_batch: SQLite'ta sütun değiştirme/silme için tabloyu yeniden kurar
    context.configure(connection=conn, target_metadata=Base.metadata, render_as_batch=True,
                      compare_type=True)
    with context.begin_transaction():
        context.run_migrations()


if context.is_offline_mode():
    run_migrations_offline()
else:
    run_migrations_online()
