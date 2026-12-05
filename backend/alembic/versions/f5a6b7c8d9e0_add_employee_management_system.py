"""add_employee_management_system

Revision ID: f5a6b7c8d9e0
Revises: e4f5a6b7c8d9
Create Date: 2026-12-05 00:35:00.000000

Adds employee management columns on `employees` and creates
`employee_permissions`, `employee_salaries`, and `employee_leaves` tables.
"""
from typing import Sequence, Union
from alembic import op
import sqlalchemy as sa


revision: str = "f5a6b7c8d9e0"
down_revision: Union[str, Sequence[str], None] = "e4f5a6b7c8d9"
branch_labels: Union[str, Sequence[str], None] = None
depends_on: Union[str, Sequence[str], None] = None


def upgrade() -> None:
    bind = op.get_bind()
    insp = sa.inspect(bind)
    existing_tables = set(insp.get_table_names())

    from app.stores._platform.database import Base
    from app.stores._base.models_registry import register_all_models

    register_all_models()

    if "employees" in existing_tables:
        existing_cols = {c["name"] for c in insp.get_columns("employees")}
        cols_to_add = [
            ("employee_code", sa.String(50), True, None),
            ("address", sa.String(500), True, None),
            ("joining_date", sa.Date(), True, None),
            ("notes", sa.Text(), True, None),
            ("has_login", sa.Boolean(), False, sa.text("0")),
            ("login_email", sa.String(255), True, None),
            ("last_credential_generated_at", sa.DateTime(), True, None),
            ("is_deleted", sa.Boolean(), False, sa.text("0")),
        ]
        for col_name, col_type, nullable, server_default in cols_to_add:
            if col_name not in existing_cols:
                op.add_column(
                    "employees",
                    sa.Column(col_name, col_type, nullable=nullable, server_default=server_default),
                )

        existing_indexes = {ix["name"] for ix in insp.get_indexes("employees")}
        for ix_name, cols in [
            ("ix_employees_employee_code", ["employee_code"]),
            ("ix_employees_login_email", ["login_email"]),
            ("ix_employees_is_deleted", ["is_deleted"]),
            ("ix_employees_store_active_deleted", ["store_id", "is_active", "is_deleted"]),
            ("ix_employees_store_user", ["store_id", "user_id"]),
        ]:
            if ix_name not in existing_indexes:
                try:
                    op.create_index(ix_name, "employees", cols)
                except Exception:
                    pass
    else:
        Base.metadata.tables["employees"].create(bind=bind, checkfirst=True)

    for tbl_name in ("employee_permissions", "employee_salaries", "employee_leaves"):
        if tbl_name not in existing_tables and tbl_name in Base.metadata.tables:
            Base.metadata.tables[tbl_name].create(bind=bind, checkfirst=True)


def downgrade() -> None:
    pass
