"""Owner-only CSV Backup Export and Relationship-Preserving Restoration Service."""
import csv
import datetime
import io
import json
from types import SimpleNamespace
from typing import Any, Dict, List, Optional, Tuple
from fastapi import HTTPException, status
from sqlalchemy.orm import Session

from app.stores._platform.store_model import Store
from app.stores._platform.store_prefix_model import StorePrefix
from app.stores._platform.store_setting_model import StoreSetting
from app.stores.grocery.models.employee_model import Employee


BACKUP_SECTIONS = (
    "products",
    "customers",
    "suppliers",
    "bills",
    "bill_items",
    "employees",
    "expenses",
    "settings_prefixes",
)

SECTION_HEADERS: Dict[str, List[str]] = {
    "suppliers": [
        "supplier_code",
        "store_name",
        "seller_name",
        "phone",
        "email",
        "address",
        "gst_number",
        "bank_name",
        "account_holder",
        "account_number",
        "ifsc",
        "upi_id",
        "created_at",
    ],
    "customers": [
        "customer_code",
        "name",
        "phone",
        "address",
        "created_at",
    ],
    "products": [
        "product_code",
        "name",
        "supplier_code",
        "purchase_price_with_tax",
        "purchase_gst_rate",
        "purchase_unit",
        "selling_price_with_tax",
        "selling_gst_rate",
        "selling_unit",
        "available_stock",
        "low_stock_enabled",
        "low_stock_qty",
        "expiry_alert_enabled",
        "created_at",
    ],
    "bills": [
        "invoice_code",
        "customer_type",
        "customer_code",
        "walk_in_name",
        "walk_in_phone",
        "walk_in_address",
        "subtotal",
        "total_tax",
        "discount_amount",
        "grand_total",
        "paid_amount",
        "payment_method",
        "payment_status",
        "template_id",
        "created_at",
    ],
    "bill_items": [
        "invoice_code",
        "product_code",
        "product_name",
        "price_with_tax",
        "base_price",
        "gst_rate",
        "tax_amount",
        "unit",
        "qty",
        "line_total",
        "created_at",
    ],
    "employees": [
        "employee_code",
        "name",
        "phone",
        "email",
        "address",
        "role",
        "salary",
        "joining_date",
        "is_active",
        "notes",
        "created_at",
    ],
    "expenses": [
        "expense_code",
        "category",
        "amount",
        "payment_method",
        "expense_date",
        "description",
        "created_at",
    ],
    "settings_prefixes": [
        "record_type",
        "key",
        "value",
    ],
}

REQUIRED_HEADERS: Dict[str, Tuple[str, ...]] = {
    "suppliers": ("supplier_code", "store_name"),
    "customers": ("customer_code", "name"),
    "products": ("product_code", "name"),
    "bills": ("invoice_code", "grand_total"),
    "bill_items": ("invoice_code", "product_name", "qty"),
    "employees": ("name", "phone"),
    "expenses": ("category", "amount"),
    "settings_prefixes": ("record_type", "key", "value"),
}


def _resolve_store_models(store: Store):
    """Return store-specific Customer/Supplier/Product/Bill/BillItem/Expense/Setting/Prefix models."""
    from app.auth.permissions import resolve_canonical_store_type

    raw = (store.store_type or "") if store else "grocery"
    st_key = resolve_canonical_store_type(raw)
    if st_key == "grocery":
        from app.stores.grocery.models import (
            GroceryBill,
            GroceryBillItem,
            GroceryCustomer,
            GroceryExpense,
            GroceryProduct,
            GrocerySupplier,
        )

        return SimpleNamespace(
            store_key="grocery",
            Customer=GroceryCustomer,
            Supplier=GrocerySupplier,
            Product=GroceryProduct,
            Bill=GroceryBill,
            BillItem=GroceryBillItem,
            Expense=GroceryExpense,
        )

    bundle_map = {
        "clothing": "app.stores.clothing.bundle:CLOTHING_BUNDLE",
        "agro": "app.stores.agro.bundle:AGRO_BUNDLE",
        "plastic": "app.stores.plastic.bundle:PLASTIC_BUNDLE",
        "handloom": "app.stores.handloom.bundle:HANDLOOM_BUNDLE",
        "furniture": "app.stores.furniture.bundle:FURNITURE_BUNDLE",
        "bookstore": "app.stores.bookstore.bundle:BOOKSTORE_BUNDLE",
        "medical": "app.stores.medical.bundle:MEDICAL_BUNDLE",
    }
    target = bundle_map.get(st_key)
    if target:
        import importlib

        mod_path, attr = target.split(":")
        mod = importlib.import_module(mod_path)
        return getattr(mod, attr)
    return _resolve_store_models(SimpleNamespace(store_type="grocery"))


def _parse_range(
    start_date: Optional[str],
    end_date: Optional[str],
) -> Tuple[Optional[datetime.datetime], Optional[datetime.datetime]]:
    start_dt = None
    end_dt = None
    if start_date and start_date.strip():
        try:
            d = datetime.date.fromisoformat(start_date.strip()[:10])
            start_dt = datetime.datetime.combine(d, datetime.time.min, tzinfo=datetime.timezone.utc)
        except ValueError:
            raise HTTPException(status_code=400, detail=f"Invalid start_date '{start_date}'. Use YYYY-MM-DD.")
    if end_date and end_date.strip():
        try:
            d = datetime.date.fromisoformat(end_date.strip()[:10])
            end_dt = datetime.datetime.combine(d, datetime.time.max, tzinfo=datetime.timezone.utc)
        except ValueError:
            raise HTTPException(status_code=400, detail=f"Invalid end_date '{end_date}'. Use YYYY-MM-DD.")
    if start_dt and end_dt and end_dt < start_dt:
        raise HTTPException(status_code=400, detail="end_date cannot be earlier than start_date.")
    return start_dt, end_dt


def _apply_date_filter(query, col, start_dt: Optional[datetime.datetime], end_dt: Optional[datetime.datetime]):
    if start_dt is not None:
        query = query.filter(col >= start_dt.replace(tzinfo=None))
    if end_dt is not None:
        query = query.filter(col <= end_dt.replace(tzinfo=None))
    return query


def _to_csv(headers: List[str], rows: List[Dict[str, Any]]) -> str:
    buf = io.StringIO()
    writer = csv.DictWriter(buf, fieldnames=headers, extrasaction="ignore")
    writer.writeheader()
    for row in rows:
        cleaned = {
            h: ("" if row.get(h) is None else str(row.get(h)))
            for h in headers
        }
        writer.writerow(cleaned)
    return buf.getvalue()


def _parse_csv(section: str, csv_text: str) -> List[Dict[str, str]]:
    text = (csv_text or "").lstrip("\ufeff").strip()
    if not text:
        return []
    reader = csv.DictReader(io.StringIO(text))
    if not reader.fieldnames:
        raise HTTPException(status_code=400, detail=f"CSV for '{section}' is missing a valid header row.")
    header_set = {h.strip() for h in reader.fieldnames if h}
    req = REQUIRED_HEADERS.get(section, ())
    missing = [col for col in req if col not in header_set]
    if missing:
        raise HTTPException(
            status_code=400,
            detail=f"Invalid '{section}' CSV header. Missing required columns: {', '.join(missing)}",
        )
    rows: List[Dict[str, str]] = []
    for raw in reader:
        norm = {(k.strip() if k else ""): (v.strip() if isinstance(v, str) else "") for k, v in raw.items()}
        if any(val != "" for val in norm.values()):
            rows.append(norm)
    return rows


def _as_bool(val: str, default: bool = False) -> bool:
    s = (val or "").strip().lower()
    if s in ("true", "1", "yes", "y"):
        return True
    if s in ("false", "0", "no", "n"):
        return False
    return default


def _as_float(val: str, default: float = 0.0) -> float:
    try:
        return float(val) if (val or "").strip() != "" else default
    except (TypeError, ValueError):
        return default


def _as_date(val: str) -> Optional[datetime.date]:
    s = (val or "").strip()[:10]
    if not s:
        return None
    try:
        return datetime.date.fromisoformat(s)
    except ValueError:
        return None


def _as_datetime(val: str, fallback: Optional[datetime.datetime] = None) -> datetime.datetime:
    s = (val or "").strip()
    if s:
        try:
            dt = datetime.datetime.fromisoformat(s.replace("Z", "+00:00"))
            return dt.replace(tzinfo=None)
        except ValueError:
            d = _as_date(s)
            if d:
                return datetime.datetime.combine(d, datetime.time.min)
    return (fallback or datetime.datetime.now(datetime.timezone.utc)).replace(tzinfo=None)


class CsvBackupService:
    """Read-only CSV export and duplicate-safe CSV restore restricted to store owners."""

    @staticmethod
    def resolve_sections(sections: Optional[List[str]]) -> List[str]:
        if not sections:
            return list(BACKUP_SECTIONS)
        cleaned = [s.strip().lower() for s in sections if s and s.strip()]
        if not cleaned or "all" in cleaned:
            return list(BACKUP_SECTIONS)
        invalid = [s for s in cleaned if s not in BACKUP_SECTIONS]
        if invalid:
            raise HTTPException(status_code=400, detail=f"Unsupported backup sections: {', '.join(invalid)}")
        # If bills is requested, include bill_items unless omitted? Keep exact requested sections,
        # and automatically ensure bill_items is easy to include.
        out = []
        for s in cleaned:
            if s not in out:
                out.append(s)
        if "bills" in out and "bill_items" not in out:
            out.append("bill_items")
        return out

    @staticmethod
    def export_csv_sections(
        db: Session,
        store: Store,
        sections: Optional[List[str]] = None,
        start_date: Optional[str] = None,
        end_date: Optional[str] = None,
    ) -> Dict[str, Any]:
        selected = CsvBackupService.resolve_sections(sections)
        start_dt, end_dt = _parse_range(start_date, end_date)
        M = _resolve_store_models(store)
        stamp = datetime.date.today().isoformat()

        # Preload suppliers/customers/bills maps for foreign-key natural code export
        all_supps = db.query(M.Supplier).filter(M.Supplier.store_id == store.id, M.Supplier.is_deleted == False).all()
        supp_code_by_id = {s.id: s.supplier_code for s in all_supps}

        all_custs = db.query(M.Customer).filter(M.Customer.store_id == store.id, M.Customer.is_deleted == False).all()
        cust_code_by_id = {c.id: c.customer_code for c in all_custs}

        all_prods = db.query(M.Product).filter(M.Product.store_id == store.id, M.Product.is_deleted == False).all()
        prod_code_by_id = {p.id: p.product_code for p in all_prods}

        files: Dict[str, Dict[str, Any]] = {}
        total_rows = 0

        for sec in selected:
            rows: List[Dict[str, Any]] = []
            if sec == "suppliers":
                q = db.query(M.Supplier).filter(M.Supplier.store_id == store.id, M.Supplier.is_deleted == False)
                q = _apply_date_filter(q, M.Supplier.created_at, start_dt, end_dt)
                for s in q.order_by(M.Supplier.id.asc()).all():
                    rows.append({
                        "supplier_code": s.supplier_code,
                        "store_name": s.store_name,
                        "seller_name": s.seller_name,
                        "phone": s.phone,
                        "email": s.email or "",
                        "address": s.address or "",
                        "gst_number": s.gst_number or "",
                        "bank_name": s.bank_name or "",
                        "account_holder": s.account_holder or "",
                        "account_number": s.account_number or "",
                        "ifsc": s.ifsc or "",
                        "upi_id": s.upi_id or "",
                        "created_at": s.created_at.isoformat() if s.created_at else "",
                    })
            elif sec == "customers":
                q = db.query(M.Customer).filter(M.Customer.store_id == store.id, M.Customer.is_deleted == False)
                q = _apply_date_filter(q, M.Customer.created_at, start_dt, end_dt)
                for c in q.order_by(M.Customer.id.asc()).all():
                    rows.append({
                        "customer_code": c.customer_code,
                        "name": c.name,
                        "phone": c.phone,
                        "address": c.address or "",
                        "created_at": c.created_at.isoformat() if c.created_at else "",
                    })
            elif sec == "products":
                q = db.query(M.Product).filter(M.Product.store_id == store.id, M.Product.is_deleted == False)
                q = _apply_date_filter(q, M.Product.created_at, start_dt, end_dt)
                for p in q.order_by(M.Product.name.asc()).all():
                    rows.append({
                        "product_code": p.product_code,
                        "name": p.name,
                        "supplier_code": supp_code_by_id.get(p.supplier_id, "") if p.supplier_id else "",
                        "purchase_price_with_tax": p.purchase_price_with_tax,
                        "purchase_gst_rate": p.purchase_gst_rate,
                        "purchase_unit": p.purchase_unit,
                        "selling_price_with_tax": p.selling_price_with_tax,
                        "selling_gst_rate": p.selling_gst_rate,
                        "selling_unit": p.selling_unit,
                        "available_stock": p.available_stock,
                        "low_stock_enabled": bool(p.low_stock_enabled),
                        "low_stock_qty": p.low_stock_qty,
                        "expiry_alert_enabled": bool(p.expiry_alert_enabled),
                        "created_at": p.created_at.isoformat() if p.created_at else "",
                    })
            elif sec == "bills":
                q = db.query(M.Bill).filter(M.Bill.store_id == store.id, M.Bill.is_deleted == False)
                q = _apply_date_filter(q, M.Bill.created_at, start_dt, end_dt)
                for b in q.order_by(M.Bill.id.asc()).all():
                    rows.append({
                        "invoice_code": b.invoice_code,
                        "customer_type": b.customer_type,
                        "customer_code": cust_code_by_id.get(b.customer_id, "") if b.customer_id else "",
                        "walk_in_name": b.walk_in_name or "",
                        "walk_in_phone": b.walk_in_phone or "",
                        "walk_in_address": b.walk_in_address or "",
                        "subtotal": b.subtotal,
                        "total_tax": b.total_tax,
                        "discount_amount": b.discount_amount,
                        "grand_total": b.grand_total,
                        "paid_amount": b.paid_amount,
                        "payment_method": b.payment_method,
                        "payment_status": b.payment_status,
                        "template_id": b.template_id,
                        "created_at": b.created_at.isoformat() if b.created_at else "",
                    })
            elif sec == "bill_items":
                q = db.query(M.Bill).filter(M.Bill.store_id == store.id, M.Bill.is_deleted == False)
                q = _apply_date_filter(q, M.Bill.created_at, start_dt, end_dt)
                bills = q.all()
                inv_by_id = {b.id: b.invoice_code for b in bills}
                if inv_by_id:
                    items = db.query(M.BillItem).filter(
                        M.BillItem.store_id == store.id,
                        M.BillItem.bill_id.in_(list(inv_by_id.keys())),
                    ).all()
                    for it in items:
                        rows.append({
                            "invoice_code": inv_by_id.get(it.bill_id, ""),
                            "product_code": prod_code_by_id.get(it.product_id, "") if it.product_id else "",
                            "product_name": it.product_name,
                            "price_with_tax": it.price_with_tax,
                            "base_price": it.base_price,
                            "gst_rate": it.gst_rate,
                            "tax_amount": it.tax_amount,
                            "unit": it.unit,
                            "qty": it.qty,
                            "line_total": it.line_total,
                            "created_at": it.created_at.isoformat() if it.created_at else "",
                        })
            elif sec == "employees":
                q = db.query(Employee).filter(Employee.store_id == store.id, Employee.is_deleted == False)
                q = _apply_date_filter(q, Employee.created_at, start_dt, end_dt)
                for e in q.order_by(Employee.id.asc()).all():
                    rows.append({
                        "employee_code": e.employee_code or f"EMP-{e.id:03d}",
                        "name": e.name,
                        "phone": e.phone,
                        "email": e.email or "",
                        "address": e.address or "",
                        "role": e.role,
                        "salary": float(e.salary or 0.0),
                        "joining_date": e.joining_date.isoformat() if e.joining_date else "",
                        "is_active": bool(e.is_active),
                        "notes": e.notes or "",
                        "created_at": e.created_at.isoformat() if e.created_at else "",
                    })
            elif sec == "expenses":
                q = db.query(M.Expense).filter(M.Expense.store_id == store.id, M.Expense.is_deleted == False)
                q = _apply_date_filter(q, M.Expense.expense_date, start_dt, end_dt)
                for ex in q.order_by(M.Expense.id.asc()).all():
                    rows.append({
                        "expense_code": ex.expense_code,
                        "category": ex.category,
                        "amount": ex.amount,
                        "payment_method": ex.payment_method,
                        "expense_date": ex.expense_date.isoformat() if ex.expense_date else "",
                        "description": ex.description or "",
                        "created_at": ex.created_at.isoformat() if ex.created_at else "",
                    })
            elif sec == "settings_prefixes":
                pfx = db.query(StorePrefix).filter(StorePrefix.store_id == store.id).first()
                if pfx:
                    for fld in (
                        "invoice_prefix",
                        "debit_customer_prefix",
                        "walk_in_customer_prefix",
                        "supplier_prefix",
                        "order_prefix",
                        "product_prefix",
                        "employee_prefix",
                        "return_prefix",
                        "refund_prefix",
                        "expense_prefix",
                    ):
                        rows.append({"record_type": "prefix", "key": fld, "value": getattr(pfx, fld, "")})
                st = db.query(StoreSetting).filter(StoreSetting.store_id == store.id).first()
                if st:
                    for fld in ("currency_code", "currency_symbol", "invoice_prefix", "theme_mode"):
                        rows.append({"record_type": "setting", "key": fld, "value": getattr(st, fld, "")})

            csv_content = _to_csv(SECTION_HEADERS[sec], rows)
            files[sec] = {
                "section": sec,
                "filename": f"tulsi_mart_{sec}_{stamp}.csv",
                "row_count": len(rows),
                "size_bytes": len(csv_content.encode("utf-8")),
                "csv": csv_content,
            }
            total_rows += len(rows)

        # Log audit history entry for Grocery stores without altering any business data
        if M.store_key == "grocery":
            try:
                from app.stores.grocery.models.grocery_backup_model import GroceryBackup

                total_size = sum(f["size_bytes"] for f in files.values())
                db.add(
                    GroceryBackup(
                        store_id=store.id,
                        user_id=store.user_id,
                        file_url=f"/backups/csv_export_{store.id}_{int(datetime.datetime.now().timestamp())}.csv",
                        size=total_size,
                    )
                )
                db.commit()
            except Exception:
                db.rollback()

        return {
            "success": True,
            "format": "csv",
            "store_id": store.id,
            "date_range": {"start_date": start_date, "end_date": end_date},
            "sections": selected,
            "total_rows": total_rows,
            "files": files,
        }

    @staticmethod
    def restore_csv_files(
        db: Session,
        store: Store,
        files_map: Dict[str, str],
    ) -> Dict[str, Any]:
        if not files_map:
            raise HTTPException(status_code=400, detail="At least one CSV file payload is required for restore.")

        M = _resolve_store_models(store)
        parsed: Dict[str, List[Dict[str, str]]] = {}
        for sec, csv_text in files_map.items():
            key = sec.strip().lower()
            if key not in BACKUP_SECTIONS:
                raise HTTPException(status_code=400, detail=f"Unknown CSV backup section '{sec}'.")
            parsed[key] = _parse_csv(key, csv_text)

        restored: Dict[str, int] = {}
        skipped: Dict[str, int] = {}
        now = datetime.datetime.now(datetime.timezone.utc).replace(tzinfo=None)

        try:
            # 1. Suppliers (parent of products)
            existing_supps = db.query(M.Supplier).filter(M.Supplier.store_id == store.id, M.Supplier.is_deleted == False).all()
            supp_by_code = {s.supplier_code.upper(): s for s in existing_supps if s.supplier_code}
            supp_by_phone = {s.phone.strip(): s for s in existing_supps if s.phone}

            if "suppliers" in parsed:
                c_new, c_skip = 0, 0
                for row in parsed["suppliers"]:
                    code = (row.get("supplier_code") or "").strip().upper()
                    phone = (row.get("phone") or "").strip()
                    if (code and code in supp_by_code) or (phone and phone in supp_by_phone):
                        c_skip += 1
                        continue
                    obj = M.Supplier(
                        store_id=store.id,
                        user_id=store.user_id,
                        supplier_code=code or f"SUP-R{c_new + 1:03d}",
                        store_name=row.get("store_name") or row.get("seller_name") or "Restored Supplier",
                        seller_name=row.get("seller_name") or row.get("store_name") or "Owner",
                        phone=phone or "0000000000",
                        email=row.get("email") or None,
                        address=row.get("address") or None,
                        gst_number=row.get("gst_number") or None,
                        bank_name=row.get("bank_name") or None,
                        account_holder=row.get("account_holder") or None,
                        account_number=row.get("account_number") or None,
                        ifsc=row.get("ifsc") or None,
                        upi_id=row.get("upi_id") or None,
                        created_at=_as_datetime(row.get("created_at", ""), now),
                    )
                    db.add(obj)
                    db.flush()
                    supp_by_code[obj.supplier_code.upper()] = obj
                    if obj.phone:
                        supp_by_phone[obj.phone.strip()] = obj
                    c_new += 1
                restored["suppliers"] = c_new
                skipped["suppliers"] = c_skip

            # 2. Customers (parent of bills)
            existing_custs = db.query(M.Customer).filter(M.Customer.store_id == store.id, M.Customer.is_deleted == False).all()
            cust_by_code = {c.customer_code.upper(): c for c in existing_custs if c.customer_code}
            cust_by_phone = {c.phone.strip(): c for c in existing_custs if c.phone}

            if "customers" in parsed:
                c_new, c_skip = 0, 0
                for row in parsed["customers"]:
                    code = (row.get("customer_code") or "").strip().upper()
                    phone = (row.get("phone") or "").strip()
                    if (code and code in cust_by_code) or (phone and phone in cust_by_phone):
                        c_skip += 1
                        continue
                    obj = M.Customer(
                        store_id=store.id,
                        user_id=store.user_id,
                        customer_code=code or f"CUST-R{c_new + 1:03d}",
                        name=row.get("name") or "Restored Customer",
                        phone=phone or "0000000000",
                        address=row.get("address") or None,
                        created_at=_as_datetime(row.get("created_at", ""), now),
                    )
                    db.add(obj)
                    db.flush()
                    cust_by_code[obj.customer_code.upper()] = obj
                    if obj.phone:
                        cust_by_phone[obj.phone.strip()] = obj
                    c_new += 1
                restored["customers"] = c_new
                skipped["customers"] = c_skip

            # 3. Products (resolve supplier_code -> supplier_id)
            existing_prods = db.query(M.Product).filter(M.Product.store_id == store.id, M.Product.is_deleted == False).all()
            prod_by_code = {p.product_code.upper(): p for p in existing_prods if p.product_code}
            prod_by_name = {p.name.strip().lower(): p for p in existing_prods if p.name}

            if "products" in parsed:
                c_new, c_skip = 0, 0
                for row in parsed["products"]:
                    code = (row.get("product_code") or "").strip().upper()
                    name = (row.get("name") or "").strip()
                    if (code and code in prod_by_code) or (name and name.lower() in prod_by_name):
                        c_skip += 1
                        continue
                    supp_code = (row.get("supplier_code") or "").strip().upper()
                    supp_obj = supp_by_code.get(supp_code)
                    obj = M.Product(
                        store_id=store.id,
                        user_id=store.user_id,
                        product_code=code or f"PRD-R{c_new + 1:03d}",
                        name=name or "Restored Product",
                        product_name=name or "Restored Product",
                        supplier_id=supp_obj.id if supp_obj else None,
                        purchase_price_with_tax=_as_float(row.get("purchase_price_with_tax", ""), 0.0),
                        purchase_gst_rate=_as_float(row.get("purchase_gst_rate", ""), 0.0),
                        purchase_unit=row.get("purchase_unit") or "Piece",
                        selling_price_with_tax=_as_float(row.get("selling_price_with_tax", ""), 0.0),
                        selling_gst_rate=_as_float(row.get("selling_gst_rate", ""), 0.0),
                        selling_unit=row.get("selling_unit") or "Piece",
                        available_stock=_as_float(row.get("available_stock", ""), 0.0),
                        low_stock_enabled=_as_bool(row.get("low_stock_enabled", ""), False),
                        low_stock_qty=_as_float(row.get("low_stock_qty", ""), 5.0),
                        expiry_alert_enabled=_as_bool(row.get("expiry_alert_enabled", ""), False),
                        created_at=_as_datetime(row.get("created_at", ""), now),
                    )
                    db.add(obj)
                    db.flush()
                    prod_by_code[obj.product_code.upper()] = obj
                    prod_by_name[obj.name.strip().lower()] = obj
                    c_new += 1
                restored["products"] = c_new
                skipped["products"] = c_skip

            # 4. Bills (resolve customer_code -> customer_id)
            existing_bills = db.query(M.Bill).filter(M.Bill.store_id == store.id, M.Bill.is_deleted == False).all()
            bill_by_code = {b.invoice_code.upper(): b for b in existing_bills if b.invoice_code}

            if "bills" in parsed:
                c_new, c_skip = 0, 0
                for row in parsed["bills"]:
                    inv = (row.get("invoice_code") or "").strip().upper()
                    if inv and inv in bill_by_code:
                        c_skip += 1
                        continue
                    cust_code = (row.get("customer_code") or "").strip().upper()
                    cust_obj = cust_by_code.get(cust_code)
                    obj = M.Bill(
                        store_id=store.id,
                        user_id=store.user_id,
                        invoice_code=inv or f"INV-R{c_new + 1:04d}",
                        customer_type=row.get("customer_type") or ("khata" if cust_obj else "walk_in"),
                        customer_id=cust_obj.id if cust_obj else None,
                        walk_in_name=row.get("walk_in_name") or None,
                        walk_in_phone=row.get("walk_in_phone") or None,
                        walk_in_address=row.get("walk_in_address") or None,
                        subtotal=_as_float(row.get("subtotal", ""), 0.0),
                        total_tax=_as_float(row.get("total_tax", ""), 0.0),
                        discount_amount=_as_float(row.get("discount_amount", ""), 0.0),
                        grand_total=_as_float(row.get("grand_total", ""), 0.0),
                        paid_amount=_as_float(row.get("paid_amount", ""), 0.0),
                        payment_method=(row.get("payment_method") or "CASH").upper(),
                        payment_status=(row.get("payment_status") or "paid").lower(),
                        template_id=row.get("template_id") or "modern_orange",
                        created_at=_as_datetime(row.get("created_at", ""), now),
                    )
                    db.add(obj)
                    db.flush()
                    bill_by_code[obj.invoice_code.upper()] = obj
                    c_new += 1
                restored["bills"] = c_new
                skipped["bills"] = c_skip

            # 5. Bill Items (resolve invoice_code -> bill_id, product_code -> product_id)
            if "bill_items" in parsed:
                c_new, c_skip = 0, 0
                for row in parsed["bill_items"]:
                    inv = (row.get("invoice_code") or "").strip().upper()
                    bill_obj = bill_by_code.get(inv)
                    if not bill_obj:
                        c_skip += 1
                        continue
                    pcode = (row.get("product_code") or "").strip().upper()
                    pname = (row.get("product_name") or "").strip()
                    p_obj = prod_by_code.get(pcode) or prod_by_name.get(pname.lower())
                    exists = (
                        db.query(M.BillItem)
                        .filter(
                            M.BillItem.store_id == store.id,
                            M.BillItem.bill_id == bill_obj.id,
                            M.BillItem.product_name == pname,
                        )
                        .first()
                    )
                    if exists:
                        c_skip += 1
                        continue
                    db.add(
                        M.BillItem(
                            bill_id=bill_obj.id,
                            store_id=store.id,
                            product_id=p_obj.id if p_obj else None,
                            product_name=pname or "Item",
                            price_with_tax=_as_float(row.get("price_with_tax", ""), 0.0),
                            base_price=_as_float(row.get("base_price", ""), 0.0),
                            gst_rate=_as_float(row.get("gst_rate", ""), 0.0),
                            tax_amount=_as_float(row.get("tax_amount", ""), 0.0),
                            unit=row.get("unit") or "Piece",
                            qty=_as_float(row.get("qty", ""), 1.0),
                            line_total=_as_float(row.get("line_total", ""), 0.0),
                            created_at=_as_datetime(row.get("created_at", ""), now),
                        )
                    )
                    c_new += 1
                restored["bill_items"] = c_new
                skipped["bill_items"] = c_skip

            # 6. Employees (duplicate-safe, never sets or exposes plaintext passwords)
            if "employees" in parsed:
                existing_emps = db.query(Employee).filter(Employee.store_id == store.id, Employee.is_deleted == False).all()
                emp_by_code = {(e.employee_code or "").upper(): e for e in existing_emps if e.employee_code}
                emp_by_phone = {e.phone.strip(): e for e in existing_emps if e.phone}
                emp_by_email = {e.email.strip().lower(): e for e in existing_emps if e.email}
                c_new, c_skip = 0, 0
                for row in parsed["employees"]:
                    code = (row.get("employee_code") or "").strip().upper()
                    phone = (row.get("phone") or "").strip()
                    email = (row.get("email") or "").strip().lower()
                    if (code and code in emp_by_code) or (phone and phone in emp_by_phone) or (email and email in emp_by_email):
                        c_skip += 1
                        continue
                    jdate = _as_date(row.get("joining_date", ""))
                    obj = Employee(
                        store_id=store.id,
                        employee_code=code or f"EMP-R{c_new + 1:03d}",
                        name=row.get("name") or "Restored Staff",
                        phone=phone or "0000000000",
                        email=email or None,
                        address=row.get("address") or None,
                        role=row.get("role") or "Staff",
                        salary=_as_float(row.get("salary", ""), 0.0),
                        joining_date=jdate,
                        is_active=_as_bool(row.get("is_active", ""), True),
                        notes=row.get("notes") or None,
                        has_login=False,
                    )
                    db.add(obj)
                    db.flush()
                    if obj.employee_code:
                        emp_by_code[obj.employee_code.upper()] = obj
                    if obj.phone:
                        emp_by_phone[obj.phone.strip()] = obj
                    if obj.email:
                        emp_by_email[obj.email.strip().lower()] = obj
                    c_new += 1
                restored["employees"] = c_new
                skipped["employees"] = c_skip

            # 7. Expenses
            if "expenses" in parsed:
                existing_exps = db.query(M.Expense).filter(M.Expense.store_id == store.id, M.Expense.is_deleted == False).all()
                exp_by_code = {(ex.expense_code or "").upper(): ex for ex in existing_exps if ex.expense_code}
                c_new, c_skip = 0, 0
                for row in parsed["expenses"]:
                    code = (row.get("expense_code") or "").strip().upper()
                    if code and code in exp_by_code:
                        c_skip += 1
                        continue
                    obj = M.Expense(
                        store_id=store.id,
                        user_id=store.user_id,
                        expense_code=code or f"EXP-R{c_new + 1:03d}",
                        category=row.get("category") or "Other",
                        amount=_as_float(row.get("amount", ""), 0.0),
                        payment_method=(row.get("payment_method") or "CASH").upper(),
                        expense_date=_as_datetime(row.get("expense_date", ""), now),
                        description=row.get("description") or None,
                        created_at=_as_datetime(row.get("created_at", ""), now),
                    )
                    db.add(obj)
                    db.flush()
                    exp_by_code[obj.expense_code.upper()] = obj
                    c_new += 1
                restored["expenses"] = c_new
                skipped["expenses"] = c_skip

            # 8. Store prefixes & settings
            if "settings_prefixes" in parsed:
                pfx = db.query(StorePrefix).filter(StorePrefix.store_id == store.id).first()
                c_new, c_skip = 0, 0
                for row in parsed["settings_prefixes"]:
                    rtype = (row.get("record_type") or "").strip().lower()
                    k = (row.get("key") or "").strip()
                    v = (row.get("value") or "").strip()
                    if rtype == "prefix" and pfx and hasattr(pfx, k) and v:
                        setattr(pfx, k, v.upper())
                        c_new += 1
                    else:
                        c_skip += 1
                restored["settings_prefixes"] = c_new
                skipped["settings_prefixes"] = c_skip

            db.commit()
        except HTTPException:
            db.rollback()
            raise
        except Exception as exc:
            db.rollback()
            raise HTTPException(status_code=400, detail=f"CSV restore failed: {exc}")

        return {
            "success": True,
            "message": "CSV backup restored safely without duplicates.",
            "restored": restored,
            "skipped_duplicates": skipped,
        }
