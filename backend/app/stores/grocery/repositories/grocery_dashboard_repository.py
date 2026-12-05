"""Repository layer for Grocery Dashboard, Sales Reports, and Inventory Valuation queries."""
import datetime
from sqlalchemy import func
from sqlalchemy.orm import Session

from ..models.grocery_bill_model import GroceryBill
from ..models.grocery_product_model import GroceryProduct, GroceryProductBatch
from ..models.grocery_finance_model import GroceryExpense


class GroceryDashboardRepository:
    """Encapsulates read queries for Grocery dashboard metrics and reports."""

    @staticmethod
    def get_sales_summary(db: Session, store_id: int, today_start: datetime.datetime):
        today_sales_val = (
            db.query(func.sum(GroceryBill.grand_total))
            .filter(
                GroceryBill.store_id == store_id,
                GroceryBill.created_at >= today_start,
                GroceryBill.is_deleted == False,
            )
            .scalar()
            or 0.0
        )

        today_bills_count = (
            db.query(func.count(GroceryBill.id))
            .filter(
                GroceryBill.store_id == store_id,
                GroceryBill.created_at >= today_start,
                GroceryBill.is_deleted == False,
            )
            .scalar()
            or 0
        )

        all_agg = (
            db.query(
                func.count(GroceryBill.id),
                func.coalesce(func.sum(GroceryBill.grand_total), 0.0),
            )
            .filter(
                GroceryBill.store_id == store_id,
                GroceryBill.is_deleted == False,
            )
            .first()
        )

        pending_khata_val = (
            db.query(func.sum(GroceryBill.grand_total))
            .filter(
                GroceryBill.store_id == store_id,
                GroceryBill.customer_type == "khata",
                GroceryBill.payment_status == "unpaid",
                GroceryBill.is_deleted == False,
            )
            .scalar()
            or 0.0
        )

        pending_khata_bills = (
            db.query(func.count(GroceryBill.id))
            .filter(
                GroceryBill.store_id == store_id,
                GroceryBill.customer_type == "khata",
                GroceryBill.payment_status == "unpaid",
                GroceryBill.is_deleted == False,
            )
            .scalar()
            or 0
        )

        return {
            "today_sales_val": today_sales_val,
            "today_bills_count": today_bills_count,
            "all_agg": all_agg,
            "pending_khata_val": pending_khata_val,
            "pending_khata_bills": pending_khata_bills,
        }

    @staticmethod
    def get_low_stock_and_expiring(db: Session, store_id: int, now: datetime.datetime):
        low_stock_rows = (
            db.query(GroceryProduct)
            .filter(
                GroceryProduct.store_id == store_id,
                GroceryProduct.low_stock_enabled == True,
                GroceryProduct.available_stock <= GroceryProduct.low_stock_qty,
                GroceryProduct.is_deleted == False,
            )
            .limit(20)
            .all()
        )

        thirty_days_later = now + datetime.timedelta(days=30)
        expiring_rows = (
            db.query(GroceryProductBatch, GroceryProduct.name)
            .join(GroceryProduct, GroceryProductBatch.product_id == GroceryProduct.id)
            .filter(
                GroceryProductBatch.store_id == store_id,
                GroceryProductBatch.expiry_date != None,
                GroceryProductBatch.expiry_date <= thirty_days_later,
                GroceryProductBatch.remaining_qty > 0,
                GroceryProductBatch.is_deleted == False,
            )
            .order_by(GroceryProductBatch.expiry_date.asc())
            .limit(20)
            .all()
        )

        total_expenses = (
            db.query(func.coalesce(func.sum(GroceryExpense.amount), 0.0))
            .filter(
                GroceryExpense.store_id == store_id,
                GroceryExpense.is_deleted == False,
            )
            .scalar()
            or 0.0
        )

        return low_stock_rows, expiring_rows, total_expenses

    @staticmethod
    def get_sales_report_rows(db: Session, store_id: int, cutoff: datetime.datetime):
        agg = (
            db.query(
                func.coalesce(func.sum(GroceryBill.grand_total), 0.0),
                func.coalesce(func.sum(GroceryBill.total_tax), 0.0),
                func.count(GroceryBill.id),
            )
            .filter(
                GroceryBill.store_id == store_id,
                GroceryBill.created_at >= cutoff,
                GroceryBill.is_deleted == False,
            )
            .first()
        )

        recent_bills = (
            db.query(GroceryBill)
            .filter(
                GroceryBill.store_id == store_id,
                GroceryBill.created_at >= cutoff,
                GroceryBill.is_deleted == False,
            )
            .order_by(GroceryBill.created_at.desc())
            .limit(50)
            .all()
        )
        return agg, recent_bills

    @staticmethod
    def get_active_products_for_valuation(db: Session, store_id: int):
        return (
            db.query(GroceryProduct)
            .filter(
                GroceryProduct.store_id == store_id,
                GroceryProduct.is_deleted == False,
            )
            .all()
        )
