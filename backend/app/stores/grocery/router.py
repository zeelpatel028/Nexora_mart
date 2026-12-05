"""
Grocery Store Sub-Application Central Router.
Mounts both the standardized 7 store modules (/home, /customer, /supplier, /product, /bill, /setting, /report)
and the existing /products, /suppliers, /orders, /billing, /customers, /prefixes, /settings, /backup, /lookup,
/finance, /returns, /employees, /dashboard routes for 100% backward compatibility.
"""
from fastapi import APIRouter

from .routers import (
    home_module_router,
    customer_module_router,
    supplier_module_router,
    product_module_router,
    bill_module_router,
    setting_module_router,
    report_module_router,
    product_router,
    supplier_router,
    purchase_order_router,
    billing_router,
    customer_router,
    prefix_router,
    setting_router,
    backup_router,
    lookup_router,
    finance_router,
    return_router,
    employee_router,
    dashboard_router,
)

router = APIRouter()

# Standardized 7 modules
router.include_router(home_module_router)
router.include_router(customer_module_router)
router.include_router(supplier_module_router)
router.include_router(product_module_router)
router.include_router(bill_module_router)
router.include_router(setting_module_router)
router.include_router(report_module_router)

# Grocery v1 endpoints (preserved)
router.include_router(product_router)
router.include_router(supplier_router)
router.include_router(purchase_order_router)
router.include_router(billing_router)
router.include_router(customer_router)
router.include_router(prefix_router)
router.include_router(setting_router)
router.include_router(backup_router)
router.include_router(lookup_router)
router.include_router(finance_router)
router.include_router(return_router)
router.include_router(employee_router)
router.include_router(dashboard_router)
