"""Platform schema migration helpers (Employee Management & Invoice Preferences)."""

import importlib.util
from pathlib import Path
from alembic.migration import MigrationContext
from alembic.operations import Operations
from sqlalchemy import Column, String, inspect


def ensure_employee_schema(bind_engine) -> None:
    """Idempotently run employee management migration `f5a6b7c8d9e0` against an engine."""
    emp_mig_path = (
        Path(__file__).resolve().parent.parent.parent.parent
        / "alembic"
        / "versions"
        / "f5a6b7c8d9e0_add_employee_management_system.py"
    )
    spec = importlib.util.spec_from_file_location("emp_mig_f5a6b7c8d9e0", emp_mig_path)
    mod = importlib.util.module_from_spec(spec)
    assert spec and spec.loader
    spec.loader.exec_module(mod)
    with bind_engine.begin() as conn:
        mc = MigrationContext.configure(conn)
        with Operations.context(mc):
            mod.upgrade()


def ensure_invoice_pref_schema(bind_engine) -> None:
    """Idempotently ensure `accent_color` column exists on `store_invoice_preferences`."""
    try:
        with bind_engine.begin() as conn:
            insp = inspect(conn)
            if "store_invoice_preferences" not in insp.get_table_names():
                return
            cols = {c["name"] for c in insp.get_columns("store_invoice_preferences")}
            if "accent_color" not in cols:
                mc = MigrationContext.configure(conn)
                op = Operations(mc)
                op.add_column(
                    "store_invoice_preferences",
                    Column("accent_color", String(30), nullable=True, server_default="#F57C00"),
                )
    except Exception:
        pass
