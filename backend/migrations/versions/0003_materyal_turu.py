"""ders belgesi materyal turu kolonu (rapor §4 workflow katmani: PDF, yillik plan, kitap)

Revision ID: 0003
Revises: 0002
Create Date: 2026-12-09 20:20:00.000000
"""
from alembic import op
import sqlalchemy as sa


revision = "0003"
down_revision = "0002"
branch_labels = None
depends_on = None


def upgrade() -> None:
    with op.batch_alter_table("ders_belgesi", schema=None) as batch_op:
        batch_op.add_column(
            sa.Column(
                "materyal_turu",
                sa.String(length=30),
                nullable=False,
                server_default="ders_notu",
            )
        )


def downgrade() -> None:
    with op.batch_alter_table("ders_belgesi", schema=None) as batch_op:
        batch_op.drop_column("materyal_turu")
