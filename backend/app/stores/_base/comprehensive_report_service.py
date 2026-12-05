"""
Unified Comprehensive Sales, Finance, Partner, Employee & Inventory Report Service.
Works across all 8 store types (grocery + 7 bundle stores) using real DB records only.
"""
import datetime
from typing import Any, Dict, List, Optional, Tuple
from fastapi import HTTPException
from sqlalchemy.orm import Session

from app.auth.permissions import resolve_canonical_store_type
from app.stores._platform.store_model import Store
from app.stores.grocery.models.employee_model import Employee, EmployeeSalary


REPORT_SECTIONS = (
    "summary",
    "bills",
    "customers",
    "suppliers",
    "expenses",
    "employees",
    "low_stock",
)


def _resolve_store_models(store: Store):
    raw = (store.store_type or "") if store else "grocery"
    st_key = resolve_canonical_store_type(raw)
    if st_key == "grocery":
        from types import SimpleNamespace
        from app.stores.grocery.models import (
            GroceryBill,
            GroceryBillItem,
            GroceryCustomer,
            GroceryExpense,
            GroceryProduct,
            GroceryPurchaseOrder,
            GrocerySupplier,
        )

        return SimpleNamespace(
            store_key="grocery",
            Customer=GroceryCustomer,
            Supplier=GrocerySupplier,
            Product=GroceryProduct,
            PurchaseOrder=GroceryPurchaseOrder,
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
    if not target:
        raise HTTPException(status_code=400, detail=f"Unsupported store type '{st_key}'.")
    import importlib

    mod_path, attr = target.split(":", 1)
    return getattr(importlib.import_module(mod_path), attr)


def _parse_ymd(val: Optional[str]) -> Optional[datetime.date]:
    if not val or not str(val).strip():
        return None
    s = str(val).strip()[:10]
    try:
        return datetime.date.fromisoformat(s)
    except ValueError:
        raise HTTPException(status_code=400, detail=f"Invalid date '{val}'. Expected YYYY-MM-DD.")


def resolve_report_date_range(
    period: str = "week",
    start_date: Optional[str] = None,
    end_date: Optional[str] = None,
) -> Tuple[str, datetime.date, datetime.date]:
    """Resolve normalized period & inclusive [start_d, end_d] date bounds."""
    today = datetime.datetime.now(datetime.timezone.utc).date()
    p = (period or "week").strip().lower()
    if p in ("daily", "single", "single_day"):
        p = "day"
    elif p in ("weekly",):
        p = "week"
    elif p in ("monthly",):
        p = "month"
    elif p in ("yearly",):
        p = "year"

    s_parsed = _parse_ymd(start_date)
    e_parsed = _parse_ymd(end_date)

    if s_parsed and e_parsed:
        if s_parsed > e_parsed:
            raise HTTPException(status_code=400, detail="start_date cannot be after end_date.")
        return ("custom" if p == "custom" else p), s_parsed, e_parsed

    if s_parsed and not e_parsed:
        return p, s_parsed, s_parsed

    ref_end = e_parsed or today
    if p == "day":
        return "day", ref_end, ref_end
    if p == "week":
        return "week", ref_end - datetime.timedelta(days=6), ref_end
    if p == "month":
        return "month", ref_end.replace(day=1), ref_end
    if p == "year":
        return "year", datetime.date(ref_end.year, 1, 1), ref_end

    # Custom or fallback defaults to 7 days
    return p, ref_end - datetime.timedelta(days=6), ref_end


def _to_naive_dt(val: Any) -> Optional[datetime.datetime]:
    if val is None:
        return None
    if isinstance(val, datetime.datetime):
        return val.replace(tzinfo=None)
    if isinstance(val, datetime.date):
        return datetime.datetime.combine(val, datetime.time.min)
    s = str(val).strip()
    if not s:
        return None
    try:
        return datetime.datetime.fromisoformat(s.replace("Z", "+00:00")).replace(tzinfo=None)
    except ValueError:
        try:
            d = datetime.date.fromisoformat(s[:10])
            return datetime.datetime.combine(d, datetime.time.min)
        except ValueError:
            return None


def _iso_date_str(val: Any) -> str:
    if val is None:
        return ""
    if isinstance(val, datetime.datetime):
        return val.strftime("%Y-%m-%d")
    if isinstance(val, datetime.date):
        return val.isoformat()
    return str(val)[:10]


class ComprehensiveReportService:
    """Computes deduplicated, real-DB metrics & builds structured data for UI + PDF."""

    @staticmethod
    def build_report(
        db: Session,
        store: Store,
        period: str = "week",
        start_date: Optional[str] = None,
        end_date: Optional[str] = None,
    ) -> Dict[str, Any]:
        M = _resolve_store_models(store)
        norm_period, start_d, end_d = resolve_report_date_range(period, start_date, end_date)
        start_dt = datetime.datetime.combine(start_d, datetime.time.min)
        end_dt = datetime.datetime.combine(end_d, datetime.time.max)
        start_ym = start_d.strftime("%Y-%m")
        end_ym = end_d.strftime("%Y-%m")

        # ------------------------------------------------------------------
        # 1. ACTIVE STORE INVENTORY & LOW STOCK
        # ------------------------------------------------------------------
        products_raw = (
            db.query(M.Product)
            .filter(M.Product.store_id == store.id, M.Product.is_deleted == False)
            .all()
        )
        seen_prod_ids = set()
        products_by_id: Dict[str, Any] = {}
        stock_valuation_cost = 0.0
        stock_valuation_retail = 0.0
        total_stock_units = 0.0
        low_stock_products: List[Dict[str, Any]] = []

        for p in products_raw:
            pid = str(p.id)
            if pid in seen_prod_ids:
                continue
            seen_prod_ids.add(pid)
            products_by_id[pid] = p

            if not getattr(p, "is_active", True):
                continue

            qty = max(0.0, float(getattr(p, "available_stock", 0.0) or 0.0))
            cost_rate = float(getattr(p, "purchase_price_with_tax", 0.0) or 0.0)
            sell_rate = float(getattr(p, "selling_price_with_tax", 0.0) or 0.0)
            total_stock_units += qty
            stock_valuation_cost += qty * cost_rate
            stock_valuation_retail += qty * sell_rate

            threshold = float(getattr(p, "low_stock_qty", 0.0) or 0.0)
            low_enabled = bool(getattr(p, "low_stock_enabled", False))
            actual_qty = float(getattr(p, "available_stock", 0.0) or 0.0)
            if (low_enabled and actual_qty <= threshold) or (threshold > 0 and actual_qty < threshold):
                low_stock_products.append(
                    {
                        "id": pid,
                        "product_code": getattr(p, "product_code", "") or pid[:8],
                        "name": getattr(p, "name", "") or getattr(p, "product_name", "") or "Product",
                        "available_stock": round(actual_qty, 2),
                        "low_stock_qty": round(threshold, 2),
                        "unit": getattr(p, "selling_unit", "pcs") or "pcs",
                        "purchase_price": round(cost_rate, 2),
                    }
                )

        low_stock_products.sort(key=lambda r: (r["available_stock"], r["name"]))

        # ------------------------------------------------------------------
        # 2. CUSTOMERS MASTER + PERIOD BILLS & BILL ITEMS (DEDUPLICATED)
        # ------------------------------------------------------------------
        customers_raw = (
            db.query(M.Customer)
            .filter(M.Customer.store_id == store.id, M.Customer.is_deleted == False)
            .all()
        )
        cust_map = {}
        for c in customers_raw:
            if c.id not in cust_map:
                cust_map[c.id] = c
        total_customers = len(cust_map)

        bills_raw = (
            db.query(M.Bill)
            .filter(
                M.Bill.store_id == store.id,
                M.Bill.is_deleted == False,
                M.Bill.created_at >= start_dt,
                M.Bill.created_at <= end_dt,
            )
            .order_by(M.Bill.created_at.desc(), M.Bill.id.desc())
            .all()
        )
        unique_bills = []
        seen_bill_ids = set()
        for b in bills_raw:
            if b.id not in seen_bill_ids:
                seen_bill_ids.add(b.id)
                unique_bills.append(b)

        bill_ids = [b.id for b in unique_bills]
        bill_items_by_bill: Dict[int, List[Any]] = {}
        total_cogs = 0.0

        if bill_ids:
            items_raw = (
                db.query(M.BillItem)
                .filter(M.BillItem.store_id == store.id, M.BillItem.bill_id.in_(bill_ids))
                .all()
            )
            seen_item_ids = set()
            for it in items_raw:
                if it.id in seen_item_ids:
                    continue
                seen_item_ids.add(it.id)
                bill_items_by_bill.setdefault(it.bill_id, []).append(it)
                prod = products_by_id.get(str(it.product_id)) if it.product_id else None
                cost_unit = float(getattr(prod, "purchase_price_with_tax", 0.0) or 0.0) if prod else 0.0
                total_cogs += float(getattr(it, "qty", 0.0) or 0.0) * cost_unit

        bills_total_amount = 0.0
        bills_paid_amount = 0.0
        bills_pending_amount = 0.0
        bills_discount_total = 0.0
        bills_tax_total = 0.0
        bills_list: List[Dict[str, Any]] = []
        daily_trend_map: Dict[str, Dict[str, Any]] = {}
        customer_agg: Dict[int, Dict[str, Any]] = {}

        # Initialize daily buckets when window <= 31 days for smooth charting
        span_days = (end_d - start_d).days + 1
        if 1 <= span_days <= 31:
            for offset in range(span_days):
                d_str = (start_d + datetime.timedelta(days=offset)).isoformat()
                daily_trend_map[d_str] = {"date": d_str, "sales": 0.0, "orders": 0}

        for b in unique_bills:
            grand = float(getattr(b, "grand_total", 0.0) or 0.0)
            p_status = str(getattr(b, "payment_status", "unpaid") or "unpaid").strip().lower()
            raw_paid = float(getattr(b, "paid_amount", 0.0) or 0.0)
            if p_status == "paid" and raw_paid <= 0 and grand > 0:
                effective_paid = grand
            else:
                effective_paid = min(grand, max(0.0, raw_paid))
            pending = max(0.0, round(grand - effective_paid, 2))

            bills_total_amount += grand
            bills_paid_amount += effective_paid
            bills_pending_amount += pending
            bills_discount_total += float(getattr(b, "discount_amount", 0.0) or 0.0)
            bills_tax_total += float(getattr(b, "total_tax", 0.0) or 0.0)

            cust = cust_map.get(b.customer_id) if b.customer_id else None
            cust_name = (
                getattr(cust, "name", None)
                or getattr(b, "walk_in_name", None)
                or "Walk-in Customer"
            )
            created_str = _iso_date_str(b.created_at)

            bills_list.append(
                {
                    "id": b.id,
                    "bill_number": getattr(b, "invoice_code", f"INV-{b.id}"),
                    "date": created_str,
                    "created_at": str(b.created_at),
                    "customer_type": getattr(b, "customer_type", "walk_in"),
                    "customer_name": cust_name,
                    "payment_method": str(getattr(b, "payment_method", "CASH") or "CASH").upper(),
                    "payment_status": "paid" if pending <= 0.009 else ("partial" if effective_paid > 0 else "unpaid"),
                    "total_amount": round(grand, 2),
                    "paid_amount": round(effective_paid, 2),
                    "pending_amount": round(pending, 2),
                    "items_count": len(bill_items_by_bill.get(b.id, [])),
                }
            )

            if created_str:
                bucket = daily_trend_map.setdefault(created_str, {"date": created_str, "sales": 0.0, "orders": 0})
                bucket["sales"] = round(bucket["sales"] + grand, 2)
                bucket["orders"] += 1

            if b.customer_id and cust:
                entry = customer_agg.setdefault(
                    b.customer_id,
                    {
                        "customer_id": cust.id,
                        "customer_code": getattr(cust, "customer_code", "") or f"CUST-{cust.id}",
                        "name": cust.name,
                        "phone": getattr(cust, "phone", "") or "",
                        "bill_count": 0,
                        "total_amount": 0.0,
                        "paid_amount": 0.0,
                        "pending_amount": 0.0,
                    },
                )
                entry["bill_count"] += 1
                entry["total_amount"] += grand
                entry["paid_amount"] += effective_paid
                entry["pending_amount"] += pending

        customer_items = [
            {
                **row,
                "total_amount": round(row["total_amount"], 2),
                "paid_amount": round(row["paid_amount"], 2),
                "pending_amount": round(row["pending_amount"], 2),
            }
            for row in sorted(customer_agg.values(), key=lambda x: x["total_amount"], reverse=True)
        ]

        # ------------------------------------------------------------------
        # 3. SUPPLIERS & PURCHASE ORDERS (PERIOD + LIVE INCOMING STOCK)
        # ------------------------------------------------------------------
        suppliers_raw = (
            db.query(M.Supplier)
            .filter(M.Supplier.store_id == store.id, M.Supplier.is_deleted == False)
            .all()
        )
        supp_map = {}
        for s in suppliers_raw:
            if s.id not in supp_map:
                supp_map[s.id] = s
        total_suppliers = len(supp_map)

        # Period purchase orders (deduplicated)
        po_period_raw = (
            db.query(M.PurchaseOrder)
            .filter(
                M.PurchaseOrder.store_id == store.id,
                M.PurchaseOrder.is_deleted == False,
                M.PurchaseOrder.created_at >= start_dt,
                M.PurchaseOrder.created_at <= end_dt,
            )
            .order_by(M.PurchaseOrder.created_at.desc(), M.PurchaseOrder.id.desc())
            .all()
        )
        seen_po_ids = set()
        supplier_agg: Dict[int, Dict[str, Any]] = {}
        total_purchases = 0.0
        total_supplier_paid = 0.0
        total_supplier_pending = 0.0

        for po in po_period_raw:
            if po.id in seen_po_ids:
                continue
            seen_po_ids.add(po.id)
            tot = float(getattr(po, "total_amount", 0.0) or 0.0)
            p_stat = str(getattr(po, "payment_status", "pending") or "pending").strip().lower()
            raw_p = float(getattr(po, "paid_amount", 0.0) or 0.0)
            paid = tot if (p_stat == "paid" and raw_p <= 0 and tot > 0) else min(tot, max(0.0, raw_p))
            pend = max(0.0, tot - paid)

            total_purchases += tot
            total_supplier_paid += paid
            total_supplier_pending += pend

            sid = po.supplier_id or 0
            supp = supp_map.get(sid)
            s_name = (
                getattr(supp, "store_name", None)
                or getattr(supp, "seller_name", None)
                or "Supplier"
            )
            s_entry = supplier_agg.setdefault(
                sid,
                {
                    "supplier_id": sid,
                    "supplier_code": getattr(supp, "supplier_code", "") if supp else "N/A",
                    "name": s_name,
                    "phone": getattr(supp, "phone", "") if supp else "",
                    "order_count": 0,
                    "purchase_amount": 0.0,
                    "paid_amount": 0.0,
                    "pending_amount": 0.0,
                },
            )
            s_entry["order_count"] += 1
            s_entry["purchase_amount"] += tot
            s_entry["paid_amount"] += paid
            s_entry["pending_amount"] += pend

        supplier_items = [
            {
                **row,
                "purchase_amount": round(row["purchase_amount"], 2),
                "paid_amount": round(row["paid_amount"], 2),
                "pending_amount": round(row["pending_amount"], 2),
            }
            for row in sorted(supplier_agg.values(), key=lambda x: x["purchase_amount"], reverse=True)
        ]

        # Open/Incoming Stock Purchase Orders across live store inventory
        incoming_pos_raw = (
            db.query(M.PurchaseOrder)
            .filter(
                M.PurchaseOrder.store_id == store.id,
                M.PurchaseOrder.is_deleted == False,
            )
            .all()
        )
        seen_inc_ids = set()
        incoming_stock_value = 0.0
        incoming_orders_count = 0
        for po in incoming_pos_raw:
            if po.id in seen_inc_ids:
                continue
            seen_inc_ids.add(po.id)
            st = str(getattr(po, "status", "placed") or "placed").strip().lower()
            if st not in ("received", "cancelled", "completed"):
                incoming_stock_value += float(getattr(po, "total_amount", 0.0) or 0.0)
                incoming_orders_count += 1

        # ------------------------------------------------------------------
        # 4. STORE EXPENSES (DEDUPLICATED)
        # ------------------------------------------------------------------
        expenses_raw = (
            db.query(M.Expense)
            .filter(
                M.Expense.store_id == store.id,
                M.Expense.is_deleted == False,
                M.Expense.expense_date >= start_dt,
                M.Expense.expense_date <= end_dt,
            )
            .order_by(M.Expense.expense_date.desc(), M.Expense.id.desc())
            .all()
        )
        seen_exp_ids = set()
        expenses_total = 0.0
        expense_items: List[Dict[str, Any]] = []
        for ex in expenses_raw:
            if ex.id in seen_exp_ids:
                continue
            seen_exp_ids.add(ex.id)
            amt = float(getattr(ex, "amount", 0.0) or 0.0)
            expenses_total += amt
            expense_items.append(
                {
                    "id": ex.id,
                    "expense_code": getattr(ex, "expense_code", f"EXP-{ex.id}"),
                    "category": getattr(ex, "category", "Other") or "Other",
                    "amount": round(amt, 2),
                    "payment_method": str(getattr(ex, "payment_method", "CASH") or "CASH").upper(),
                    "expense_date": _iso_date_str(getattr(ex, "expense_date", None)),
                    "description": getattr(ex, "description", "") or "",
                }
            )

        # ------------------------------------------------------------------
        # 5. EMPLOYEES & SALARY PAYMENTS (DEDUPLICATED)
        # ------------------------------------------------------------------
        employees_raw = (
            db.query(Employee)
            .filter(
                Employee.store_id == store.id,
                Employee.is_deleted == False,
            )
            .all()
        )
        emp_map = {}
        active_emp_count = 0
        for e in employees_raw:
            if e.id not in emp_map:
                emp_map[e.id] = e
                if e.is_active:
                    active_emp_count += 1

        salaries_raw = (
            db.query(EmployeeSalary)
            .filter(EmployeeSalary.store_id == store.id)
            .order_by(EmployeeSalary.salary_month.desc(), EmployeeSalary.id.desc())
            .all()
        )
        seen_sal_ids = set()
        salaries_paid = 0.0
        salaries_pending = 0.0
        employee_salary_items: List[Dict[str, Any]] = []

        for sal in salaries_raw:
            if sal.id in seen_sal_ids:
                continue
            seen_sal_ids.add(sal.id)
            emp = emp_map.get(sal.employee_id)
            if not emp:
                continue

            st = str(sal.status or "unpaid").strip().lower()
            s_month = str(sal.salary_month or "")
            p_date = sal.payment_date
            include_sal = False

            if st == "paid":
                if p_date is not None:
                    if isinstance(p_date, datetime.datetime):
                        p_date_d = p_date.date()
                    else:
                        p_date_d = p_date
                    include_sal = start_d <= p_date_d <= end_d
                else:
                    upd_dt = _to_naive_dt(sal.updated_at or sal.created_at)
                    include_sal = (
                        (upd_dt is not None and start_dt <= upd_dt <= end_dt)
                        or (start_ym <= s_month <= end_ym)
                    )
            else:
                include_sal = bool(s_month and start_ym <= s_month <= end_ym)

            if not include_sal:
                continue

            net = float(sal.net_salary or 0.0)
            if st == "paid":
                salaries_paid += net
            else:
                salaries_pending += net

            employee_salary_items.append(
                {
                    "id": sal.id,
                    "employee_id": emp.id,
                    "employee_code": emp.employee_code or f"EMP-{emp.id:03d}",
                    "name": emp.name,
                    "role": emp.role or "Staff",
                    "salary_month": s_month,
                    "base_salary": round(float(sal.base_salary or 0.0), 2),
                    "bonus": round(float(sal.bonus or 0.0), 2),
                    "deductions": round(float(sal.deductions or 0.0), 2),
                    "net_salary": round(net, 2),
                    "status": st,
                    "payment_date": _iso_date_str(p_date) if p_date else "",
                    "payment_method": (sal.payment_method or "CASH").upper() if st == "paid" else "",
                }
            )

        # ------------------------------------------------------------------
        # 6. ACCURATE PROFIT RECONCILIATION
        # ------------------------------------------------------------------
        # Sales revenue already includes item discounts/tax. Deduct COGS, period expenses, and paid salaries.
        gross_profit = bills_total_amount - total_cogs
        net_profit = gross_profit - expenses_total - salaries_paid

        return {
            "store": {
                "id": store.id,
                "name": store.name or "Tulsi Mart Store",
                "store_type": M.store_key,
                "currency": store.currency or "INR",
                "currency_symbol": store.currency_symbol or "₹",
            },
            "filters": {
                "period": norm_period,
                "start_date": start_d.isoformat(),
                "end_date": end_d.isoformat(),
                "is_single_day": start_d == end_d,
            },
            "summary_cards": {
                "total_sales_revenue": round(bills_total_amount, 2),
                "total_profit": round(net_profit, 2),
                "gross_profit": round(gross_profit, 2),
                "total_cogs": round(total_cogs, 2),
                "total_bills": len(unique_bills),
                "total_customers": total_customers,
                "total_suppliers": total_suppliers,
                "total_store_expenses": round(expenses_total, 2),
                "total_employee_salary_paid": round(salaries_paid, 2),
                "total_stock_valuation": round(stock_valuation_cost, 2),
                "total_retail_valuation": round(stock_valuation_retail, 2),
                "total_incoming_stock_value": round(incoming_stock_value, 2),
            },
            "daily_trends": sorted(daily_trend_map.values(), key=lambda x: x["date"]),
            "sections": {
                "bills": {
                    "bill_count": len(unique_bills),
                    "total_amount": round(bills_total_amount, 2),
                    "paid_amount": round(bills_paid_amount, 2),
                    "pending_amount": round(bills_pending_amount, 2),
                    "total_tax": round(bills_tax_total, 2),
                    "total_discount": round(bills_discount_total, 2),
                    "items": bills_list,
                },
                "customers": {
                    "total_customers": total_customers,
                    "active_buyers_count": len(customer_items),
                    "total_sales": round(bills_total_amount, 2),
                    "paid_payments": round(bills_paid_amount, 2),
                    "pending_payments": round(bills_pending_amount, 2),
                    "items": customer_items,
                },
                "suppliers": {
                    "total_suppliers": total_suppliers,
                    "total_purchases": round(total_purchases, 2),
                    "payments_made": round(total_supplier_paid, 2),
                    "pending_payments": round(total_supplier_pending, 2),
                    "items": supplier_items,
                },
                "expenses": {
                    "expense_count": len(expense_items),
                    "total_expenses": round(expenses_total, 2),
                    "items": expense_items,
                },
                "employees": {
                    "total_employees": active_emp_count,
                    "total_staff_count": len(emp_map),
                    "salaries_paid": round(salaries_paid, 2),
                    "pending_salaries": round(salaries_pending, 2),
                    "items": employee_salary_items,
                },
                "inventory": {
                    "total_products": len(products_by_id),
                    "total_units": round(total_stock_units, 2),
                    "stock_valuation_cost": round(stock_valuation_cost, 2),
                    "stock_valuation_retail": round(stock_valuation_retail, 2),
                    "incoming_orders_count": incoming_orders_count,
                    "incoming_stock_value": round(incoming_stock_value, 2),
                    "low_stock_count": len(low_stock_products),
                    "low_stock_products": low_stock_products,
                },
            },
        }
