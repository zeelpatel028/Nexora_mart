"""
Central API Router for Tulsi Mart.
Mounts common auth/store endpoints, backward-compatible legacy routes,
and all 8 independent store-wise sub-applications.
"""
from fastapi import APIRouter, Depends

from .auth.router import router as auth_router
from .auth.dependencies import enforce_route_rbac
from app.stores.grocery.routers.employee_management_router import (
    router as employee_router,
    portal_router as employee_portal_router,
)
from app.stores._legacy.v1_routes.billing_router import router as v1_billing_router
from app.stores._legacy.v1_routes.customers_router import router as v1_customers_router
from app.stores._legacy.v1_routes.orders_router import router as v1_orders_router
from app.stores._legacy.v1_routes.settings_router import router as v1_settings_router
from app.stores._legacy.v1_routes.store_prefixes_router import router as v1_store_prefixes_router
from app.stores._legacy.v1_routes.suppliers_router import router as v1_suppliers_router
from app.stores._platform.account_routes import router as account_router
from app.stores._platform.store_routes import router as store_router
from app.stores._platform.store_type_routes import router as store_type_router
from app.stores.agro.product.legacy_routes import router as agro_product_router
from app.stores.clothing.product.legacy_routes import router as clothing_product_router
from app.stores.furniture.product.legacy_routes import router as furniture_product_router
from app.stores.handloom.product.legacy_routes import router as handloom_product_router
from app.stores.medical.product.legacy_routes import router as medical_product_router
from app.stores.plastic.product.legacy_routes import router as plastic_product_router
from app.stores._legacy.routes.bill_routes import router as bill_router
from app.stores._legacy.routes.brand_routes import router as brand_router
from app.stores._legacy.routes.cart_routes import router as cart_router
from app.stores._legacy.routes.category_routes import router as category_router
from app.stores._legacy.routes.common_product_routes import router as common_product_router
from app.stores._legacy.routes.finance_routes import router as finance_router
from app.stores._legacy.routes.inventory_routes import router as inventory_router
from app.stores._legacy.routes.order_routes import router as order_router
from app.stores._legacy.routes.partner_routes import router as partner_router
from app.stores._legacy.routes.product_routes import router as product_router
from app.stores._legacy.routes.purchase_routes import router as purchase_router
from app.stores._legacy.routes.report_routes import router as report_router
from app.stores._legacy.routes.return_routes import router as return_router
from app.stores._legacy.routes.sale_routes import router as sale_router
from app.stores._legacy.routes.unit_routes import router as unit_router
from app.stores._legacy.routes.wishlist_routes import router as wishlist_router
from .stores.grocery.router import router as grocery_router
from .stores.clothing.router import router as clothing_router
from .stores.agro.router import router as agro_router
from .stores.plastic.router import router as plastic_router
from .stores.handloom.router import router as handloom_router
from .stores.furniture.router import router as furniture_router
from .stores.bookstore.router import router as bookstore_router
from .stores.medical.router import router as medical_router

STORE_ROUTERS = {
    "grocery": grocery_router,
    "clothing": clothing_router,
    "agro": agro_router,
    "plastic": plastic_router,
    "handloom": handloom_router,
    "furniture": furniture_router,
    "bookstore": bookstore_router,
    "medical": medical_router,
}


def register_api_routes(app, api_prefix: str = "/api") -> None:
    """Mount all common, legacy, and store-wise routers onto FastAPI app."""
    public_or_self_routers = [
        auth_router,
        store_type_router,
        employee_router,
        employee_portal_router,
    ]
    protected_routers = [
        store_router,
        category_router,
        brand_router,
        product_router,
        clothing_product_router,
        agro_product_router,
        medical_product_router,
        plastic_product_router,
        handloom_product_router,
        furniture_product_router,
        common_product_router,
        inventory_router,
        sale_router,
        bill_router,
        v1_billing_router,
        v1_orders_router,
        v1_customers_router,
        v1_suppliers_router,
        v1_store_prefixes_router,
        v1_settings_router,
        order_router,
        purchase_router,
        partner_router,
        finance_router,
        report_router,
        account_router,
        unit_router,
        return_router,
        cart_router,
        wishlist_router,
    ]
    for r in public_or_self_routers:
        app.include_router(r, prefix=api_prefix)
        if api_prefix != "/api/v1":
            app.include_router(r, prefix="/api/v1")

    rbac_deps = [Depends(enforce_route_rbac)]
    for r in protected_routers:
        app.include_router(r, prefix=api_prefix, dependencies=rbac_deps)
        if api_prefix != "/api/v1":
            app.include_router(r, prefix="/api/v1", dependencies=rbac_deps)

    for store_key, s_router in STORE_ROUTERS.items():
        app.include_router(s_router, prefix=f"/api/v1/{store_key}", dependencies=rbac_deps)
        app.include_router(s_router, prefix=f"/api/{store_key}", dependencies=rbac_deps)


api_router = APIRouter()
api_router.include_router(auth_router)
for _sk, _sr in STORE_ROUTERS.items():
    api_router.include_router(_sr, prefix=f"/{_sk}")

__all__ = ["api_router", "register_api_routes", "STORE_ROUTERS"]
