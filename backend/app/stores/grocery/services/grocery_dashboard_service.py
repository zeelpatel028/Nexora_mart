"""Grocery Dashboard, Sales Report, and Inventory Valuation Service."""
import datetime
from sqlalchemy.orm import Session
from ..repositories.grocery_dashboard_repository import GroceryDashboardRepository


class GroceryDashboardService:
    @staticmethod
    def get_overview(db: Session, store_id: int) -> dict:
        now = datetime.datetime.now(datetime.timezone.utc)
        today_start = now.replace(hour=0, minute=0, second=0, microsecond=0)

        sales = GroceryDashboardRepository.get_sales_summary(db, store_id, today_start)
        low_stock_rows, expiring_rows, total_expenses = GroceryDashboardRepository.get_low_stock_and_expiring(
            db, store_id, now
        )

        all_agg = sales["all_agg"]
        return {
            "today_sales": round(float(sales["today_sales_val"]), 2),
            "today_bills_count": sales["today_bills_count"],
            "total_bills_count": int(all_agg[0] or 0) if all_agg else 0,
            "total_revenue": round(float(all_agg[1] or 0.0), 2) if all_agg else 0.0,
            "pending_khata_amount": round(float(sales["pending_khata_val"]), 2),
            "pending_khata_bills": sales["pending_khata_bills"],
            "low_stock_count": len(low_stock_rows),
            "expiring_soon_count": len(expiring_rows),
            "total_expenses": round(float(total_expenses), 2),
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

    @staticmethod
    def get_sales_report(db: Session, store_id: int, period: str = "daily", days: int = 7) -> dict:
        days_val = days if isinstance(days, int) else 7
        now = datetime.datetime.now(datetime.timezone.utc)
        cutoff = now - datetime.timedelta(days=days_val)

        agg, recent_bills = GroceryDashboardRepository.get_sales_report_rows(db, store_id, cutoff)

        daily_map = {}
        for b in recent_bills:
            day_str = str(b.created_at)[:10]
            if day_str not in daily_map:
                daily_map[day_str] = {"date": day_str, "sales": 0.0, "orders": 0}
            daily_map[day_str]["sales"] = round(daily_map[day_str]["sales"] + float(b.grand_total or 0.0), 2)
            daily_map[day_str]["orders"] += 1

        return {
            "period": period,
            "total_revenue": round(float(agg[0] or 0.0), 2) if agg else 0.0,
            "total_tax_collected": round(float(agg[1] or 0.0), 2) if agg else 0.0,
            "bills_count": int(agg[2] or 0) if agg else 0,
            "daily_trends": sorted(daily_map.values(), key=lambda x: x["date"]),
            "recent_bills": [
                {
                    "id": b.id,
                    "invoice_code": b.invoice_code,
                    "created_at": str(b.created_at),
                    "grand_total": b.grand_total,
                    "total_tax": b.total_tax,
                    "payment_status": b.payment_status,
                    "payment_method": b.payment_method,
                }
                for b in recent_bills[:20]
            ],
        }

    @staticmethod
    def get_inventory_valuation(db: Session, store_id: int) -> dict:
        prods = GroceryDashboardRepository.get_active_products_for_valuation(db, store_id)
        cost_val = sum(float(p.available_stock or 0) * float(p.purchase_price_with_tax or 0) for p in prods)
        retail_val = sum(float(p.available_stock or 0) * float(p.selling_price_with_tax or 0) for p in prods)
        total_units = sum(float(p.available_stock or 0) for p in prods)
        margin = retail_val - cost_val
        margin_pct = round((margin / retail_val) * 100.0, 2) if retail_val > 0 else 0.0
        return {
            "total_items": len(prods),
            "total_units": round(total_units, 2),
            "total_cost_value": round(cost_val, 2),
            "total_retail_value": round(retail_val, 2),
            "potential_margin_value": round(margin, 2),
            "margin_percentage": margin_pct,
        }
