"""Grocery Product & Batch Repository."""
from typing import Optional, Union, List
from sqlalchemy.orm import Session
from ..models.grocery_product_model import GroceryProduct, GroceryProductBatch


class GroceryProductRepository:
    @staticmethod
    def get_by_id(db: Session, store_id: int, product_id: Union[str, int]) -> Optional[GroceryProduct]:
        return (
            db.query(GroceryProduct)
            .filter(
                GroceryProduct.id == product_id,
                GroceryProduct.store_id == store_id,
                GroceryProduct.is_deleted == False,
            )
            .first()
        )

    @staticmethod
    def list_batches(db: Session, store_id: int, product_id: Union[str, int]) -> List[GroceryProductBatch]:
        return (
            db.query(GroceryProductBatch)
            .filter(
                GroceryProductBatch.store_id == store_id,
                GroceryProductBatch.product_id == product_id,
                GroceryProductBatch.is_deleted == False,
            )
            .order_by(GroceryProductBatch.received_at.desc())
            .all()
        )
