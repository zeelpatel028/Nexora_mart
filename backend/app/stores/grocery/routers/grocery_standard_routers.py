"""Standardized 7 Store Module Routers for Grocery (/home, /customer, /supplier, /product, /bill, /setting, /report)."""
from app.stores._base.router import (
    build_home_router,
    build_customer_router,
    build_supplier_router,
    build_product_router,
    build_bill_router,
    build_setting_router,
    build_report_router,
)
from ..core.grocery_config import GROCERY_BUNDLE
from ..services.grocery_module_services import (
    GroceryHomeModuleService,
    GroceryCustomerModuleService,
    GrocerySupplierModuleService,
    GroceryProductModuleService,
    GroceryBillModuleService,
    GrocerySettingModuleService,
    GroceryReportModuleService,
)

home_module_router = build_home_router(GROCERY_BUNDLE, service_cls=GroceryHomeModuleService)
customer_module_router = build_customer_router(GROCERY_BUNDLE, service_cls=GroceryCustomerModuleService)
supplier_module_router = build_supplier_router(GROCERY_BUNDLE, service_cls=GrocerySupplierModuleService)
product_module_router = build_product_router(GROCERY_BUNDLE, service_cls=GroceryProductModuleService)
bill_module_router = build_bill_router(GROCERY_BUNDLE, service_cls=GroceryBillModuleService)
setting_module_router = build_setting_router(GROCERY_BUNDLE, service_cls=GrocerySettingModuleService)
report_module_router = build_report_router(GROCERY_BUNDLE, service_cls=GroceryReportModuleService)

__all__ = [
    "home_module_router",
    "customer_module_router",
    "supplier_module_router",
    "product_module_router",
    "bill_module_router",
    "setting_module_router",
    "report_module_router",
]
