"""
Shared Store Module Base Infrastructure (non-eager package root).
Provides concrete model bundle binding, pure SQLAlchemy queries, business services,
Pydantic schemas, and FastAPI router factories for all 8 independent store types.
"""
from importlib import import_module

_EXPORT_MAP = {
    "StoreModelsBundle": (".models_factory", "StoreModelsBundle"),
    "StoreCustomerCreate": (".schemas", "StoreCustomerCreate"),
    "StoreCustomerUpdate": (".schemas", "StoreCustomerUpdate"),
    "StoreCustomerPaymentPayload": (".schemas", "StoreCustomerPaymentPayload"),
    "StoreSupplierCreate": (".schemas", "StoreSupplierCreate"),
    "StoreSupplierUpdate": (".schemas", "StoreSupplierUpdate"),
    "StorePurchaseOrderCreate": (".schemas", "StorePurchaseOrderCreate"),
    "StorePurchaseOrderReceive": (".schemas", "StorePurchaseOrderReceive"),
    "StorePurchaseOrderPayment": (".schemas", "StorePurchaseOrderPayment"),
    "StoreProductCreate": (".schemas", "StoreProductCreate"),
    "StoreProductUpdate": (".schemas", "StoreProductUpdate"),
    "StoreStockAdjustPayload": (".schemas", "StoreStockAdjustPayload"),
    "StoreBillItemInput": (".schemas", "StoreBillItemInput"),
    "StoreMakeBillRequest": (".schemas", "StoreMakeBillRequest"),
    "StoreSettingUpdate": (".schemas", "StoreSettingUpdate"),
    "StorePrefixesUpdate": (".schemas", "StorePrefixesUpdate"),
    "StoreExpenseCreate": (".schemas", "StoreExpenseCreate"),
    "StoreQueries": (".queries", "StoreQueries"),
    "StoreModuleService": (".service", "StoreModuleService"),
    "build_home_router": (".router", "build_home_router"),
    "build_customer_router": (".router", "build_customer_router"),
    "build_supplier_router": (".router", "build_supplier_router"),
    "build_product_router": (".router", "build_product_router"),
    "build_bill_router": (".router", "build_bill_router"),
    "build_setting_router": (".router", "build_setting_router"),
    "build_report_router": (".router", "build_report_router"),
}


def __getattr__(name: str):
    if name in _EXPORT_MAP:
        mod_name, attr_name = _EXPORT_MAP[name]
        module = import_module(mod_name, __name__)
        return getattr(module, attr_name)
    raise AttributeError(f"module {__name__!r} has no attribute {name!r}")


__all__ = list(_EXPORT_MAP.keys())
