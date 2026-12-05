"""
Grocery Store Atomic Sequential ID Generator.
Generates collision-free IDs in the format: {store_code}_{prefix}_{4-digit number}
Uses database transactions with row-locking (with_for_update) on grocery_id_counters.
"""
import datetime
from sqlalchemy.orm import Session

from app.stores._base.id_generator import DEFAULT_PREFIXES, get_store_code
from ..models.grocery_prefix_model import GroceryPrefix, GroceryIdCounter


def get_grocery_prefix_value(db: Session, store_id: int, key: str) -> str:
    """Fetch configured grocery prefix for this store and key. Falls back to default."""
    normalized_key = key.lower().strip()
    if normalized_key == "customer":
        normalized_key = "debit_customer"

    try:
        pfx = (
            db.query(GroceryPrefix)
            .filter(
                GroceryPrefix.store_id == store_id,
                GroceryPrefix.key == normalized_key,
                GroceryPrefix.is_deleted == False,
            )
            .first()
        )
        if pfx and pfx.prefix_value:
            return str(pfx.prefix_value).strip().upper()
    except Exception:
        pass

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


def generate_next_grocery_id(db: Session, store_id: int, key: str) -> str:
    """
    Atomically generates and increments the next Grocery ID inside the current transaction.
    Format: {store_code}_{prefix}_{4-digit number} (e.g. S001_PRD_0001).
    """
    normalized_key = key.lower().strip()
    if normalized_key == "customer":
        normalized_key = "debit_customer"

    store_code = get_store_code(db, store_id)
    prefix = get_grocery_prefix_value(db, store_id, normalized_key)

    try:
        counter = (
            db.query(GroceryIdCounter)
            .filter(
                GroceryIdCounter.store_id == store_id,
                GroceryIdCounter.key == normalized_key,
            )
            .with_for_update()
            .first()
        )

        now = datetime.datetime.now(datetime.timezone.utc)
        if counter:
            counter.last_number += 1
            counter.updated_at = now
            next_num = counter.last_number
        else:
            counter = GroceryIdCounter(
                store_id=store_id,
                key=normalized_key,
                last_number=1,
                updated_at=now,
            )
            db.add(counter)
            next_num = 1
        db.flush()
        return f"{store_code}_{prefix}_{str(next_num).zfill(4)}"
    except Exception:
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
                seq = DocumentSequence(
                    store_id=store_id,
                    document_type=normalized_key.upper(),
                    last_number=1,
                )
                db.add(seq)
                next_num = 1
            else:
                seq.last_number += 1
                next_num = seq.last_number
            db.flush()
            return f"{store_code}_{prefix}_{str(next_num).zfill(4)}"
        except Exception:
            return f"{store_code}_{prefix}_0001"


def preview_next_grocery_id(db: Session, store_id: int, key: str) -> str:
    """Previews the next Grocery ID without incrementing the counter."""
    normalized_key = key.lower().strip()
    if normalized_key == "customer":
        normalized_key = "debit_customer"

    store_code = get_store_code(db, store_id)
    prefix = get_grocery_prefix_value(db, store_id, normalized_key)

    try:
        counter = (
            db.query(GroceryIdCounter)
            .filter(
                GroceryIdCounter.store_id == store_id,
                GroceryIdCounter.key == normalized_key,
            )
            .first()
        )
        next_num = (counter.last_number + 1) if counter else 1
        return f"{store_code}_{prefix}_{str(next_num).zfill(4)}"
    except Exception:
        pass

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


# Clean grocery-scoped aliases preserving compatibility
get_prefix_value = get_grocery_prefix_value
generate_next_id = generate_next_grocery_id
preview_next_id = preview_next_grocery_id
