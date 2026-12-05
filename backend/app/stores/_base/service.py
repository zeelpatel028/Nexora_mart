"""
Business Logic Service Layer for Store Modules.
Uses StoreQueries for all database reads and maintains strict store_id isolation.
"""
import datetime
from typing import Any, Dict, List, Optional, Tuple
from fastapi import HTTPException, status
from sqlalchemy.orm import Session

from app.stores._base.utils import compute_gst_breakdown, utc_now
from app.stores._platform.redis_client import redis_client
from app.stores._platform.store_model import Store, StoreInvoicePreference
from app.stores._base.strategy_registry import StoreTypeRegistry
from app.stores._base.id_generator import DEFAULT_PREFIXES, get_store_code
from app.stores._base.pdf import (
    _generate_fallback_pdf_statement,
    generate_invoice_pdf,
    generate_khata_statement_pdf,
)
from .models_factory import StoreModelsBundle
from .queries import StoreQueries
from .schemas import (
    StoreBillItemInput,
    StoreCustomerCreate,
    StoreCustomerPaymentPayload,
    StoreCustomerUpdate,
    StoreMakeBillRequest,
    StoreProductCreate,
    StoreProductUpdate,
    StorePurchaseOrderCreate,
    StorePurchaseOrderPayment,
    StorePurchaseOrderReceive,
    StoreSettingUpdate,
    StoreSupplierCreate,
    StoreSupplierUpdate,
)

DEFAULT_GST_RATES = [0.0, 5.0, 12.0, 18.0, 28.0]
DEFAULT_UNITS = [
    {"name": "Piece", "short_name": "piece", "symbol": "pc"},
    {"name": "Kilogram", "short_name": "kg", "symbol": "kg"},
    {"name": "Gram", "short_name": "g", "symbol": "g"},
    {"name": "Litre", "short_name": "litre", "symbol": "l"},
    {"name": "Millilitre", "short_name": "ml", "symbol": "ml"},
    {"name": "Packet", "short_name": "packet", "symbol": "pkt"},
    {"name": "Box", "short_name": "box", "symbol": "box"},
    {"name": "Set", "short_name": "set", "symbol": "set"},
    {"name": "Pair", "short_name": "pair", "symbol": "pair"},
    {"name": "Meter", "short_name": "meter", "symbol": "m"},
    {"name": "Dozen", "short_name": "dozen", "symbol": "dz"},
]


class StoreModuleService:
    # ------------------------------------------------------------------
    # ID & PREFIX MANAGEMENT
    # ------------------------------------------------------------------
    @staticmethod
    def get_or_create_prefixes(db: Session, M: StoreModelsBundle, store_id: int) -> Dict[str, str]:
        existing = StoreQueries.get_store_prefixes(db, M, store_id)
        if not existing:
            now = utc_now()
            for k, v in DEFAULT_PREFIXES.items():
                db.add(M.Prefix(store_id=store_id, key=k, prefix_value=v, created_at=now, updated_at=now))
            db.commit()
            return dict(DEFAULT_PREFIXES)
        merged = dict(DEFAULT_PREFIXES)
        merged.update(existing)
        return merged

    @staticmethod
    def update_prefixes(db: Session, M: StoreModelsBundle, store_id: int, updates: Dict[str, str]) -> Dict[str, str]:
        now = utc_now()
        for k, v in updates.items():
            norm_k = k.lower().strip()
            if norm_k not in DEFAULT_PREFIXES:
                continue
            val = str(v).strip().upper()[:20]
            if not val:
                continue
            row = StoreQueries.get_prefix_row(db, M, store_id, norm_k)
            if row:
                row.prefix_value = val
                row.is_deleted = False
                row.updated_at = now
            else:
                db.add(M.Prefix(store_id=store_id, key=norm_k, prefix_value=val, created_at=now, updated_at=now))
        db.commit()
        return StoreModuleService.get_or_create_prefixes(db, M, store_id)

    @staticmethod
    def preview_next_id(db: Session, M: StoreModelsBundle, store_id: int, key: str) -> str:
        norm_key = "debit_customer" if key.lower().strip() == "customer" else key.lower().strip()
        store_code = get_store_code(db, store_id)
        prefixes = StoreModuleService.get_or_create_prefixes(db, M, store_id)
        prefix = prefixes.get(norm_key, "DOC")
        counter = StoreQueries.get_id_counter(db, M, store_id, norm_key, for_update=False)
        next_num = (counter.last_number + 1) if counter else 1
        return f"{store_code}_{prefix}_{str(next_num).zfill(4)}"

    @staticmethod
    def generate_next_id(db: Session, M: StoreModelsBundle, store_id: int, key: str) -> str:
        norm_key = "debit_customer" if key.lower().strip() == "customer" else key.lower().strip()
        store_code = get_store_code(db, store_id)
        prefixes = StoreModuleService.get_or_create_prefixes(db, M, store_id)
        prefix = prefixes.get(norm_key, "DOC")

        counter = StoreQueries.get_id_counter(db, M, store_id, norm_key, for_update=True)
        now = utc_now()
        if counter:
            counter.last_number = int(counter.last_number or 0) + 1
            counter.updated_at = now
            next_num = counter.last_number
        else:
            counter = M.IdCounter(store_id=store_id, key=norm_key, last_number=1, updated_at=now)
            db.add(counter)
            next_num = 1
        db.flush()
        return f"{store_code}_{prefix}_{str(next_num).zfill(4)}"

    @staticmethod
    def _invalidate_store_cache(store_key: str, store_id: int) -> None:
        try:
            redis_client.delete_pattern(f"v1:{store_key}:{store_id}:*")
            if store_key == "grocery":
                redis_client.delete_pattern(f"grocery:customers:{store_id}:*")
                redis_client.delete_pattern(f"grocery:products:{store_id}:*")
                redis_client.delete_pattern(f"grocery:bills:{store_id}:*")
            redis_client.delete(f"tulsimart:store:overview:{store_id}")
        except Exception:
            pass

    # ------------------------------------------------------------------
    # HOME / DASHBOARD
    # ------------------------------------------------------------------
    @staticmethod
    def get_home_overview(db: Session, M: StoreModelsBundle, store: Store) -> Dict[str, Any]:
        cache_key = f"v1:{M.store_key}:{store.id}:home"
        cached = redis_client.get_json(cache_key)
        if cached is not None:
            return cached

        now = utc_now()
        raw = StoreQueries.get_home_metrics(db, M, store.id, now)
        low_stock_rows = raw.pop("low_stock_rows")
        expiring_rows = raw.pop("expiring_rows")
        result = {
            "store_id": store.id,
            "store_name": store.name,
            "store_type": M.store_key,
            **raw,
            "low_stock_count": len(low_stock_rows),
            "expiring_soon_count": len(expiring_rows),
            "low_stock_products": [
                {
                    "id": p.id,
                    "name": p.name,
                    "product_code": p.product_code,
                    "available_stock": p.available_stock,
                    "low_stock_qty": p.low_stock_qty,
                    "unit": p.selling_unit,
                }
                for p in low_stock_rows
            ],
            "expiring_batches": [
                {
                    "id": b.id,
                    "product_id": b.product_id,
                    "product_name": pname,
                    "remaining_qty": b.remaining_qty,
                    "expiry_date": str(b.expiry_date)[:10] if b.expiry_date else None,
                }
                for b, pname in expiring_rows
            ],
        }
        redis_client.set_json(cache_key, result, expire=30)
        return result

    # ------------------------------------------------------------------
    # CUSTOMERS
    # ------------------------------------------------------------------
    @staticmethod
    def list_customers(
        db: Session,
        M: StoreModelsBundle,
        store_id: int,
        search: Optional[str] = None,
        sort_by: str = "id",
        sort_order: str = "desc",
        page: int = 1,
        limit: int = 50,
    ) -> Tuple[List[Dict[str, Any]], int]:
        cache_key = f"v1:{M.store_key}:{store_id}:cust:{search or ''}:{sort_by}:{sort_order}:{page}:{limit}"
        cached = redis_client.get_json(cache_key)
        if cached is not None:
            return cached["items"], cached["total"]

        rows, total, agg_map = StoreQueries.list_customers(
            db, M, store_id, search=search, sort_by=sort_by, sort_order=sort_order, page=page, limit=limit
        )
        items = []
        for c in rows:
            a = agg_map.get(c.id, {"total_bills": 0, "total_amount": 0.0, "pending_bills": 0, "pending_amount": 0.0})
            items.append({
                "id": c.id,
                "store_id": c.store_id,
                "customer_code": c.customer_code,
                "name": c.name,
                "phone": c.phone,
                "email": getattr(c, "email", None),
                "address": c.address,
                "gst_number": getattr(c, "gst_number", None),
                "is_active": c.is_active,
                "created_at": c.created_at.isoformat() if c.created_at else None,
                "total_bills": a["total_bills"],
                "total_amount": a["total_amount"],
                "pending_bills": a["pending_bills"],
                "pending_bill_amount": a["pending_amount"],
                "balance": a["pending_amount"],
            })
        redis_client.set_json(cache_key, {"items": items, "total": total}, expire=60)
        return items, total

    @staticmethod
    def create_customer(db: Session, M: StoreModelsBundle, store: Store, data: StoreCustomerCreate) -> Dict[str, Any]:
        code = StoreModuleService.generate_next_id(db, M, store.id, "debit_customer")
        cust_kwargs = {
            "store_id": store.id,
            "user_id": store.user_id,
            "customer_code": code,
            "name": data.name.strip(),
            "phone": (data.phone or "").strip(),
            "address": data.address.strip() if data.address else None,
            "is_active": True,
        }
        if hasattr(M.Customer, "email"):
            cust_kwargs["email"] = data.email.strip() if data.email else None
        if hasattr(M.Customer, "gst_number"):
            cust_kwargs["gst_number"] = data.gst_number.strip() if data.gst_number else None
        cust = M.Customer(**cust_kwargs)
        db.add(cust)
        db.commit()
        db.refresh(cust)
        StoreModuleService._invalidate_store_cache(M.store_key, store.id)
        return StoreModuleService.get_customer_detail(db, M, store.id, cust.id)

    @staticmethod
    def get_customer_detail(db: Session, M: StoreModelsBundle, store_id: int, customer_id: int) -> Dict[str, Any]:
        cust = StoreQueries.get_customer_by_id(db, M, store_id, customer_id)
        if not cust:
            raise HTTPException(status_code=status.HTTP_404_NOT_FOUND, detail="Customer not found.")
        bills = StoreQueries.get_customer_bills(db, M, store_id, customer_id, unpaid_only=False)
        pending_amt = round(sum(max(0.0, float(b.grand_total) - float(b.paid_amount or 0.0)) for b in bills if b.payment_status == "unpaid"), 2)
        pending_cnt = sum(1 for b in bills if b.payment_status == "unpaid")
        return {
            "customer": {
                "id": cust.id,
                "store_id": cust.store_id,
                "customer_code": cust.customer_code,
                "name": cust.name,
                "phone": cust.phone,
                "email": getattr(cust, "email", None),
                "address": cust.address,
                "gst_number": getattr(cust, "gst_number", None),
                "is_active": cust.is_active,
                "pending_bill_amount": pending_amt,
                "pending_bills": pending_cnt,
                "total_bills": len(bills),
            },
            "id": cust.id,
            "customer_code": cust.customer_code,
            "name": cust.name,
            "phone": cust.phone,
            "address": cust.address,
            "pending_bill_amount": pending_amt,
            "bills": [
                {
                    "id": b.id,
                    "invoice_code": b.invoice_code,
                    "grand_total": b.grand_total,
                    "paid_amount": b.paid_amount,
                    "payment_status": b.payment_status,
                    "payment_method": b.payment_method,
                    "created_at": b.created_at.isoformat() if b.created_at else None,
                }
                for b in bills
            ],
        }

    @staticmethod
    def update_customer(db: Session, M: StoreModelsBundle, store_id: int, customer_id: int, data: StoreCustomerUpdate) -> Dict[str, Any]:
        cust = StoreQueries.get_customer_by_id(db, M, store_id, customer_id)
        if not cust:
            raise HTTPException(status_code=status.HTTP_404_NOT_FOUND, detail="Customer not found.")
        for field in ("name", "phone", "email", "address", "gst_number", "is_active"):
            val = getattr(data, field, None)
            if val is not None and hasattr(cust, field):
                setattr(cust, field, val.strip() if isinstance(val, str) else val)
        db.commit()
        StoreModuleService._invalidate_store_cache(M.store_key, store_id)
        return StoreModuleService.get_customer_detail(db, M, store_id, customer_id)

    @staticmethod
    def delete_customer(db: Session, M: StoreModelsBundle, store_id: int, customer_id: int) -> Dict[str, Any]:
        cust = StoreQueries.get_customer_by_id(db, M, store_id, customer_id)
        if not cust:
            raise HTTPException(status_code=status.HTTP_404_NOT_FOUND, detail="Customer not found.")
        cust.is_deleted = True
        cust.is_active = False
        db.commit()
        StoreModuleService._invalidate_store_cache(M.store_key, store_id)
        return {"success": True, "message": "Customer deleted successfully."}

    @staticmethod
    def record_customer_payment(db: Session, M: StoreModelsBundle, store_id: int, customer_id: int, payload: StoreCustomerPaymentPayload) -> Dict[str, Any]:
        cust = StoreQueries.get_customer_by_id(db, M, store_id, customer_id)
        if not cust:
            raise HTTPException(status_code=status.HTTP_404_NOT_FOUND, detail="Customer not found.")
        unpaid_bills = StoreQueries.get_customer_bills(db, M, store_id, customer_id, unpaid_only=True)
        rem = float(payload.amount)
        settled = 0
        now = utc_now()
        for b in unpaid_bills:
            if rem <= 0:
                break
            due = max(0.0, float(b.grand_total) - float(b.paid_amount or 0.0))
            if due <= 0:
                b.payment_status = "paid"
                continue
            pay_here = min(rem, due)
            b.paid_amount = round(float(b.paid_amount or 0.0) + pay_here, 2)
            rem = round(rem - pay_here, 2)
            if b.paid_amount >= float(b.grand_total) - 0.01:
                b.payment_status = "paid"
                b.paid_at = now
                settled += 1
        db.commit()
        StoreModuleService._invalidate_store_cache(M.store_key, store_id)
        return {"success": True, "bills_settled": settled, "remaining_unallocated": rem}

    @staticmethod
    def generate_customer_statement_pdf(db: Session, M: StoreModelsBundle, store_id: int, customer_id: int) -> bytes:
        detail = StoreModuleService.get_customer_detail(db, M, store_id, customer_id)
        cust = detail["customer"]
        return generate_khata_statement_pdf(
            {
                "name": cust["name"],
                "phone": cust["phone"],
                "customer_name": cust["name"],
                "customer_phone": cust["phone"],
                "customer_code": cust["customer_code"],
                "pending_amount": cust["pending_bill_amount"],
            },
            detail["bills"],
        )

    # ------------------------------------------------------------------
    # SUPPLIERS & PURCHASE ORDERS
    # ------------------------------------------------------------------
    @staticmethod
    def list_suppliers(
        db: Session,
        M: StoreModelsBundle,
        store_id: int,
        search: Optional[str] = None,
        sort_by: str = "id",
        sort_order: str = "desc",
        page: int = 1,
        limit: int = 50,
    ) -> Tuple[List[Dict[str, Any]], int]:
        rows, total, agg_map = StoreQueries.list_suppliers(
            db, M, store_id, search=search, sort_by=sort_by, sort_order=sort_order, page=page, limit=limit
        )
        items = []
        for s in rows:
            a = agg_map.get(s.id, {"total_orders": 0, "total_purchase": 0.0, "pending_payment": 0.0})
            items.append({
                "id": s.id,
                "store_id": s.store_id,
                "supplier_code": s.supplier_code,
                "store_name": s.store_name,
                "seller_name": s.seller_name,
                "name": s.seller_name,
                "phone": s.phone,
                "email": s.email,
                "address": s.address,
                "gst_number": s.gst_number,
                "bank_name": s.bank_name,
                "account_holder": s.account_holder,
                "account_number": s.account_number,
                "ifsc": s.ifsc,
                "upi_id": s.upi_id,
                "is_active": s.is_active,
                "total_orders": a["total_orders"],
                "total_purchase": a["total_purchase"],
                "pending_payment": a["pending_payment"],
            })
        return items, total

    @staticmethod
    def create_supplier(db: Session, M: StoreModelsBundle, store: Store, data: StoreSupplierCreate) -> Dict[str, Any]:
        seller = (data.seller_name or data.name or data.store_name or "").strip()
        sname = (data.store_name or data.company_name or seller or "Supplier").strip()
        if not seller:
            raise HTTPException(status_code=status.HTTP_422_UNPROCESSABLE_ENTITY, detail="Seller or store name is required.")
        code = StoreModuleService.generate_next_id(db, M, store.id, "supplier")
        supp = M.Supplier(
            store_id=store.id,
            user_id=store.user_id,
            supplier_code=code,
            store_name=sname,
            seller_name=seller,
            phone=(data.phone or "").strip(),
            email=data.email.strip() if data.email else None,
            address=data.address.strip() if data.address else None,
            gst_number=data.gst_number.strip() if data.gst_number else None,
            bank_name=data.bank_name,
            account_holder=data.account_holder,
            account_number=data.account_number,
            ifsc=data.ifsc,
            upi_id=data.upi_id,
            is_active=True,
        )
        db.add(supp)
        db.commit()
        db.refresh(supp)
        return StoreModuleService.get_supplier_detail(db, M, store.id, supp.id)

    @staticmethod
    def get_supplier_detail(db: Session, M: StoreModelsBundle, store_id: int, supplier_id: int) -> Dict[str, Any]:
        supp = StoreQueries.get_supplier_by_id(db, M, store_id, supplier_id)
        if not supp:
            raise HTTPException(status_code=status.HTTP_404_NOT_FOUND, detail="Supplier not found.")
        orders, _ = StoreQueries.list_purchase_orders(db, M, store_id, supplier_id=supplier_id, page=1, limit=100)
        pending_pay = round(sum(float(o.total_amount or 0.0) for o in orders if o.payment_status == "pending"), 2)
        return {
            "supplier": {
                "id": supp.id,
                "store_id": supp.store_id,
                "supplier_code": supp.supplier_code,
                "store_name": supp.store_name,
                "seller_name": supp.seller_name,
                "phone": supp.phone,
                "email": supp.email,
                "address": supp.address,
                "gst_number": supp.gst_number,
                "bank_name": supp.bank_name,
                "account_holder": supp.account_holder,
                "account_number": supp.account_number,
                "ifsc": supp.ifsc,
                "upi_id": supp.upi_id,
                "pending_payment": pending_pay,
            },
            "id": supp.id,
            "supplier_code": supp.supplier_code,
            "store_name": supp.store_name,
            "seller_name": supp.seller_name,
            "phone": supp.phone,
            "orders": [
                {
                    "id": o.id,
                    "order_code": o.order_code,
                    "product_id": o.product_id,
                    "qty": o.qty,
                    "unit": o.unit,
                    "purchase_price": o.purchase_price,
                    "total_amount": o.total_amount,
                    "status": o.status,
                    "payment_status": o.payment_status,
                    "created_at": o.created_at.isoformat() if o.created_at else None,
                }
                for o in orders
            ],
        }

    @staticmethod
    def update_supplier(db: Session, M: StoreModelsBundle, store_id: int, supplier_id: int, data: StoreSupplierUpdate) -> Dict[str, Any]:
        supp = StoreQueries.get_supplier_by_id(db, M, store_id, supplier_id)
        if not supp:
            raise HTTPException(status_code=status.HTTP_404_NOT_FOUND, detail="Supplier not found.")
        for field in (
            "store_name", "seller_name", "phone", "email", "address", "gst_number",
            "bank_name", "account_holder", "account_number", "ifsc", "upi_id", "is_active"
        ):
            val = getattr(data, field, None)
            if val is not None:
                setattr(supp, field, val.strip() if isinstance(val, str) else val)
        db.commit()
        return StoreModuleService.get_supplier_detail(db, M, store_id, supplier_id)

    @staticmethod
    def delete_supplier(db: Session, M: StoreModelsBundle, store_id: int, supplier_id: int) -> Dict[str, Any]:
        supp = StoreQueries.get_supplier_by_id(db, M, store_id, supplier_id)
        if not supp:
            raise HTTPException(status_code=status.HTTP_404_NOT_FOUND, detail="Supplier not found.")
        supp.is_deleted = True
        supp.is_active = False
        db.commit()
        return {"success": True, "message": "Supplier deleted successfully."}

    @staticmethod
    def generate_supplier_statement_pdf(db: Session, M: StoreModelsBundle, store_id: int, supplier_id: int) -> bytes:
        detail = StoreModuleService.get_supplier_detail(db, M, store_id, supplier_id)
        supp = detail["supplier"]
        rows = [
            f"{o['order_code']} | Qty: {o['qty']} {o['unit']} | Total: Rs.{o['total_amount']:.2f} | {o['status']} ({o['payment_status']})"
            for o in detail["orders"]
        ]
        if not rows:
            rows = ["No purchase orders recorded yet."]
        return _generate_fallback_pdf_statement(
            title=f"Supplier Statement - {supp['store_name']} ({supp['supplier_code']})",
            lines=[
                f"Seller: {supp['seller_name']} | Phone: {supp['phone']}",
                f"Pending Payable: Rs.{supp['pending_payment']:.2f}",
                "-" * 60,
                *rows,
            ],
        )

    @staticmethod
    def place_purchase_order(db: Session, M: StoreModelsBundle, store: Store, data: StorePurchaseOrderCreate) -> Dict[str, Any]:
        supp = StoreQueries.get_supplier_by_id(db, M, store.id, data.supplier_id)
        if not supp:
            raise HTTPException(status_code=status.HTTP_404_NOT_FOUND, detail="Supplier not found.")
        prod = StoreQueries.get_product_by_id(db, M, store.id, data.product_id)
        if not prod:
            raise HTTPException(status_code=status.HTTP_404_NOT_FOUND, detail="Product not found.")

        order_code = StoreModuleService.generate_next_id(db, M, store.id, "order")
        total = round(float(data.qty) * float(data.purchase_price), 2)
        exp_deliv = None
        if data.expected_delivery_date:
            try:
                exp_deliv = datetime.datetime.fromisoformat(data.expected_delivery_date.replace("Z", "+00:00"))
            except Exception:
                pass
        po = M.PurchaseOrder(
            store_id=store.id,
            user_id=store.user_id,
            order_code=order_code,
            order_number=order_code,
            supplier_id=supp.id,
            product_id=prod.id,
            qty=data.qty,
            unit=data.unit,
            purchase_price=data.purchase_price,
            total_amount=total,
            paid_amount=0.0,
            expected_delivery_date=exp_deliv,
            status="placed",
            payment_status="pending",
        )
        db.add(po)
        db.commit()
        db.refresh(po)
        return {
            "id": po.id,
            "order_code": po.order_code,
            "supplier_id": po.supplier_id,
            "product_id": po.product_id,
            "qty": po.qty,
            "unit": po.unit,
            "purchase_price": po.purchase_price,
            "total_amount": po.total_amount,
            "status": po.status,
            "payment_status": po.payment_status,
        }

    @staticmethod
    def receive_purchase_order(db: Session, M: StoreModelsBundle, store: Store, order_id: int, data: StorePurchaseOrderReceive) -> Dict[str, Any]:
        po = StoreQueries.get_purchase_order_by_id(db, M, store.id, order_id)
        if not po:
            raise HTTPException(status_code=status.HTTP_404_NOT_FOUND, detail="Purchase order not found.")
        if po.status == "received":
            raise HTTPException(status_code=status.HTTP_400_BAD_REQUEST, detail="Purchase order already received.")
        prod = StoreQueries.get_product_by_id(db, M, store.id, po.product_id) if po.product_id else None
        if not prod:
            raise HTTPException(status_code=status.HTTP_404_NOT_FOUND, detail="Associated product not found.")

        exp_dt = None
        if prod.expiry_alert_enabled:
            if not data.expiry_date:
                raise HTTPException(
                    status_code=status.HTTP_400_BAD_REQUEST,
                    detail="Expiry date is required because expiry alert is enabled for this product.",
                )
        if data.expiry_date:
            try:
                exp_dt = datetime.datetime.fromisoformat(data.expiry_date.replace("Z", "+00:00"))
            except Exception:
                raise HTTPException(status_code=status.HTTP_422_UNPROCESSABLE_ENTITY, detail="Invalid expiry_date format (expected YYYY-MM-DD).")

        now = utc_now()
        prod.available_stock = round(float(prod.available_stock or 0.0) + float(po.qty), 4)
        prod.updated_at = now
        po.status = "received"
        po.received_at = now
        po.expiry_date = exp_dt

        batch_kwargs = {
            "store_id": store.id,
            "user_id": store.user_id,
            "product_id": prod.id,
            "purchase_order_id": po.id,
            "qty": po.qty,
            "remaining_qty": po.qty,
            "expiry_date": exp_dt,
            "received_at": now,
        }
        if hasattr(M.ProductBatch, "batch_number"):
            batch_kwargs["batch_number"] = data.batch_number
        batch = M.ProductBatch(**batch_kwargs)
        db.add(batch)
        db.commit()
        return {"success": True, "status": po.status, "available_stock": prod.available_stock}

    @staticmethod
    def pay_purchase_order(db: Session, M: StoreModelsBundle, store: Store, order_id: int, data: StorePurchaseOrderPayment) -> Dict[str, Any]:
        po = StoreQueries.get_purchase_order_by_id(db, M, store.id, order_id)
        if not po:
            raise HTTPException(status_code=status.HTTP_404_NOT_FOUND, detail="Purchase order not found.")
        pay_amt = float(data.amount) if data.amount is not None else float(po.total_amount)
        po.paid_amount = round(float(po.paid_amount or 0.0) + pay_amt, 2)
        if po.paid_amount >= float(po.total_amount) - 0.01:
            po.payment_status = "paid"
            po.paid_at = utc_now()
        db.commit()
        return {"success": True, "payment_status": po.payment_status, "paid_amount": po.paid_amount}

    # ------------------------------------------------------------------
    # PRODUCTS
    # ------------------------------------------------------------------
    @staticmethod
    def get_form_config(M: StoreModelsBundle) -> Dict[str, Any]:
        strategy = StoreTypeRegistry.get_strategy(M.store_key)
        cfg = strategy.get_ui_config()
        cfg["gst_rates"] = [{"rate": r} for r in DEFAULT_GST_RATES]
        cfg["units"] = DEFAULT_UNITS
        return cfg

    @staticmethod
    def list_products(
        db: Session,
        M: StoreModelsBundle,
        store_id: int,
        search: Optional[str] = None,
        category: Optional[str] = None,
        low_stock_only: bool = False,
        expiring_only: bool = False,
        in_stock_only: bool = False,
        sort_by: str = "created_at",
        sort_order: str = "desc",
        page: int = 1,
        limit: int = 50,
    ) -> Tuple[List[Dict[str, Any]], int]:
        cache_key = f"v1:{M.store_key}:{store_id}:prod:{search or ''}:{category or ''}:{low_stock_only}:{expiring_only}:{in_stock_only}:{sort_by}:{sort_order}:{page}:{limit}"
        cached = redis_client.get_json(cache_key)
        if cached is not None:
            return cached["items"], cached["total"]

        products, total, supplier_map, expired_pids = StoreQueries.list_products(
            db, M, store_id,
            search=search, category=category, low_stock_only=low_stock_only,
            expiring_only=expiring_only, in_stock_only=in_stock_only,
            sort_by=sort_by, sort_order=sort_order, page=page, limit=limit,
        )
        items = []
        for p in products:
            is_low = bool(p.low_stock_enabled and p.available_stock <= p.low_stock_qty)
            items.append({
                "id": p.id,
                "store_id": p.store_id,
                "product_code": p.product_code,
                "name": p.name,
                "product_name": p.name,
                "category": getattr(p, "category", None),
                "brand": getattr(p, "brand", None),
                "sku": getattr(p, "sku", None),
                "barcode": getattr(p, "barcode", None),
                "supplier_id": p.supplier_id,
                "supplier_name": supplier_map.get(p.supplier_id),
                "purchase_price_with_tax": p.purchase_price_with_tax,
                "purchase_gst_rate": p.purchase_gst_rate,
                "purchase_unit": p.purchase_unit,
                "selling_price_with_tax": p.selling_price_with_tax,
                "selling_unit": p.selling_unit,
                "selling_gst_rate": p.selling_gst_rate,
                "available_stock": p.available_stock,
                "low_stock_enabled": p.low_stock_enabled,
                "low_stock_qty": p.low_stock_qty,
                "expiry_alert_enabled": p.expiry_alert_enabled,
                "attributes": getattr(p, "attributes", None) or {},
                "is_active": p.is_active,
                "is_low_stock": is_low,
                "has_expired_batches": p.id in expired_pids,
            })
        redis_client.set_json(cache_key, {"items": items, "total": total}, expire=60)
        return items, total

    @staticmethod
    def create_product(db: Session, M: StoreModelsBundle, store: Store, data: StoreProductCreate) -> Dict[str, Any]:
        pname = (data.name or data.product_name or "").strip()
        if not pname:
            raise HTTPException(status_code=status.HTTP_422_UNPROCESSABLE_ENTITY, detail="Product name is required.")

        if data.supplier_id is not None:
            supp = StoreQueries.get_supplier_by_id(db, M, store.id, data.supplier_id)
            if not supp:
                raise HTTPException(status_code=status.HTTP_404_NOT_FOUND, detail="Supplier not found in your store.")

        code = StoreModuleService.generate_next_id(db, M, store.id, "product")
        kwargs = {
            "store_id": store.id,
            "user_id": store.user_id,
            "product_code": code,
            "name": pname,
            "product_name": pname,
            "supplier_id": data.supplier_id,
            "purchase_price_with_tax": data.purchase_price_with_tax,
            "purchase_gst_rate": data.purchase_gst_rate,
            "purchase_unit": data.purchase_unit,
            "selling_price_with_tax": data.selling_price_with_tax,
            "selling_unit": data.selling_unit,
            "selling_gst_rate": data.selling_gst_rate,
            "available_stock": data.available_stock,
            "low_stock_enabled": data.low_stock_enabled,
            "low_stock_qty": data.low_stock_qty,
            "expiry_alert_enabled": data.expiry_alert_enabled,
            "is_active": True,
        }
        for opt_col in ("category", "brand", "sku", "barcode", "attributes"):
            if hasattr(M.Product, opt_col):
                kwargs[opt_col] = getattr(data, opt_col, None)

        prod = M.Product(**kwargs)
        db.add(prod)
        db.commit()
        db.refresh(prod)
        StoreModuleService._invalidate_store_cache(M.store_key, store.id)
        return StoreModuleService.get_product_detail(db, M, store.id, prod.id)

    @staticmethod
    def get_product_detail(db: Session, M: StoreModelsBundle, store_id: int, product_id: str) -> Dict[str, Any]:
        p = StoreQueries.get_product_by_id(db, M, store_id, product_id)
        if not p:
            raise HTTPException(status_code=status.HTTP_404_NOT_FOUND, detail="Product not found.")
        supp_name = None
        if p.supplier_id:
            s = StoreQueries.get_supplier_by_id(db, M, store_id, p.supplier_id)
            if s:
                supp_name = f"{s.seller_name} ({s.store_name})" if s.store_name else s.seller_name
        batches = StoreQueries.get_product_batches(db, M, store_id, product_id)
        is_low = bool(p.low_stock_enabled and p.available_stock <= p.low_stock_qty)
        return {
            "id": p.id,
            "store_id": p.store_id,
            "product_code": p.product_code,
            "name": p.name,
            "product_name": p.name,
            "category": getattr(p, "category", None),
            "brand": getattr(p, "brand", None),
            "sku": getattr(p, "sku", None),
            "barcode": getattr(p, "barcode", None),
            "supplier_id": p.supplier_id,
            "supplier_name": supp_name,
            "purchase_price_with_tax": p.purchase_price_with_tax,
            "purchase_gst_rate": p.purchase_gst_rate,
            "purchase_unit": p.purchase_unit,
            "selling_price_with_tax": p.selling_price_with_tax,
            "selling_unit": p.selling_unit,
            "selling_gst_rate": p.selling_gst_rate,
            "available_stock": p.available_stock,
            "low_stock_enabled": p.low_stock_enabled,
            "low_stock_qty": p.low_stock_qty,
            "expiry_alert_enabled": p.expiry_alert_enabled,
            "attributes": getattr(p, "attributes", None) or {},
            "is_active": p.is_active,
            "is_low_stock": is_low,
            "batches": [
                {
                    "id": b.id,
                    "qty": b.qty,
                    "remaining_qty": b.remaining_qty,
                    "expiry_date": str(b.expiry_date)[:10] if b.expiry_date else None,
                    "received_at": b.received_at.isoformat() if b.received_at else None,
                }
                for b in batches
            ],
        }

    @staticmethod
    def update_product(db: Session, M: StoreModelsBundle, store_id: int, product_id: str, data: StoreProductUpdate) -> Dict[str, Any]:
        p = StoreQueries.get_product_by_id(db, M, store_id, product_id)
        if not p:
            raise HTTPException(status_code=status.HTTP_404_NOT_FOUND, detail="Product not found.")
        if data.supplier_id is not None:
            supp = StoreQueries.get_supplier_by_id(db, M, store_id, data.supplier_id)
            if not supp:
                raise HTTPException(status_code=status.HTTP_404_NOT_FOUND, detail="Supplier not found in your store.")

        for field in (
            "name", "category", "brand", "sku", "barcode", "supplier_id",
            "purchase_price_with_tax", "purchase_gst_rate", "purchase_unit",
            "selling_price_with_tax", "selling_unit", "selling_gst_rate",
            "available_stock", "low_stock_enabled", "low_stock_qty",
            "expiry_alert_enabled", "attributes", "is_active",
        ):
            val = getattr(data, field, None)
            if val is not None and hasattr(p, field):
                if field == "name":
                    p.name = val.strip()
                    p.product_name = val.strip()
                else:
                    setattr(p, field, val.strip() if isinstance(val, str) else val)
        p.updated_at = utc_now()
        db.commit()
        StoreModuleService._invalidate_store_cache(M.store_key, store_id)
        return StoreModuleService.get_product_detail(db, M, store_id, product_id)

    @staticmethod
    def adjust_stock(db: Session, M: StoreModelsBundle, store_id: int, product_id: str, change_qty: float) -> Dict[str, Any]:
        p = StoreQueries.get_product_by_id(db, M, store_id, product_id)
        if not p:
            raise HTTPException(status_code=status.HTTP_404_NOT_FOUND, detail="Product not found.")
        new_stock = round(float(p.available_stock or 0.0) + float(change_qty), 4)
        if new_stock < 0:
            raise HTTPException(status_code=status.HTTP_400_BAD_REQUEST, detail="Insufficient stock for adjustment.")
        p.available_stock = new_stock
        p.updated_at = utc_now()
        db.commit()
        StoreModuleService._invalidate_store_cache(M.store_key, store_id)
        return {"success": True, "product_id": p.id, "available_stock": p.available_stock}

    @staticmethod
    def delete_product(db: Session, M: StoreModelsBundle, store_id: int, product_id: str) -> Dict[str, Any]:
        p = StoreQueries.get_product_by_id(db, M, store_id, product_id)
        if not p:
            raise HTTPException(status_code=status.HTTP_404_NOT_FOUND, detail="Product not found.")
        p.is_deleted = True
        p.is_active = False
        db.commit()
        StoreModuleService._invalidate_store_cache(M.store_key, store_id)
        return {"success": True, "message": "Product deleted successfully."}

    # ------------------------------------------------------------------
    # BILLING / POS
    # ------------------------------------------------------------------
    @staticmethod
    def make_bill(db: Session, M: StoreModelsBundle, store: Store, user_id: int, data: StoreMakeBillRequest) -> Dict[str, Any]:
        if not data.items:
            raise HTTPException(status_code=status.HTTP_400_BAD_REQUEST, detail="At least one item is required.")

        if data.idempotency_key:
            existing = StoreQueries.find_bill_by_idempotency(db, M, store.id, data.idempotency_key)
            if existing:
                return StoreModuleService.get_bill_detail(db, M, store.id, existing.id)

        cust_type = data.customer_type.lower().strip()
        customer = None
        if cust_type == "khata":
            if not data.customer_id:
                raise HTTPException(status_code=status.HTTP_400_BAD_REQUEST, detail="Khata customer ID is required.")
            customer = StoreQueries.get_customer_by_id(db, M, store.id, data.customer_id)
            if not customer:
                raise HTTPException(status_code=status.HTTP_404_NOT_FOUND, detail="Khata customer not found.")

        invoice_code = StoreModuleService.generate_next_id(db, M, store.id, "invoice")
        now = utc_now()

        pids = [it.product_id for it in data.items]
        prods = db.query(M.Product).filter(
            M.Product.id.in_(pids),
            M.Product.store_id == store.id,
            M.Product.is_deleted == False,
        ).all()
        prod_map = {p.id: p for p in prods}

        total_subtotal = 0.0
        total_tax = 0.0
        gross_total = 0.0
        bill_items = []

        for item_in in data.items:
            prod = prod_map.get(item_in.product_id)
            legacy_prod = None
            legacy_inv = None

            if not prod and str(item_in.product_id).isdigit():
                from app.stores._legacy.models.product_model import Product as LegacyProduct, ProductInventory
                legacy_prod = db.query(LegacyProduct).filter(
                    LegacyProduct.id == int(item_in.product_id),
                    LegacyProduct.store_id == store.id,
                    LegacyProduct.is_active == True,
                ).first()
                if legacy_prod:
                    legacy_inv = db.query(ProductInventory).filter(
                        ProductInventory.product_id == legacy_prod.id
                    ).first()

            if not prod and not legacy_prod:
                raise HTTPException(
                    status_code=status.HTTP_404_NOT_FOUND,
                    detail=f"Product '{item_in.product_name}' not found in your store.",
                )

            if prod:
                if float(prod.available_stock or 0.0) < float(item_in.qty):
                    raise HTTPException(
                        status_code=status.HTTP_400_BAD_REQUEST,
                        detail=f"Insufficient stock for '{prod.name}'. Available: {prod.available_stock}, Requested: {item_in.qty}.",
                    )
                prod.available_stock = round(float(prod.available_stock) - float(item_in.qty), 4)
                prod.updated_at = now
                rem_deduct = float(item_in.qty)
                for b in StoreQueries.get_product_batches(db, M, store.id, prod.id, active_only=True):
                    if rem_deduct <= 0:
                        break
                    take = min(float(b.remaining_qty), rem_deduct)
                    b.remaining_qty = round(float(b.remaining_qty) - take, 4)
                    rem_deduct -= take
            elif legacy_inv is not None:
                curr_qty = float(legacy_inv.current_stock or 0.0)
                if curr_qty < float(item_in.qty):
                    raise HTTPException(
                        status_code=status.HTTP_400_BAD_REQUEST,
                        detail=f"Insufficient stock for '{legacy_prod.product_name}'. Available: {curr_qty}, Requested: {item_in.qty}.",
                    )
                legacy_inv.current_stock = round(curr_qty - float(item_in.qty), 4)

            base_unit, line_tax, line_tot = compute_gst_breakdown(
                item_in.price_with_tax, item_in.gst_rate, item_in.qty
            )
            line_sub = round(line_tot - line_tax, 2)
            total_subtotal += line_sub
            total_tax += line_tax
            gross_total += line_tot

            bill_items.append(
                M.BillItem(
                    store_id=store.id,
                    product_id=prod.id if prod else None,
                    product_name=item_in.product_name,
                    price_with_tax=item_in.price_with_tax,
                    base_price=base_unit,
                    gst_rate=item_in.gst_rate,
                    tax_amount=line_tax,
                    unit=item_in.unit,
                    qty=item_in.qty,
                    line_total=line_tot,
                    created_at=now,
                )
            )

        discount = min(float(data.discount_amount or 0.0), gross_total)
        grand_total = round(max(0.0, gross_total - discount), 2)
        if cust_type == "walk_in":
            paid_amt = grand_total
            pay_status = "paid"
            paid_at = now
        else:
            paid_amt = round(min(float(data.paid_amount or 0.0), grand_total), 2)
            pay_status = "paid" if paid_amt >= grand_total - 0.01 else "unpaid"
            paid_at = now if pay_status == "paid" else None

        resolved_tpl = (data.template_id or "").strip()
        if not resolved_tpl:
            try:
                pref = db.query(StoreInvoicePreference).filter(StoreInvoicePreference.store_id == store.id).first()
                resolved_tpl = pref.template_id if pref and pref.template_id else "modern_orange"
            except Exception:
                resolved_tpl = "modern_orange"
        bill = M.Bill(
            store_id=store.id,
            user_id=user_id,
            invoice_code=invoice_code,
            customer_type=cust_type,
            customer_id=customer.id if customer else None,
            walk_in_name=data.walk_in_name or ("Walk-in Customer" if cust_type == "walk_in" else None),
            walk_in_phone=data.walk_in_phone,
            walk_in_address=data.walk_in_address,
            subtotal=round(total_subtotal, 2),
            total_tax=round(total_tax, 2),
            discount_amount=round(discount, 2),
            grand_total=grand_total,
            paid_amount=paid_amt,
            payment_method=data.payment_method,
            idempotency_key=data.idempotency_key,
            payment_status=pay_status,
            paid_at=paid_at,
            template_id=resolved_tpl,
            created_by=user_id,
            created_at=now,
        )
        db.add(bill)
        db.flush()

        for bi in bill_items:
            bi.bill_id = bill.id
            db.add(bi)

        db.commit()
        StoreModuleService._invalidate_store_cache(M.store_key, store.id)
        return StoreModuleService.get_bill_detail(db, M, store.id, bill.id)

    @staticmethod
    def _serialize_bill(b, cust, items: List[Any]) -> Dict[str, Any]:
        return {
            "id": b.id,
            "store_id": b.store_id,
            "invoice_code": b.invoice_code,
            "invoice_number": b.invoice_code,
            "customer_type": b.customer_type,
            "customer_id": b.customer_id,
            "customer_name": cust.name if cust else (b.walk_in_name or "Walk-in Customer"),
            "customer_phone": cust.phone if cust else b.walk_in_phone,
            "customer_address": cust.address if cust else b.walk_in_address,
            "subtotal": b.subtotal,
            "total_tax": b.total_tax,
            "discount_amount": b.discount_amount,
            "grand_total": b.grand_total,
            "total_amount": b.grand_total,
            "paid_amount": b.paid_amount,
            "payment_method": b.payment_method,
            "payment_status": b.payment_status,
            "template_id": b.template_id,
            "created_at": b.created_at.isoformat() if b.created_at else None,
            "items": [
                {
                    "id": it.id,
                    "product_id": it.product_id,
                    "product_name": it.product_name,
                    "price_with_tax": it.price_with_tax,
                    "base_price": it.base_price,
                    "gst_rate": it.gst_rate,
                    "tax_amount": it.tax_amount,
                    "unit": it.unit,
                    "qty": it.qty,
                    "line_total": it.line_total,
                }
                for it in items
            ],
        }

    @staticmethod
    def list_bills(
        db: Session,
        M: StoreModelsBundle,
        store_id: int,
        customer_id: Optional[int] = None,
        customer_type: Optional[str] = None,
        payment_status: Optional[str] = None,
        search: Optional[str] = None,
        sort_order: str = "desc",
        page: int = 1,
        limit: int = 50,
    ) -> Tuple[List[Dict[str, Any]], int]:
        cache_key = f"v1:{M.store_key}:{store_id}:bills:{customer_id or ''}:{customer_type or ''}:{payment_status or ''}:{search or ''}:{sort_order}:{page}:{limit}"
        cached = redis_client.get_json(cache_key)
        if cached is not None:
            return cached["items"], cached["total"]

        bills, total, cust_map, items_map = StoreQueries.list_bills(
            db, M, store_id,
            customer_id=customer_id, customer_type=customer_type,
            payment_status=payment_status, search=search,
            sort_order=sort_order, page=page, limit=limit,
        )
        items = [
            StoreModuleService._serialize_bill(b, cust_map.get(b.customer_id), items_map.get(b.id, []))
            for b in bills
        ]
        redis_client.set_json(cache_key, {"items": items, "total": total}, expire=60)
        return items, total

    @staticmethod
    def get_bill_detail(db: Session, M: StoreModelsBundle, store_id: int, bill_id: int) -> Dict[str, Any]:
        b = StoreQueries.get_bill_by_id(db, M, store_id, bill_id)
        if not b:
            raise HTTPException(status_code=status.HTTP_404_NOT_FOUND, detail="Bill not found.")
        cust = StoreQueries.get_customer_by_id(db, M, store_id, b.customer_id) if b.customer_id else None
        items = StoreQueries.get_bill_items(db, M, store_id, b.id)
        detail = StoreModuleService._serialize_bill(b, cust, items)

        paid_v = float(detail.get("paid_amount") or 0.0)
        tot_v = float(detail.get("grand_total") or 0.0)
        due_v = round(max(0.0, tot_v - paid_v), 2)
        detail["tax_amount"] = detail.get("total_tax", 0.0)
        detail["due_amount"] = due_v
        detail["remaining_amount"] = due_v
        detail["balance_amount"] = due_v

        store = db.query(Store).filter(Store.id == store_id).first()
        if store:
            detail["store_name"] = (store.name or "").strip() or "Tulsi Mart"
            try:
                owner = store.owner_details
            except Exception:
                owner = None
            try:
                biz = store.business_details
            except Exception:
                biz = None
            try:
                addrs = store.addresses or []
            except Exception:
                addrs = []
            try:
                bank = store.bank_details
            except Exception:
                bank = None
            addr_obj = addrs[0] if addrs else None
            built_addr = ", ".join(
                p for p in [
                    addr_obj.address_line1 if addr_obj else "",
                    addr_obj.landmark if addr_obj else "",
                    addr_obj.city if addr_obj else "",
                    addr_obj.state if addr_obj else "",
                    addr_obj.postal_code if addr_obj else "",
                ] if p and str(p).strip()
            )
            detail["store_address"] = (getattr(store, "address", None) or built_addr or "")
            detail["owner_name"] = (owner.owner_name or "") if owner else ""
            detail["owner_phone"] = (owner.contact_phone or "") if owner else ""
            detail["store_phone"] = (
                getattr(store, "phone", None)
                or (biz.business_phone if biz else None)
                or detail["owner_phone"]
                or ""
            )
            detail["store_email"] = (
                (biz.business_email if biz else None)
                or (owner.contact_email if owner else None)
                or ""
            )
            detail["store_gst"] = getattr(store, "gst_number", None) or (biz.gstin if biz else "") or ""
            detail["store_pan"] = (biz.pan_number if biz else "") or ""
            detail["bank_details"] = {
                "account_holder_name": (bank.account_holder_name or "") if bank else "",
                "bank_name": (bank.bank_name or "") if bank else "",
                "account_number": (bank.account_number or "") if bank else "",
                "ifsc_code": (bank.ifsc_code or "") if bank else "",
                "branch_name": (bank.branch_name or "") if bank else "",
                "upi_id": (bank.upi_id or "") if bank else "",
            }
        try:
            pref = db.query(StoreInvoicePreference).filter(StoreInvoicePreference.store_id == store_id).first()
        except Exception:
            pref = None
        detail["invoice_preferences"] = {
            "template_id": b.template_id or (pref.template_id if pref else "modern_orange"),
            "accent_color": (getattr(pref, "accent_color", None) if pref else None) or "#F57C00",
            "show_store_address": bool(pref.show_store_address) if pref else True,
            "show_owner_contact": bool(pref.show_owner_contact) if pref else True,
            "show_gst": bool(pref.show_gst) if pref else True,
            "show_bank_details": bool(pref.show_bank_details) if pref else True,
            "show_khata_balance": bool(pref.show_khata_balance) if pref else True,
            "footer_note": (pref.footer_note or "") if pref else "",
        }
        return detail

    @staticmethod
    def generate_bill_pdf(db: Session, M: StoreModelsBundle, store: Store, bill_id: int) -> bytes:
        detail = StoreModuleService.get_bill_detail(db, M, store.id, bill_id)
        prefs = db.query(StoreInvoicePreference).filter(StoreInvoicePreference.store_id == store.id).first()
        detail["store_name"] = store.name or "Tulsi Mart"
        detail["store_address"] = store.address
        detail["store_phone"] = store.phone
        detail["store_gst"] = store.gst_number
        if prefs:
            detail["invoice_preferences"] = {
                "template_id": detail.get("template_id") or prefs.template_id or "modern_orange",
                "accent_color": getattr(prefs, "accent_color", None) or "#F57C00",
                "show_store_address": prefs.show_store_address,
                "show_owner_contact": prefs.show_owner_contact,
                "show_gst": prefs.show_gst,
                "show_bank_details": prefs.show_bank_details,
                "show_khata_balance": prefs.show_khata_balance,
                "footer_note": prefs.footer_note,
            }
        return generate_invoice_pdf(detail)

    @staticmethod
    def delete_bill(db: Session, M: StoreModelsBundle, store_id: int, bill_id: int) -> Dict[str, Any]:
        b = StoreQueries.get_bill_by_id(db, M, store_id, bill_id)
        if not b:
            raise HTTPException(status_code=status.HTTP_404_NOT_FOUND, detail="Bill not found.")
        b.is_deleted = True
        db.commit()
        StoreModuleService._invalidate_store_cache(M.store_key, store_id)
        return {"success": True, "message": "Bill deleted successfully."}

    # ------------------------------------------------------------------
    # SETTINGS
    # ------------------------------------------------------------------
    @staticmethod
    def get_or_create_settings(db: Session, M: StoreModelsBundle, store: Store) -> Dict[str, Any]:
        row = StoreQueries.get_setting(db, M, store.id)
        if not row:
            row = M.Setting(
                store_id=store.id,
                user_id=store.user_id,
                theme="system",
                language="en",
                currency_code=store.currency or "INR",
                currency_symbol=store.currency_symbol or "₹",
                bill_template_id="modern_orange",
                bill_sound_enabled=True,
                bill_sound_id="sound_gpay",
            )
            db.add(row)
            db.commit()
            db.refresh(row)
        return {
            "id": row.id,
            "store_id": row.store_id,
            "theme": row.theme,
            "language": row.language,
            "currency_code": row.currency_code,
            "currency_symbol": row.currency_symbol,
            "bill_template_id": row.bill_template_id,
            "bill_sound_enabled": row.bill_sound_enabled,
            "bill_sound_id": row.bill_sound_id,
            "prefixes": StoreModuleService.get_or_create_prefixes(db, M, store.id),
        }

    @staticmethod
    def update_settings(db: Session, M: StoreModelsBundle, store: Store, data: StoreSettingUpdate) -> Dict[str, Any]:
        StoreModuleService.get_or_create_settings(db, M, store)
        row = StoreQueries.get_setting(db, M, store.id)
        for field in (
            "theme", "language", "currency_code", "currency_symbol",
            "bill_template_id", "bill_sound_enabled", "bill_sound_id",
        ):
            val = getattr(data, field, None)
            if val is not None:
                setattr(row, field, val)
        db.commit()
        return StoreModuleService.get_or_create_settings(db, M, store)

    # ------------------------------------------------------------------
    # REPORTS
    # ------------------------------------------------------------------
    @staticmethod
    def get_sales_report(db: Session, M: StoreModelsBundle, store_id: int, period: str = "daily", days: int = 7) -> Dict[str, Any]:
        now = utc_now()
        since = now - datetime.timedelta(days=days)
        bills = StoreQueries.get_sales_report(db, M, store_id, since)
        buckets: Dict[str, Dict[str, Any]] = {}
        for b in bills:
            dt = b.created_at
            key = dt.strftime("%Y-%m") if period == "monthly" else dt.strftime("%Y-%m-%d")
            bucket = buckets.setdefault(key, {"date": key, "bills_count": 0, "revenue": 0.0, "tax": 0.0})
            bucket["bills_count"] += 1
            bucket["revenue"] = round(bucket["revenue"] + float(b.grand_total or 0.0), 2)
            bucket["tax"] = round(bucket["tax"] + float(b.total_tax or 0.0), 2)

        series = list(buckets.values())
        return {
            "period": period,
            "days": days,
            "total_revenue": round(sum(s["revenue"] for s in series), 2),
            "total_tax": round(sum(s["tax"] for s in series), 2),
            "total_bills": sum(s["bills_count"] for s in series),
            "series": series,
        }

    @staticmethod
    def get_inventory_valuation(db: Session, M: StoreModelsBundle, store_id: int) -> Dict[str, Any]:
        row = StoreQueries.get_inventory_valuation(db, M, store_id)
        total_products = int(row[0] or 0) if row else 0
        total_units = round(float(row[1] or 0.0), 2) if row else 0.0
        cost_val = round(float(row[2] or 0.0), 2) if row else 0.0
        retail_val = round(float(row[3] or 0.0), 2) if row else 0.0
        return {
            "total_products": total_products,
            "total_stock_units": total_units,
            "purchase_valuation": cost_val,
            "selling_valuation": retail_val,
            "potential_profit": round(retail_val - cost_val, 2),
        }
