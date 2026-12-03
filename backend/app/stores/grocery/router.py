"""
Grocery Store Sub-Application Central Router.
Mounts both the standardized 7 store modules (/home, /customer, /supplier, /product, /bill, /setting, /report)
and the existing /products, /suppliers, /orders, /billing, /customers, /prefixes, /settings, /backup, /lookup,
/finance, /returns, /employees, /dashboard routes for 100% backward compatibility.
"""
from fastapi import APIRouter
from .home.router import router as home_router
from .customer.router import router as customer_module_router
from .supplier.router import router as supplier_module_router
from .product.router import router as product_module_router
from .bill.router import router as bill_module_router
from .setting.router import router as setting_module_router
from .report.router import router as report_module_router

from .grocery_product.router import router as product_router
from .grocery_supplier.router import router as supplier_router
from .grocery_purchase_order.router import router as purchase_order_router
from .grocery_billing.router import router as billing_router
from .grocery_khata_customer.router import router as customer_router
from .grocery_prefix.router import router as prefix_router
from .grocery_setting.router import router as setting_router
from .grocery_backup.router import router as backup_router
from .grocery_lookup.router import router as lookup_router
from .grocery_finance.router import router as finance_router
from .grocery_returns.router import router as returns_router
from .grocery_employees.router import router as employees_router
from .dashboard_router import router as dashboard_router

router = APIRouter()

# Standardized 7 modules
router.include_router(home_router)
router.include_router(customer_module_router)
router.include_router(supplier_module_router)
router.include_router(product_module_router)
router.include_router(bill_module_router)
router.include_router(setting_module_router)
router.include_router(report_module_router)

# Existing Grocery v1 endpoints (preserved)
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
router.include_router(returns_router)
router.include_router(employees_router)
router.include_router(dashboard_router)
