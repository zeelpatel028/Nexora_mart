"""Store-wise modular routers and factory helpers."""
from fastapi import APIRouter, Depends
from ..dependencies.store_access import require_store_type
from ..common.billing import create_store_billing_router, create_store_available_products_router
from ..common.customers import create_store_customers_router


def build_store_router(store_type: str) -> APIRouter:
    """Create a store-type-isolated router mounting billing, available products, and customers."""
    router = APIRouter(dependencies=[Depends(require_store_type(store_type))])
    router.include_router(create_store_billing_router(store_type))
    router.include_router(create_store_available_products_router(store_type))
    router.include_router(create_store_customers_router(store_type))
    return router
