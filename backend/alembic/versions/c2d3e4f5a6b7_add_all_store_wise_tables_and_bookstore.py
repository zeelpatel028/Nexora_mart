"""add_all_store_wise_tables_and_bookstore

Revision ID: c2d3e4f5a6b7
Revises: b1c2d3e4f5a6
Create Date: 2026-12-03 20:30:00.000000

Creates store-specific tables (<store>_customer, <store>_supplier, <store>_product,
<store>_product_batch, <store>_purchase_order, <store>_bill, <store>_bill_item,
<store>_setting, <store>_prefix, <store>_id_counter, <store>_expense) for all
non-grocery stores (clothing, agro, plastic, handloom, furniture, bookstore, medical)
without altering or dropping any existing grocery or core tables.
Also migrates mobile_electronics store_type to bookstore safely.
"""
from typing import Sequence, Union
from alembic import op
import sqlalchemy as sa


revision: str = "c2d3e4f5a6b7"
down_revision: Union[str, Sequence[str], None] = "b1c2d3e4f5a6"
branch_labels: Union[str, Sequence[str], None] = None
depends_on: Union[str, Sequence[str], None] = None


_STORE_KEYS = (
    "clothing",
    "agro",
    "plastic",
    "handloom",
    "furniture",
    "bookstore",
    "medical",
)


def upgrade() -> None:
    bind = op.get_bind()
    insp = sa.inspect(bind)
    existing_tables = set(insp.get_table_names())

    # 1. Create all new <store>_* tables from SQLAlchemy metadata without touching existing tables
    from app.stores._platform.database import Base
    from app.stores._base.models_registry import register_all_models

    register_all_models()

    target_table_names = set()
    for sk in _STORE_KEYS:
        for suffix in (
            "customer",
            "supplier",
            "product",
            "product_batch",
            "purchase_order",
            "bill",
            "bill_item",
            "setting",
            "prefix",
            "id_counter",
            "expense",
        ):
            target_table_names.add(f"{sk}_{suffix}")

    tables_to_create = [
        tbl for name, tbl in Base.metadata.tables.items()
        if name in target_table_names and name not in existing_tables
    ]
    if tables_to_create:
        Base.metadata.create_all(bind=bind, tables=tables_to_create)

    # 2. Safely migrate mobile_electronics -> bookstore in store_types if present
    if "store_types" in existing_tables:
        has_book = bind.execute(
            sa.text("SELECT id FROM store_types WHERE LOWER(code) = 'bookstore' LIMIT 1")
        ).fetchone()
        if not has_book:
            bind.execute(
                sa.text(
                    "UPDATE store_types SET code = 'bookstore', name = 'Bookstore', "
                    "icon = 'menu-book', "
                    "description = 'Books, academic textbooks, novels, notebooks, and stationery goods.' "
                    "WHERE LOWER(code) = 'mobile_electronics'"
                )
            )


def downgrade() -> None:
    bind = op.get_bind()
    insp = sa.inspect(bind)
    existing_tables = set(insp.get_table_names())
    for sk in _STORE_KEYS:
        for suffix in (
            "bill_item",
            "bill",
            "purchase_order",
            "product_batch",
            "product",
            "supplier",
            "customer",
            "setting",
            "prefix",
            "id_counter",
            "expense",
        ):
            tname = f"{sk}_{suffix}"
            if tname in existing_tables:
                op.drop_table(tname)
