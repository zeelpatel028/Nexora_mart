"""Shared customer and Khata router factory for store-isolated modules."""
from typing import Optional, List
from fastapi import APIRouter, Depends, Query, status
from sqlalchemy.orm import Session

from ...api.dependencies import get_db, get_current_user, get_current_store
from ...dependencies.store_access import require_store_type
from ...models.user import User
from ...models.store import Store
from ...schemas.customer_schema import CustomerCreate, CustomerResponse, CustomerPaymentRequest
from ...api.v1 import customers_router as _base_customers


def create_store_customers_router(store_type: str) -> APIRouter:
    """Build a store-type-isolated customers & Khata router reusing shared customer logic."""
    router = APIRouter(
        prefix="/customers",
        tags=[f"{store_type.title()} Customers & Khata"],
        dependencies=[Depends(require_store_type(store_type))],
    )

    @router.get("/dashboard")
    def dashboard(
        db: Session = Depends(get_db),
        store: Store = Depends(get_current_store),
        user: User = Depends(get_current_user),
    ):
        return _base_customers.get_customer_dashboard_metrics(db=db, store=store, user=user)

    @router.get("", response_model=List[CustomerResponse])
    def list_customers(
        search: Optional[str] = None,
        limit: int = Query(50, ge=1, le=100),
        page: int = Query(1, ge=1),
        db: Session = Depends(get_db),
        store: Store = Depends(get_current_store),
        user: User = Depends(get_current_user),
    ):
        return _base_customers.list_customers(search=search, limit=limit, page=page, db=db, store=store, user=user)

    @router.post("", response_model=CustomerResponse, status_code=status.HTTP_201_CREATED)
    def create_customer(
        data: CustomerCreate,
        db: Session = Depends(get_db),
        store: Store = Depends(get_current_store),
        user: User = Depends(get_current_user),
    ):
        return _base_customers.create_customer(data=data, db=db, store=store, user=user)

    @router.get("/{customer_id}/details")
    def get_customer_details(
        customer_id: int,
        filter_status: Optional[str] = "ALL",
        db: Session = Depends(get_db),
        store: Store = Depends(get_current_store),
        user: User = Depends(get_current_user),
    ):
        return _base_customers.get_customer_details(
            customer_id=customer_id, filter_status=filter_status, db=db, store=store, user=user
        )

    @router.post("/{customer_id}/receive-payment")
    def receive_payment(
        customer_id: int,
        data: CustomerPaymentRequest,
        db: Session = Depends(get_db),
        store: Store = Depends(get_current_store),
        user: User = Depends(get_current_user),
    ):
        return _base_customers.receive_customer_payment(
            customer_id=customer_id, data=data, db=db, store=store, user=user
        )

    @router.get("/{customer_id}/statement")
    def get_statement(
        customer_id: int,
        db: Session = Depends(get_db),
        store: Store = Depends(get_current_store),
        user: User = Depends(get_current_user),
    ):
        return _base_customers.get_customer_statement(customer_id=customer_id, db=db, store=store, user=user)

    return router
