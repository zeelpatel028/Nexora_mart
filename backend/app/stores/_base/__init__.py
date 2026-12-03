"""
Shared Store Module Base Infrastructure.
Provides concrete model bundle binding, pure SQLAlchemy queries, business services,
Pydantic schemas, and FastAPI router factories for all 8 independent store types.
"""
from .models_factory import StoreModelsBundle
from .schemas import (
    StoreCustomerCreate,
    StoreCustomerUpdate,
    StoreCustomerPaymentPayload,
    StoreSupplierCreate,
    StoreSupplierUpdate,
    StorePurchaseOrderCreate,
    StorePurchaseOrderReceive,
    StorePurchaseOrderPayment,
    StoreProductCreate,
    StoreProductUpdate,
    StoreStockAdjustPayload,
    StoreBillItemInput,
    StoreMakeBillRequest,
    StoreSettingUpdate,
    StorePrefixesUpdate,
    StoreExpenseCreate,
)
from .queries import StoreQueries
from .service import StoreModuleService
from .router import (
    build_home_router,
    build_customer_router,
    build_supplier_router,
    build_product_router,
    build_bill_router,
    build_setting_router,
    build_report_router,
)

__all__ = [
    "StoreModelsBundle",
    "StoreCustomerCreate",
    "StoreCustomerUpdate",
    "StoreCustomerPaymentPayload",
    "StoreSupplierCreate",
    "StoreSupplierUpdate",
    "StorePurchaseOrderCreate",
    "StorePurchaseOrderReceive",
    "StorePurchaseOrderPayment",
    "StoreProductCreate",
    "StoreProductUpdate",
    "StoreStockAdjustPayload",
    "StoreBillItemInput",
    "StoreMakeBillRequest",
    "StoreSettingUpdate",
    "StorePrefixesUpdate",
    "StoreExpenseCreate",
    "StoreQueries",
    "StoreModuleService",
    "build_home_router",
    "build_customer_router",
    "build_supplier_router",
    "build_product_router",
    "build_bill_router",
    "build_setting_router",
    "build_report_router",
]
