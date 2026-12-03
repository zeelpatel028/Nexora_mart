"""
Furniture Store Sub-Application Central Router.
Mounts all 7 independent furniture modules:
/home, /customer, /supplier, /product, /bill, /setting, /report.
"""
from fastapi import APIRouter
from .home.router import router as home_router
from .customer.router import router as customer_router
from .supplier.router import router as supplier_router
from .product.router import router as product_router
from .bill.router import router as bill_router
from .setting.router import router as setting_router
from .report.router import router as report_router

router = APIRouter()
router.include_router(home_router)
router.include_router(customer_router)
router.include_router(supplier_router)
router.include_router(product_router)
router.include_router(bill_router)
router.include_router(setting_router)
router.include_router(report_router)
