"""odev son teslim tarihi ve ogrenci kaydi teslim baglantisi

Revision ID: 0002
Revises: 0001
Create Date: 2026-12-06 00:00:00.000000
"""
from alembic import op
import sqlalchemy as sa


revision = "0002"
down_revision = "0001"
branch_labels = None
depends_on = None


def upgrade() -> None:
    with op.batch_alter_table("odev", schema=None) as batch_op:
        batch_op.add_column(sa.Column("son_teslim_tarihi", sa.DateTime(), nullable=True))

    with op.batch_alter_table("ogrenci_kaydi", schema=None) as batch_op:
        batch_op.add_column(sa.Column("kaynak_teslim_id", sa.Integer(), nullable=True))
        batch_op.create_index(
            batch_op.f("ix_ogrenci_kaydi_kaynak_teslim_id"), ["kaynak_teslim_id"], unique=False
        )
        batch_op.create_foreign_key(
            "fk_ogrenci_kaydi_kaynak_teslim_id",
            "teslim",
            ["kaynak_teslim_id"],
            ["id"],
            ondelete="SET NULL",
        )


def downgrade() -> None:
    with op.batch_alter_table("ogrenci_kaydi", schema=None) as batch_op:
        batch_op.drop_constraint("fk_ogrenci_kaydi_kaynak_teslim_id", type_="foreignkey")
        batch_op.drop_index(batch_op.f("ix_ogrenci_kaydi_kaynak_teslim_id"))
        batch_op.drop_column("kaynak_teslim_id")

    with op.batch_alter_table("odev", schema=None) as batch_op:
        batch_op.drop_column("son_teslim_tarihi")
