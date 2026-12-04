"""
Pure SQLAlchemy Query Layer for Store Modules.
All queries strictly filter by `store_id` to enforce tenant isolation.
Uses SQL aggregations (`func.count`, `func.sum`, `case`) to eliminate N+1 queries.
"""
import datetime
from typing import Any, Dict, List, Optional, Tuple
from sqlalchemy import asc, case, desc, func, or_
from sqlalchemy.orm import Session
from .models_factory import StoreModelsBundle


class StoreQueries:
    # ------------------------------------------------------------------
    # PREFIXES & ATOMIC ID COUNTERS
    # ------------------------------------------------------------------
    @staticmethod
    def get_store_prefixes(db: Session, M: StoreModelsBundle, store_id: int) -> Dict[str, str]:
        rows = db.query(M.Prefix).filter(
            M.Prefix.store_id == store_id,
            M.Prefix.is_deleted == False,
        ).all()
        return {r.key.lower().strip(): str(r.prefix_value).strip().upper() for r in rows if r.key and r.prefix_value}

    @staticmethod
    def get_prefix_row(db: Session, M: StoreModelsBundle, store_id: int, key: str):
        return db.query(M.Prefix).filter(
            M.Prefix.store_id == store_id,
            M.Prefix.key == key,
        ).first()

    @staticmethod
    def get_id_counter(db: Session, M: StoreModelsBundle, store_id: int, key: str, for_update: bool = False):
        q = db.query(M.IdCounter).filter(
            M.IdCounter.store_id == store_id,
            M.IdCounter.key == key,
        )
        if for_update:
            q = q.with_for_update()
        return q.first()

    # ------------------------------------------------------------------
    # HOME / DASHBOARD QUERIES
    # ------------------------------------------------------------------
    @staticmethod
    def get_home_metrics(db: Session, M: StoreModelsBundle, store_id: int, now: datetime.datetime) -> Dict[str, Any]:
        today_start = now.replace(hour=0, minute=0, second=0, microsecond=0)
        thirty_days = now + datetime.timedelta(days=30)

        bill_agg = db.query(
            func.count(M.Bill.id),
            func.coalesce(func.sum(M.Bill.grand_total), 0.0),
            func.coalesce(func.sum(case((M.Bill.created_at >= today_start, 1), else_=0)), 0),
            func.coalesce(func.sum(case((M.Bill.created_at >= today_start, M.Bill.grand_total), else_=0.0)), 0.0),
            func.coalesce(
                func.sum(case(((M.Bill.customer_type == "khata") & (M.Bill.payment_status == "unpaid"), 1), else_=0)),
                0,
            ),
            func.coalesce(
                func.sum(case(((M.Bill.customer_type == "khata") & (M.Bill.payment_status == "unpaid"), M.Bill.grand_total - M.Bill.paid_amount), else_=0.0)),
                0.0,
            ),
        ).filter(
            M.Bill.store_id == store_id,
            M.Bill.is_deleted == False,
        ).first()

        # Combine 4 scalar count/sum subqueries into 1 single DB roundtrip
        sub_cust = db.query(func.count(M.Customer.id)).filter(
            M.Customer.store_id == store_id,
            M.Customer.is_deleted == False,
        ).scalar_subquery()
        sub_supp = db.query(func.count(M.Supplier.id)).filter(
            M.Supplier.store_id == store_id,
            M.Supplier.is_deleted == False,
        ).scalar_subquery()
        sub_prod = db.query(func.count(M.Product.id)).filter(
            M.Product.store_id == store_id,
            M.Product.is_deleted == False,
        ).scalar_subquery()
        sub_exp = db.query(func.coalesce(func.sum(M.Expense.amount), 0.0)).filter(
            M.Expense.store_id == store_id,
            M.Expense.is_deleted == False,
        ).scalar_subquery()
        counts_row = db.query(sub_cust, sub_supp, sub_prod, sub_exp).first()
        total_customers = (counts_row[0] or 0) if counts_row else 0
        total_suppliers = (counts_row[1] or 0) if counts_row else 0
        total_products = (counts_row[2] or 0) if counts_row else 0
        total_expenses = float(counts_row[3] or 0.0) if counts_row else 0.0

        low_stock_rows = db.query(M.Product).filter(
            M.Product.store_id == store_id,
            M.Product.low_stock_enabled == True,
            M.Product.available_stock <= M.Product.low_stock_qty,
            M.Product.is_deleted == False,
        ).limit(20).all()

        expiring_rows = db.query(M.ProductBatch, M.Product.name).join(
            M.Product, M.ProductBatch.product_id == M.Product.id
        ).filter(
            M.ProductBatch.store_id == store_id,
            M.ProductBatch.expiry_date != None,
            M.ProductBatch.expiry_date <= thirty_days,
            M.ProductBatch.remaining_qty > 0,
            M.ProductBatch.is_deleted == False,
        ).order_by(M.ProductBatch.expiry_date.asc()).limit(20).all()

        return {
            "total_bills_count": int(bill_agg[0] or 0) if bill_agg else 0,
            "total_revenue": round(float(bill_agg[1] or 0.0), 2) if bill_agg else 0.0,
            "today_bills_count": int(bill_agg[2] or 0) if bill_agg else 0,
            "today_sales": round(float(bill_agg[3] or 0.0), 2) if bill_agg else 0.0,
            "pending_khata_bills": int(bill_agg[4] or 0) if bill_agg else 0,
            "pending_khata_amount": round(max(0.0, float(bill_agg[5] or 0.0)), 2) if bill_agg else 0.0,
            "total_customers": int(total_customers),
            "total_suppliers": int(total_suppliers),
            "total_products": int(total_products),
            "total_expenses": round(float(total_expenses), 2),
            "low_stock_rows": low_stock_rows,
            "expiring_rows": expiring_rows,
        }

    # ------------------------------------------------------------------
    # CUSTOMER QUERIES
    # ------------------------------------------------------------------
    @staticmethod
    def get_customer_dashboard(db: Session, M: StoreModelsBundle, store_id: int) -> Dict[str, Any]:
        total_cust = db.query(func.count(M.Customer.id)).filter(
            M.Customer.store_id == store_id,
            M.Customer.is_deleted == False,
        ).scalar() or 0

        pending = db.query(
            func.count(M.Bill.id),
            func.coalesce(func.sum(M.Bill.grand_total - M.Bill.paid_amount), 0.0),
        ).filter(
            M.Bill.store_id == store_id,
            M.Bill.customer_type == "khata",
            M.Bill.payment_status == "unpaid",
            M.Bill.is_deleted == False,
        ).first()

        return {
            "total_customers": int(total_cust),
            "total_pending_bills": int(pending[0] or 0) if pending else 0,
            "total_pending_amount": round(max(0.0, float(pending[1] or 0.0)), 2) if pending else 0.0,
        }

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
    ) -> Tuple[List[Any], int, Dict[int, Dict[str, Any]]]:
        query = db.query(M.Customer).filter(
            M.Customer.store_id == store_id,
            M.Customer.is_deleted == False,
        )
        if search and search.strip():
            term = f"%{search.strip()}%"
            query = query.filter(
                or_(
                    M.Customer.name.ilike(term),
                    M.Customer.phone.ilike(term),
                    M.Customer.customer_code.ilike(term),
                )
            )

        sort_col = getattr(M.Customer, sort_by, M.Customer.id)
        order_fn = asc if str(sort_order).lower() == "asc" else desc
        offset = (max(page, 1) - 1) * limit
        rows = query.order_by(order_fn(sort_col)).offset(offset).limit(limit).all()
        total = len(rows) if (page == 1 and len(rows) < limit) else query.count()

        agg_map: Dict[int, Dict[str, Any]] = {}
        cids = [c.id for c in rows]
        if cids:
            agg_rows = db.query(
                M.Bill.customer_id,
                func.count(M.Bill.id),
                func.coalesce(func.sum(M.Bill.grand_total), 0.0),
                func.coalesce(func.sum(case((M.Bill.payment_status == "unpaid", 1), else_=0)), 0),
                func.coalesce(
                    func.sum(case((M.Bill.payment_status == "unpaid", M.Bill.grand_total - M.Bill.paid_amount), else_=0.0)),
                    0.0,
                ),
            ).filter(
                M.Bill.store_id == store_id,
                M.Bill.customer_id.in_(cids),
                M.Bill.is_deleted == False,
            ).group_by(M.Bill.customer_id).all()
            for cid, tb, ta, pb, pa in agg_rows:
                agg_map[cid] = {
                    "total_bills": int(tb or 0),
                    "total_amount": round(float(ta or 0.0), 2),
                    "pending_bills": int(pb or 0),
                    "pending_amount": round(max(0.0, float(pa or 0.0)), 2),
                }
        return rows, total, agg_map

    @staticmethod
    def get_customer_by_id(db: Session, M: StoreModelsBundle, store_id: int, customer_id: int):
        return db.query(M.Customer).filter(
            M.Customer.id == customer_id,
            M.Customer.store_id == store_id,
            M.Customer.is_deleted == False,
        ).first()

    @staticmethod
    def get_customer_bills(db: Session, M: StoreModelsBundle, store_id: int, customer_id: int, unpaid_only: bool = False):
        q = db.query(M.Bill).filter(
            M.Bill.store_id == store_id,
            M.Bill.customer_id == customer_id,
            M.Bill.is_deleted == False,
        )
        if unpaid_only:
            q = q.filter(M.Bill.payment_status == "unpaid").order_by(M.Bill.created_at.asc())
        else:
            q = q.order_by(M.Bill.created_at.desc())
        return q.all()

    # ------------------------------------------------------------------
    # SUPPLIER & PURCHASE ORDER QUERIES
    # ------------------------------------------------------------------
    @staticmethod
    def get_supplier_dashboard(db: Session, M: StoreModelsBundle, store_id: int) -> Dict[str, Any]:
        total_supps = db.query(func.count(M.Supplier.id)).filter(
            M.Supplier.store_id == store_id,
            M.Supplier.is_deleted == False,
        ).scalar() or 0

        agg = db.query(
            func.coalesce(func.sum(case((M.PurchaseOrder.status == "placed", 1), else_=0)), 0),
            func.coalesce(
                func.sum(case((M.PurchaseOrder.payment_status == "pending", M.PurchaseOrder.total_amount), else_=0.0)),
                0.0,
            ),
            func.coalesce(func.sum(M.PurchaseOrder.total_amount), 0.0),
        ).filter(
            M.PurchaseOrder.store_id == store_id,
            M.PurchaseOrder.is_deleted == False,
        ).first()

        p_orders = int(agg[0] or 0) if agg else 0
        p_pay = round(float(agg[1] or 0.0), 2) if agg else 0.0
        t_purch = round(float(agg[2] or 0.0), 2) if agg else 0.0
        return {
            "total_suppliers": int(total_supps),
            "total_pending_orders": p_orders,
            "pending_orders": p_orders,
            "total_pending_payments": p_pay,
            "pending_payments": p_pay,
            "total_purchase_amount": t_purch,
            "total_purchases": t_purch,
        }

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
    ) -> Tuple[List[Any], int, Dict[int, Dict[str, Any]]]:
        query = db.query(M.Supplier).filter(
            M.Supplier.store_id == store_id,
            M.Supplier.is_deleted == False,
        )
        if search and search.strip():
            term = f"%{search.strip()}%"
            query = query.filter(
                or_(
                    M.Supplier.store_name.ilike(term),
                    M.Supplier.seller_name.ilike(term),
                    M.Supplier.phone.ilike(term),
                    M.Supplier.supplier_code.ilike(term),
                )
            )
        total = query.count()
        sort_col = getattr(M.Supplier, sort_by, M.Supplier.id)
        order_fn = asc if str(sort_order).lower() == "asc" else desc
        offset = (max(page, 1) - 1) * limit
        rows = query.order_by(order_fn(sort_col)).offset(offset).limit(limit).all()

        agg_map: Dict[int, Dict[str, Any]] = {}
        sids = [s.id for s in rows]
        if sids:
            agg_rows = db.query(
                M.PurchaseOrder.supplier_id,
                func.count(M.PurchaseOrder.id),
                func.coalesce(func.sum(M.PurchaseOrder.total_amount), 0.0),
                func.coalesce(
                    func.sum(case((M.PurchaseOrder.payment_status == "pending", M.PurchaseOrder.total_amount), else_=0.0)),
                    0.0,
                ),
            ).filter(
                M.PurchaseOrder.store_id == store_id,
                M.PurchaseOrder.supplier_id.in_(sids),
                M.PurchaseOrder.is_deleted == False,
            ).group_by(M.PurchaseOrder.supplier_id).all()
            for sid, to, ta, pa in agg_rows:
                agg_map[sid] = {
                    "total_orders": int(to or 0),
                    "total_purchase": round(float(ta or 0.0), 2),
                    "pending_payment": round(float(pa or 0.0), 2),
                }
        return rows, total, agg_map

    @staticmethod
    def get_supplier_by_id(db: Session, M: StoreModelsBundle, store_id: int, supplier_id: int):
        return db.query(M.Supplier).filter(
            M.Supplier.id == supplier_id,
            M.Supplier.store_id == store_id,
            M.Supplier.is_deleted == False,
        ).first()

    @staticmethod
    def list_purchase_orders(
        db: Session,
        M: StoreModelsBundle,
        store_id: int,
        supplier_id: Optional[int] = None,
        status_filter: Optional[str] = None,
        page: int = 1,
        limit: int = 50,
    ) -> Tuple[List[Any], int]:
        query = db.query(M.PurchaseOrder).filter(
            M.PurchaseOrder.store_id == store_id,
            M.PurchaseOrder.is_deleted == False,
        )
        if supplier_id:
            query = query.filter(M.PurchaseOrder.supplier_id == supplier_id)
        if status_filter:
            query = query.filter(M.PurchaseOrder.status == status_filter.lower())
        total = query.count()
        offset = (max(page, 1) - 1) * limit
        rows = query.order_by(M.PurchaseOrder.id.desc()).offset(offset).limit(limit).all()
        return rows, total

    @staticmethod
    def get_purchase_order_by_id(db: Session, M: StoreModelsBundle, store_id: int, order_id: int):
        return db.query(M.PurchaseOrder).filter(
            M.PurchaseOrder.id == order_id,
            M.PurchaseOrder.store_id == store_id,
            M.PurchaseOrder.is_deleted == False,
        ).first()

    # ------------------------------------------------------------------
    # PRODUCT QUERIES
    # ------------------------------------------------------------------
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
    ) -> Tuple[List[Any], int, Dict[int, str], set]:
        query = db.query(M.Product).filter(
            M.Product.store_id == store_id,
            M.Product.is_deleted == False,
        )
        if search and search.strip():
            term = f"%{search.strip()}%"
            conds = [M.Product.name.ilike(term), M.Product.product_code.ilike(term)]
            if hasattr(M.Product, "sku"):
                conds.append(M.Product.sku.ilike(term))
            if hasattr(M.Product, "barcode"):
                conds.append(M.Product.barcode.ilike(term))
            query = query.filter(or_(*conds))
        if category and category.strip() and hasattr(M.Product, "category"):
            query = query.filter(M.Product.category.ilike(f"%{category.strip()}%"))
        if low_stock_only:
            query = query.filter(
                M.Product.low_stock_enabled == True,
                M.Product.available_stock <= M.Product.low_stock_qty,
            )
        if in_stock_only:
            query = query.filter(M.Product.available_stock > 0)

        now = datetime.datetime.now(datetime.timezone.utc)
        if expiring_only:
            thirty_days = now + datetime.timedelta(days=30)
            exp_subq = db.query(M.ProductBatch.product_id).filter(
                M.ProductBatch.store_id == store_id,
                M.ProductBatch.is_deleted == False,
                M.ProductBatch.remaining_qty > 0,
                M.ProductBatch.expiry_date != None,
                M.ProductBatch.expiry_date <= thirty_days,
            ).distinct().subquery()
            query = query.filter(M.Product.id.in_(exp_subq))

        sort_col = getattr(M.Product, sort_by, M.Product.created_at)
        order_fn = asc if str(sort_order).lower() == "asc" else desc
        offset = (max(page, 1) - 1) * limit
        products = query.order_by(order_fn(sort_col)).offset(offset).limit(limit).all()
        total = len(products) if (page == 1 and len(products) < limit) else query.count()

        supplier_map: Dict[int, str] = {}
        sids = [p.supplier_id for p in products if p.supplier_id]
        if sids:
            supps = db.query(M.Supplier.id, M.Supplier.seller_name, M.Supplier.store_name).filter(
                M.Supplier.id.in_(sids),
                M.Supplier.store_id == store_id,
            ).all()
            for sid, sname, stname in supps:
                supplier_map[sid] = f"{sname} ({stname})" if stname else sname

        expired_pids = set()
        pids = [p.id for p in products]
        if pids:
            exp_rows = db.query(M.ProductBatch.product_id).filter(
                M.ProductBatch.store_id == store_id,
                M.ProductBatch.product_id.in_(pids),
                M.ProductBatch.is_deleted == False,
                M.ProductBatch.remaining_qty > 0,
                M.ProductBatch.expiry_date != None,
                M.ProductBatch.expiry_date <= now,
            ).distinct().all()
            expired_pids = {r[0] for r in exp_rows}

        return products, total, supplier_map, expired_pids

    @staticmethod
    def get_product_by_id(db: Session, M: StoreModelsBundle, store_id: int, product_id: str):
        return db.query(M.Product).filter(
            M.Product.id == product_id,
            M.Product.store_id == store_id,
            M.Product.is_deleted == False,
        ).first()

    @staticmethod
    def get_product_batches(db: Session, M: StoreModelsBundle, store_id: int, product_id: str, active_only: bool = False):
        q = db.query(M.ProductBatch).filter(
            M.ProductBatch.store_id == store_id,
            M.ProductBatch.product_id == product_id,
            M.ProductBatch.is_deleted == False,
        )
        if active_only:
            q = q.filter(M.ProductBatch.remaining_qty > 0).order_by(
                M.ProductBatch.expiry_date.asc(), M.ProductBatch.received_at.asc()
            )
        else:
            q = q.order_by(M.ProductBatch.received_at.desc())
        return q.all()

    # ------------------------------------------------------------------
    # BILLING QUERIES
    # ------------------------------------------------------------------
    @staticmethod
    def find_bill_by_idempotency(db: Session, M: StoreModelsBundle, store_id: int, key: str):
        return db.query(M.Bill).filter(
            M.Bill.store_id == store_id,
            M.Bill.idempotency_key == key,
            M.Bill.is_deleted == False,
        ).first()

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
    ) -> Tuple[List[Any], int, Dict[int, Any], Dict[int, List[Any]]]:
        query = db.query(M.Bill).filter(
            M.Bill.store_id == store_id,
            M.Bill.is_deleted == False,
        )
        if customer_id:
            query = query.filter(M.Bill.customer_id == customer_id)
        if customer_type:
            query = query.filter(M.Bill.customer_type == customer_type.lower().strip())
        if payment_status:
            query = query.filter(M.Bill.payment_status == payment_status.lower().strip())
        if search and search.strip():
            term = f"%{search.strip()}%"
            query = query.filter(
                or_(
                    M.Bill.invoice_code.ilike(term),
                    M.Bill.walk_in_name.ilike(term),
                    M.Bill.walk_in_phone.ilike(term),
                )
            )

        order_fn = asc if str(sort_order).lower() == "asc" else desc
        offset = (max(page, 1) - 1) * limit
        bills = query.order_by(order_fn(M.Bill.id)).offset(offset).limit(limit).all()
        total = len(bills) if (page == 1 and len(bills) < limit) else query.count()

        cids = list({b.customer_id for b in bills if b.customer_id})
        cust_map = {}
        if cids:
            for c in db.query(M.Customer).filter(M.Customer.id.in_(cids), M.Customer.store_id == store_id).all():
                cust_map[c.id] = c

        bids = [b.id for b in bills]
        items_map: Dict[int, List[Any]] = {bid: [] for bid in bids}
        if bids:
            for it in db.query(M.BillItem).filter(M.BillItem.bill_id.in_(bids), M.BillItem.store_id == store_id).all():
                items_map.setdefault(it.bill_id, []).append(it)

        return bills, total, cust_map, items_map

    @staticmethod
    def get_bill_by_id(db: Session, M: StoreModelsBundle, store_id: int, bill_id: int):
        return db.query(M.Bill).filter(
            M.Bill.id == bill_id,
            M.Bill.store_id == store_id,
            M.Bill.is_deleted == False,
        ).first()

    @staticmethod
    def get_bill_items(db: Session, M: StoreModelsBundle, store_id: int, bill_id: int):
        return db.query(M.BillItem).filter(
            M.BillItem.bill_id == bill_id,
            M.BillItem.store_id == store_id,
        ).all()

    # ------------------------------------------------------------------
    # SETTINGS & REPORTS QUERIES
    # ------------------------------------------------------------------
    @staticmethod
    def get_setting(db: Session, M: StoreModelsBundle, store_id: int):
        return db.query(M.Setting).filter(M.Setting.store_id == store_id).first()

    @staticmethod
    def get_sales_report(db: Session, M: StoreModelsBundle, store_id: int, since: datetime.datetime):
        return db.query(M.Bill).filter(
            M.Bill.store_id == store_id,
            M.Bill.created_at >= since,
            M.Bill.is_deleted == False,
        ).order_by(M.Bill.created_at.asc()).all()

    @staticmethod
    def get_inventory_valuation(db: Session, M: StoreModelsBundle, store_id: int):
        return db.query(
            func.count(M.Product.id),
            func.coalesce(func.sum(M.Product.available_stock), 0.0),
            func.coalesce(func.sum(M.Product.available_stock * M.Product.purchase_price_with_tax), 0.0),
            func.coalesce(func.sum(M.Product.available_stock * M.Product.selling_price_with_tax), 0.0),
        ).filter(
            M.Product.store_id == store_id,
            M.Product.is_deleted == False,
        ).first()
