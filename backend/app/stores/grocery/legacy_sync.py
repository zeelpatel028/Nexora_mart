"""
Idempotent Legacy-to-Grocery Data Sync
Safely migrates and backfills existing Grocery/Supermarket store records
from legacy tables (products/product_pricing/product_inventory, customers,
suppliers, invoices/invoice_items, payments) into the isolated grocery_*
tables without deleting or fabricating any records.
"""
import datetime
import uuid
from typing import Dict, Any
from sqlalchemy import inspect, text
from sqlalchemy.orm import Session

from ...models.store import Store
from app.common.id_generator import generate_next_id
from .seed_demo import is_grocery_store
from .grocery_supplier.models import GrocerySupplier
from .grocery_supplier.cache import invalidate_suppliers_cache
from .grocery_khata_customer.models import GroceryCustomer
from .grocery_khata_customer.cache import invalidate_customers_cache
from .grocery_product.models import GroceryProduct
from .grocery_product.cache import invalidate_products_cache
from .grocery_billing.models import GroceryBill, GroceryBillItem, GroceryInvoice
from .grocery_billing.cache import invalidate_billing_cache
from .grocery_finance.models import GroceryPayment


_UNIT_NORMALIZATION = {
    "piece": "Piece",
    "pc": "Piece",
    "pcs": "Piece",
    "kilogram": "Kilogram",
    "kg": "Kilogram",
    "gram": "Gram",
    "g": "Gram",
    "liter": "Litre",
    "litre": "Litre",
    "l": "Litre",
    "milliliter": "Millilitre",
    "millilitre": "Millilitre",
    "ml": "Millilitre",
    "packet": "Packet",
    "pkt": "Packet",
    "box": "Box",
    "dozen": "Dozen",
    "dz": "Dozen",
    "bag": "Bag",
    "bottle": "Bottle",
    "tin": "Tin",
    "pouch": "Pouch",
    "carton": "Carton",
    "tray": "Tray",
}


def _norm_unit(raw: str | None) -> str:
    if not raw:
        return "Piece"
    return _UNIT_NORMALIZATION.get(raw.strip().lower(), raw.strip().title())


def migrate_legacy_grocery_store_data(db: Session, store: Store) -> Dict[str, Any]:
    """
    Idempotently sync legacy products, suppliers, customers, and invoices into
    store-isolated grocery_* tables for Grocery / Supermarket stores.
    """
    if not store or not is_grocery_store(store):
        return {"synced": False, "reason": "not_grocery_store"}

    insp = inspect(db.bind)
    tables = set(insp.get_table_names())
    now = datetime.datetime.now(datetime.timezone.utc)
    uid = store.user_id

    counts = {
        "suppliers_added": 0,
        "customers_added": 0,
        "products_updated": 0,
        "products_added": 0,
        "bills_added": 0,
    }

    # 1. Sync Suppliers (suppliers -> grocery_suppliers)
    if "suppliers" in tables and "grocery_suppliers" in tables:
        existing_supps = db.query(GrocerySupplier).filter(
            GrocerySupplier.store_id == store.id
        ).all()
        supp_keys = {
            ((s.seller_name or "").strip().lower(), (s.phone or "").strip())
            for s in existing_supps
        }
        legacy_supps = db.execute(
            text("SELECT * FROM suppliers WHERE store_id = :sid ORDER BY id ASC"),
            {"sid": store.id},
        ).mappings().all()

        for ls in legacy_supps:
            seller = (ls.get("name") or ls.get("company_name") or "Supplier").strip()
            sname = (ls.get("company_name") or ls.get("name") or "Store Supplier").strip()
            phone = (ls.get("phone") or "").strip() or "0000000000"
            if (seller.lower(), phone) in supp_keys:
                continue
            code = generate_next_id(db, store.id, "supplier")
            gs = GrocerySupplier(
                store_id=store.id,
                user_id=uid,
                supplier_code=code,
                store_name=sname,
                seller_name=seller,
                phone=phone,
                email=ls.get("email"),
                address=ls.get("address"),
                gst_number=ls.get("gst_number"),
                is_active=bool(ls.get("is_active") if ls.get("is_active") is not None else True),
                created_at=ls.get("created_at") or now,
                updated_at=ls.get("updated_at") or now,
                is_deleted=False,
            )
            db.add(gs)
            supp_keys.add((seller.lower(), phone))
            counts["suppliers_added"] += 1
        if counts["suppliers_added"]:
            db.flush()

    # 2. Sync Customers (customers -> grocery_customers)
    cust_id_map: Dict[int, int] = {}
    if "customers" in tables and "grocery_customers" in tables:
        existing_custs = db.query(GroceryCustomer).filter(
            GroceryCustomer.store_id == store.id
        ).all()
        by_key: Dict[tuple, int] = {
            ((c.name or "").strip().lower(), (c.phone or "").strip()): c.id
            for c in existing_custs
        }
        legacy_custs = db.execute(
            text("SELECT * FROM customers WHERE store_id = :sid ORDER BY id ASC"),
            {"sid": store.id},
        ).mappings().all()

        for lc in legacy_custs:
            cname = (lc.get("name") or "Customer").strip()
            cphone = (lc.get("phone") or "").strip() or "0000000000"
            key = (cname.lower(), cphone)
            if key in by_key:
                cust_id_map[int(lc["id"])] = by_key[key]
                continue
            code = generate_next_id(db, store.id, "debit_customer")
            gc = GroceryCustomer(
                store_id=store.id,
                user_id=uid,
                customer_code=code,
                name=cname,
                phone=cphone,
                address=lc.get("address"),
                is_active=bool(lc.get("is_active") if lc.get("is_active") is not None else True),
                created_at=lc.get("created_at") or now,
                updated_at=lc.get("updated_at") or now,
                is_deleted=False,
            )
            db.add(gc)
            db.flush()
            by_key[key] = gc.id
            cust_id_map[int(lc["id"])] = gc.id
            counts["customers_added"] += 1

    # 3. Sync / Backfill Products (products + product_pricing + product_inventory -> grocery_products)
    prod_id_map: Dict[int, str] = {}
    if "products" in tables and "grocery_products" in tables:
        unit_map: Dict[int, str] = {}
        if "units" in tables:
            for u in db.execute(text("SELECT id, name FROM units")).mappings().all():
                unit_map[int(u["id"])] = _norm_unit(u.get("name"))

        gp_rows = db.query(GroceryProduct).filter(GroceryProduct.store_id == store.id).all()
        gp_cols = {c["name"] for c in insp.get_columns("grocery_products")}
        has_legacy_pid = "product_id" in gp_cols

        gp_by_legacy_pid: Dict[int, GroceryProduct] = {}
        if has_legacy_pid:
            raw_pid_rows = db.execute(
                text("SELECT id, product_id FROM grocery_products WHERE store_id = :sid AND product_id IS NOT NULL"),
                {"sid": store.id},
            ).mappings().all()
            gp_by_id = {g.id: g for g in gp_rows}
            for r in raw_pid_rows:
                if r["id"] in gp_by_id:
                    gp_by_legacy_pid[int(r["product_id"])] = gp_by_id[r["id"]]

        gp_by_name = {(g.name or g.product_name or "").strip().lower(): g for g in gp_rows}

        pricing_map: Dict[int, dict] = {}
        if "product_pricing" in tables:
            for pr in db.execute(
                text("SELECT pp.* FROM product_pricing pp JOIN products p ON p.id = pp.product_id WHERE p.store_id = :sid"),
                {"sid": store.id},
            ).mappings().all():
                pricing_map[int(pr["product_id"])] = dict(pr)

        inv_map: Dict[int, dict] = {}
        if "product_inventory" in tables:
            for iv in db.execute(
                text("SELECT pi.* FROM product_inventory pi JOIN products p ON p.id = pi.product_id WHERE p.store_id = :sid"),
                {"sid": store.id},
            ).mappings().all():
                inv_map[int(iv["product_id"])] = dict(iv)

        legacy_prods = db.execute(
            text("SELECT * FROM products WHERE store_id = :sid ORDER BY id ASC"),
            {"sid": store.id},
        ).mappings().all()

        for lp in legacy_prods:
            lpid = int(lp["id"])
            pname = (lp.get("product_name") or lp.get("name") or "Item").strip()
            is_legacy_deleted = (
                str(lp.get("status") or "").lower() == "deleted"
                or lp.get("deleted_at") is not None
            )
            pr = pricing_map.get(lpid, {})
            iv = inv_map.get(lpid, {})

            p_price = float(pr.get("purchase_price") or lp.get("purchase_price") or 0.0)
            s_price = float(pr.get("selling_price") or lp.get("selling_price") or 0.0)
            gst = float(pr.get("gst_rate") or 0.0)
            stock = float(iv.get("current_stock") or 0.0)
            min_stock = float(iv.get("minimum_stock") or lp.get("min_stock_level") or 5.0)
            u_name = unit_map.get(int(lp["unit_id"]), "Piece") if lp.get("unit_id") else _norm_unit(lp.get("unit"))

            gp = gp_by_legacy_pid.get(lpid) or gp_by_name.get(pname.lower())
            if gp:
                prod_id_map[lpid] = gp.id
                changed = False
                if is_legacy_deleted and not gp.is_deleted:
                    gp.is_deleted = True
                    gp.is_active = False
                    changed = True
                if not is_legacy_deleted:
                    if not gp.product_code:
                        gp.product_code = (lp.get("product_code") or "").strip() or generate_next_id(db, store.id, "product")
                        changed = True
                    if not gp.name:
                        gp.name = pname
                        changed = True
                    if not gp.product_name:
                        gp.product_name = pname
                        changed = True
                    if gp.user_id is None and uid is not None:
                        gp.user_id = uid
                        changed = True
                    if float(gp.purchase_price_with_tax or 0.0) == 0.0 and p_price > 0:
                        gp.purchase_price_with_tax = p_price
                        changed = True
                    if float(gp.selling_price_with_tax or 0.0) == 0.0 and s_price > 0:
                        gp.selling_price_with_tax = s_price
                        changed = True
                    if float(gp.purchase_gst_rate or 0.0) == 0.0 and gst > 0:
                        gp.purchase_gst_rate = gst
                        changed = True
                    if float(gp.selling_gst_rate or 0.0) == 0.0 and gst > 0:
                        gp.selling_gst_rate = gst
                        changed = True
                    if float(gp.available_stock or 0.0) == 0.0 and stock > 0:
                        gp.available_stock = stock
                        changed = True
                    if not gp.low_stock_enabled and min_stock > 0:
                        gp.low_stock_enabled = True
                        gp.low_stock_qty = min_stock
                        changed = True
                    if u_name != "Piece" and gp.purchase_unit == "Piece":
                        gp.purchase_unit = u_name
                        changed = True
                    if u_name != "Piece" and gp.selling_unit == "Piece":
                        gp.selling_unit = u_name
                        changed = True
                if changed:
                    gp.updated_at = now
                    counts["products_updated"] += 1
            elif not is_legacy_deleted:
                new_gp = GroceryProduct(
                    id=str(uuid.uuid4()),
                    store_id=store.id,
                    user_id=uid,
                    product_code=(lp.get("product_code") or "").strip() or generate_next_id(db, store.id, "product"),
                    name=pname,
                    product_name=pname,
                    purchase_price_with_tax=p_price,
                    purchase_gst_rate=gst,
                    purchase_unit=u_name,
                    selling_price_with_tax=s_price,
                    selling_unit=u_name,
                    selling_gst_rate=gst,
                    available_stock=stock,
                    low_stock_enabled=min_stock > 0,
                    low_stock_qty=min_stock,
                    expiry_alert_enabled=False,
                    is_active=True,
                    created_at=lp.get("created_at") or now,
                    updated_at=lp.get("updated_at") or now,
                    is_deleted=False,
                )
                db.add(new_gp)
                db.flush()
                prod_id_map[lpid] = new_gp.id
                counts["products_added"] += 1

    # 4. Sync Bills / Invoices (invoices + invoice_items -> grocery_bills + grocery_bill_items + grocery_invoices)
    if "invoices" in tables and "grocery_bills" in tables:
        existing_bill_codes = {
            r[0]
            for r in db.query(GroceryBill.invoice_code).filter(
                GroceryBill.store_id == store.id
            ).all()
        }
        legacy_invs = db.execute(
            text("SELECT * FROM invoices WHERE store_id = :sid ORDER BY id ASC"),
            {"sid": store.id},
        ).mappings().all()

        legacy_prod_names: Dict[int, str] = {}
        if "products" in tables:
            for p in db.execute(
                text("SELECT id, product_name, name FROM products WHERE store_id = :sid"),
                {"sid": store.id},
            ).mappings().all():
                legacy_prod_names[int(p["id"])] = (p.get("product_name") or p.get("name") or f"Product #{p['id']}").strip()

        for inv in legacy_invs:
            inv_code = (inv.get("invoice_number") or f"INV-{inv['id']}").strip()
            if inv_code in existing_bill_codes:
                continue

            legacy_cid = inv.get("customer_id")
            mapped_cid = cust_id_map.get(int(legacy_cid)) if legacy_cid is not None else None
            pay_status = "paid" if str(inv.get("payment_status") or "").upper() == "PAID" else "unpaid"
            pay_method = str(inv.get("payment_method") or "CASH").upper()
            cust_type = "khata" if (pay_method == "DEBIT_CUSTOMER" or pay_status == "unpaid" or mapped_cid is not None) else "walk_in"

            created_dt = inv.get("created_at") or inv.get("invoice_date") or now
            paid_dt = (inv.get("invoice_date") or created_dt) if pay_status == "paid" else None
            grand_tot = float(inv.get("total_amount") or 0.0)
            paid_amt = float(inv.get("paid_amount") or 0.0)

            bill = GroceryBill(
                store_id=store.id,
                user_id=uid,
                invoice_code=inv_code,
                customer_type=cust_type,
                customer_id=mapped_cid,
                walk_in_name="Walk-in Customer" if cust_type == "walk_in" else None,
                subtotal=float(inv.get("subtotal") or 0.0),
                total_tax=float(inv.get("tax_amount") or 0.0),
                discount_amount=float(inv.get("discount_amount") or 0.0),
                grand_total=grand_tot,
                paid_amount=paid_amt,
                payment_method=pay_method,
                payment_status=pay_status,
                paid_at=paid_dt,
                template_id="modern_orange",
                created_by=uid,
                created_at=created_dt,
                updated_at=created_dt,
                is_deleted=False,
            )
            db.add(bill)
            db.flush()

            db.add(
                GroceryInvoice(
                    store_id=store.id,
                    user_id=uid,
                    bill_id=bill.id,
                    customer_id=mapped_cid,
                    invoice_number=inv_code,
                    subtotal=bill.subtotal,
                    total_tax=bill.total_tax,
                    grand_total=bill.grand_total,
                    payment_status=pay_status,
                    template_id="modern_orange",
                    invoice_date=inv.get("invoice_date") or created_dt,
                    created_at=created_dt,
                    is_deleted=False,
                )
            )

            if "invoice_items" in tables:
                inv_items = db.execute(
                    text("SELECT * FROM invoice_items WHERE invoice_id = :iid ORDER BY id ASC"),
                    {"iid": inv["id"]},
                ).mappings().all()
                for it in inv_items:
                    lpid = int(it["product_id"]) if it.get("product_id") is not None else None
                    gp_id = prod_id_map.get(lpid) if lpid is not None else None
                    pname = legacy_prod_names.get(lpid, f"Product #{lpid}") if lpid is not None else "Item"
                    qty = float(it.get("quantity") or 1.0)
                    unit_p = float(it.get("unit_price") or 0.0)
                    line_tot = float(it.get("total_price") or round(qty * unit_p, 2))
                    tax_amt = float(it.get("tax_amount") or 0.0)
                    base_tot = max(0.0, line_tot - tax_amt)
                    base_p = round(base_tot / qty, 4) if qty > 0 else unit_p
                    gst_rate = round((tax_amt / base_tot) * 100.0, 2) if base_tot > 0 and tax_amt > 0 else 0.0
                    db.add(
                        GroceryBillItem(
                            bill_id=bill.id,
                            store_id=store.id,
                            product_id=gp_id,
                            product_name=pname,
                            price_with_tax=unit_p,
                            base_price=base_p,
                            gst_rate=gst_rate,
                            tax_amount=round(tax_amt / qty, 4) if qty > 0 else tax_amt,
                            unit="Piece",
                            qty=qty,
                            line_total=line_tot,
                            created_at=created_dt,
                        )
                    )

            if paid_amt > 0:
                db.add(
                    GroceryPayment(
                        store_id=store.id,
                        user_id=uid,
                        reference_type="bill",
                        reference_id=bill.id,
                        reference_code=inv_code,
                        amount=round(paid_amt, 2),
                        payment_method=pay_method,
                        payment_date=paid_dt or created_dt,
                        notes=inv.get("notes") or f"Invoice {inv_code}",
                        created_at=created_dt,
                    )
                )

            existing_bill_codes.add(inv_code)
            counts["bills_added"] += 1

    if any(v > 0 for v in counts.values()):
        db.commit()
        invalidate_suppliers_cache(store.id)
        invalidate_customers_cache(store.id)
        invalidate_products_cache(store.id)
        invalidate_billing_cache(store.id)

    return {"synced": True, **counts}
