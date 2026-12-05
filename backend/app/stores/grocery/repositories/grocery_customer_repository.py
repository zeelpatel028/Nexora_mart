"""Grocery Khata Customer Repository."""
from typing import Optional
from sqlalchemy.orm import Session
from ..models.grocery_customer_model import GroceryCustomer


class GroceryCustomerRepository:
    @staticmethod
    def get_by_id(db: Session, store_id: int, customer_id: int) -> Optional[GroceryCustomer]:
        return (
            db.query(GroceryCustomer)
            .filter(
                GroceryCustomer.id == customer_id,
                GroceryCustomer.store_id == store_id,
                GroceryCustomer.is_deleted == False,
            )
            .first()
        )
