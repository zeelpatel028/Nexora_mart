"""Grocery Billing & Invoice Repository."""
from typing import Optional
from sqlalchemy.orm import Session, selectinload
from ..models.grocery_bill_model import GroceryBill, GroceryInvoice


class GroceryBillRepository:
    @staticmethod
    def get_bill_with_items(db: Session, store_id: int, bill_id: int) -> Optional[GroceryBill]:
        bill = (
            db.query(GroceryBill)
            .options(selectinload(GroceryBill.items))
            .filter(
                GroceryBill.id == bill_id,
                GroceryBill.store_id == store_id,
                GroceryBill.is_deleted == False,
            )
            .first()
        )
        if not bill:
            inv_row = (
                db.query(GroceryInvoice)
                .filter(
                    GroceryInvoice.id == bill_id,
                    GroceryInvoice.store_id == store_id,
                )
                .first()
            )
            if inv_row and inv_row.bill_id:
                bill = (
                    db.query(GroceryBill)
                    .options(selectinload(GroceryBill.items))
                    .filter(
                        GroceryBill.id == inv_row.bill_id,
                        GroceryBill.store_id == store_id,
                        GroceryBill.is_deleted == False,
                    )
                    .first()
                )
        return bill
