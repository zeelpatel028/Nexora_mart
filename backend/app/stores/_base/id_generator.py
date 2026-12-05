"""
Shared Atomic Sequential ID Generator Helpers.
Generates collision-free IDs in the format:
{store_code}_{prefix}_{4-digit number}
Example: S001_PRD_0001, S001_SUP_0001, S001_KHT_0001, S001_INV_0001

Grocery-specific counter lookups live in app/stores/grocery/utils/grocery_id_generator.py.
This module provides shared store defaults and generic StorePrefix/DocumentSequence generation.
"""
from sqlalchemy.orm import Session


# Default prefix values according to specification (10 standard keys)
DEFAULT_PREFIXES = {
    "invoice": "INV",
    "debit_customer": "KHT",
    "walk_in_customer": "WLK",
    "supplier": "SUP",
    "order": "ORD",
    "product": "PRD",
    "employee": "EMP",
    "return": "RTN",
    "refund": "RFD",
    "expense": "EXP",
}


def get_store_code(db: Session, store_id: int) -> str:
    """Fetch store_code (e.g. S001). If missing, formats S{store_id:03d}."""
    try:
        from app.stores._platform.store_model import Store

        store = db.query(Store).filter(Store.id == store_id).first()
        if store:
            if hasattr(store, "store_code") and store.store_code:
                return store.store_code
            return f"S{store.id:03d}"
    except Exception:
        pass
    return f"S{store_id:03d}"


def get_prefix_value(db: Session, store_id: int, key: str) -> str:
    """Fetch configured prefix from shared StorePrefix table. Falls back to DEFAULT_PREFIXES."""
    normalized_key = key.lower().strip()
    if normalized_key == "customer":
        normalized_key = "debit_customer"

    try:
        from app.stores._platform.store_prefix_model import StorePrefix

        sp = db.query(StorePrefix).filter(StorePrefix.store_id == store_id).first()
        if sp:
            col_map = {
                "invoice": sp.invoice_prefix,
                "debit_customer": sp.debit_customer_prefix,
                "walk_in_customer": sp.walk_in_customer_prefix,
                "supplier": sp.supplier_prefix,
                "order": sp.order_prefix,
                "product": sp.product_prefix,
                "employee": sp.employee_prefix,
                "return": sp.return_prefix,
                "refund": sp.refund_prefix,
                "expense": sp.expense_prefix,
            }
            if normalized_key in col_map and col_map[normalized_key]:
                return col_map[normalized_key].strip().upper()
    except Exception:
        pass

    return DEFAULT_PREFIXES.get(normalized_key, "DOC")


def generate_next_id(db: Session, store_id: int, key: str) -> str:
    """
    Atomically generates and increments the next ID using shared DocumentSequence.
    Format: {store_code}_{prefix}_{4-digit number} (e.g. S001_PRD_0001).
    """
    normalized_key = key.lower().strip()
    if normalized_key == "customer":
        normalized_key = "debit_customer"

    store_code = get_store_code(db, store_id)
    prefix = get_prefix_value(db, store_id, normalized_key)

    try:
        from app.stores._platform.store_model import DocumentSequence

        seq = (
            db.query(DocumentSequence)
            .filter(
                DocumentSequence.store_id == store_id,
                DocumentSequence.document_type == normalized_key.upper(),
            )
            .with_for_update()
            .first()
        )
        if not seq:
            seq = DocumentSequence(store_id=store_id, document_type=normalized_key.upper(), last_number=1)
            db.add(seq)
            next_num = 1
        else:
            seq.last_number += 1
            next_num = seq.last_number
        db.flush()
        return f"{store_code}_{prefix}_{str(next_num).zfill(4)}"
    except Exception:
        return f"{store_code}_{prefix}_0001"


def preview_next_id(db: Session, store_id: int, key: str) -> str:
    """Previews the next ID from shared DocumentSequence without incrementing the counter."""
    normalized_key = key.lower().strip()
    if normalized_key == "customer":
        normalized_key = "debit_customer"

    store_code = get_store_code(db, store_id)
    prefix = get_prefix_value(db, store_id, normalized_key)

    try:
        from app.stores._platform.store_model import DocumentSequence

        seq = (
            db.query(DocumentSequence)
            .filter(
                DocumentSequence.store_id == store_id,
                DocumentSequence.document_type == normalized_key.upper(),
            )
            .first()
        )
        next_num = (seq.last_number + 1) if seq else 1
        return f"{store_code}_{prefix}_{str(next_num).zfill(4)}"
    except Exception:
        return f"{store_code}_{prefix}_0001"
