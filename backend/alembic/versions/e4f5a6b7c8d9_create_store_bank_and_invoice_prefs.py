"""create_store_bank_and_invoice_prefs

Revision ID: e4f5a6b7c8d9
Revises: d3e4f5a6b7c8
Create Date: 2026-12-03 22:05:00.000000

Ensures store_bank_details and store_invoice_preferences tables (and any missing
ORM columns on stores/store_* tables) exist cleanly across MySQL and SQLite.
"""
from typing import Sequence, Union
from alembic import op
import sqlalchemy as sa


revision: str = "e4f5a6b7c8d9"
down_revision: Union[str, Sequence[str], None] = "d3e4f5a6b7c8"
branch_labels: Union[str, Sequence[str], None] = None
depends_on: Union[str, Sequence[str], None] = None


def upgrade() -> None:
    bind = op.get_bind()
    insp = sa.inspect(bind)
    existing = set(insp.get_table_names())

    from app.stores._platform.database import Base
    from app.stores._base.models_registry import register_all_models

    register_all_models()

    for tbl_name in ("store_bank_details", "store_invoice_preferences", "grocery_invoices_legacy"):
        if tbl_name not in existing and tbl_name in Base.metadata.tables:
            Base.metadata.tables[tbl_name].create(bind=bind, checkfirst=True)


def downgrade() -> None:
    pass
