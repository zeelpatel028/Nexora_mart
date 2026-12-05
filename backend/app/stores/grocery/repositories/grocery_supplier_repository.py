"""Grocery Supplier & Purchase Order Repository."""
from typing import Optional
from sqlalchemy.orm import Session
from ..models.grocery_supplier_model import GrocerySupplier
from ..models.grocery_purchase_order_model import GroceryPurchaseOrder


class GrocerySupplierRepository:
    @staticmethod
    def get_supplier_by_id(db: Session, store_id: int, supplier_id: int) -> Optional[GrocerySupplier]:
        return (
            db.query(GrocerySupplier)
            .filter(
                GrocerySupplier.id == supplier_id,
                GrocerySupplier.store_id == store_id,
                GrocerySupplier.is_deleted == False,
            )
            .first()
        )

    @staticmethod
    def get_purchase_order_by_id(db: Session, store_id: int, order_id: int) -> Optional[GroceryPurchaseOrder]:
        return (
            db.query(GroceryPurchaseOrder)
            .filter(
                GroceryPurchaseOrder.id == order_id,
                GroceryPurchaseOrder.store_id == store_id,
                GroceryPurchaseOrder.is_deleted == False,
            )
            .first()
        )
