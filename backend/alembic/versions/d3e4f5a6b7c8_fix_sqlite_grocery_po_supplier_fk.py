"""fix_sqlite_grocery_po_supplier_fk

Revision ID: d3e4f5a6b7c8
Revises: c2d3e4f5a6b7
Create Date: 2026-12-03 21:08:00.000000

Rebuilds grocery_purchase_orders on SQLite if its supplier_id foreign key still
points to legacy `suppliers` instead of `grocery_suppliers`, and ensures
product_alerts.expiry_date and product_clothing_details.color/specifications exist.
"""
from typing import Sequence, Union
from alembic import op
import sqlalchemy as sa


revision: str = "d3e4f5a6b7c8"
down_revision: Union[str, Sequence[str], None] = "c2d3e4f5a6b7"
branch_labels: Union[str, Sequence[str], None] = None
depends_on: Union[str, Sequence[str], None] = None


def _ensure_column(insp, tables: set[str], table_name: str, col_name: str, col_def: sa.Column) -> None:
    if table_name not in tables:
        return
    cols = {c["name"] for c in insp.get_columns(table_name)}
    if col_name not in cols:
        op.add_column(table_name, col_def)


def upgrade() -> None:
    bind = op.get_bind()
    insp = sa.inspect(bind)
    tables = set(insp.get_table_names())

    # 1. Ensure legacy shared product tables match ORM columns
    _ensure_column(insp, tables, "product_alerts", "expiry_date", sa.Column("expiry_date", sa.DateTime(), nullable=True))
    _ensure_column(insp, tables, "product_clothing_details", "color", sa.Column("color", sa.String(50), nullable=True))
    _ensure_column(insp, tables, "product_clothing_details", "specifications", sa.Column("specifications", sa.JSON(), nullable=True))

    # 2. Fix grocery_purchase_orders.supplier_id FK if it still references legacy `suppliers`
    if (
        "stores" not in tables
        or "grocery_purchase_orders" not in tables
        or "grocery_suppliers" not in tables
    ):
        return

    fks = insp.get_foreign_keys("grocery_purchase_orders")
    has_legacy_supplier_fk = any(
        fk.get("referred_table") == "suppliers"
        for fk in fks
    )
    if not has_legacy_supplier_fk:
        return

    if bind.dialect.name != "sqlite":
        for fk in fks:
            if fk.get("referred_table") == "suppliers" and fk.get("name"):
                op.drop_constraint(fk["name"], "grocery_purchase_orders", type_="foreignkey")
        op.create_foreign_key(
            "fk_grocery_po_grocery_supplier_id",
            "grocery_purchase_orders",
            "grocery_suppliers",
            ["supplier_id"],
            ["id"],
            ondelete="SET NULL",
        )
        return

    from app.stores.grocery.models.grocery_purchase_order_model import GroceryPurchaseOrder

    rows = bind.execute(sa.text("SELECT * FROM grocery_purchase_orders")).mappings().all()
    saved = [dict(r) for r in rows]

    op.drop_table("grocery_purchase_orders")
    GroceryPurchaseOrder.__table__.create(bind=bind, checkfirst=True)

    valid_supp_ids = {
        r[0] for r in bind.execute(sa.text("SELECT id FROM grocery_suppliers")).fetchall()
    }
    valid_prod_ids = set()
    if "grocery_products" in tables:
        valid_prod_ids = {
            r[0] for r in bind.execute(sa.text("SELECT id FROM grocery_products")).fetchall()
        }

    target_cols = {c.name for c in GroceryPurchaseOrder.__table__.columns}
    for r in saved:
        clean = {k: v for k, v in r.items() if k in target_cols}
        if clean.get("supplier_id") is not None and clean["supplier_id"] not in valid_supp_ids:
            clean["supplier_id"] = None
        if clean.get("product_id") is not None and clean["product_id"] not in valid_prod_ids:
            clean["product_id"] = None
        if clean:
            bind.execute(GroceryPurchaseOrder.__table__.insert().values(**clean))


def downgrade() -> None:
    pass
