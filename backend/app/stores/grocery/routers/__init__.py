"""Grocery Store API Routers Package."""
from .grocery_standard_routers import (
    home_module_router,
    customer_module_router,
    supplier_module_router,
    product_module_router,
    bill_module_router,
    setting_module_router,
    report_module_router,
)
from .grocery_product_router import router as product_router
from .grocery_supplier_router import router as supplier_router
from .grocery_purchase_order_router import router as purchase_order_router
from .grocery_billing_router import router as billing_router
from .grocery_customer_router import router as customer_router
from .grocery_prefix_router import router as prefix_router
from .grocery_setting_router import router as setting_router
from .grocery_backup_router import router as backup_router
from .grocery_lookup_router import router as lookup_router
from .grocery_finance_router import router as finance_router
from .grocery_return_router import router as return_router
from .grocery_employee_router import router as employee_router
from .employee_management_router import (
    router as employee_management_router,
    portal_router as employee_portal_router,
)
from .grocery_dashboard_router import router as dashboard_router

__all__ = [
    "home_module_router",
    "customer_module_router",
    "supplier_module_router",
    "product_module_router",
    "bill_module_router",
    "setting_module_router",
    "report_module_router",
    "product_router",
    "supplier_router",
    "purchase_order_router",
    "billing_router",
    "customer_router",
    "prefix_router",
    "setting_router",
    "backup_router",
    "lookup_router",
    "finance_router",
    "return_router",
    "employee_router",
    "employee_management_router",
    "employee_portal_router",
    "dashboard_router",
]
