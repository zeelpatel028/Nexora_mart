"""Standardized StoreModuleService Implementations for Grocery Store Base Modules."""
from app.stores._base.service import StoreModuleService
from ..core.grocery_config import GROCERY_BUNDLE


class GroceryHomeModuleService(StoreModuleService):
    BUNDLE = GROCERY_BUNDLE


class GroceryCustomerModuleService(StoreModuleService):
    BUNDLE = GROCERY_BUNDLE


class GrocerySupplierModuleService(StoreModuleService):
    BUNDLE = GROCERY_BUNDLE


class GroceryProductModuleService(StoreModuleService):
    BUNDLE = GROCERY_BUNDLE


class GroceryBillModuleService(StoreModuleService):
    BUNDLE = GROCERY_BUNDLE


class GrocerySettingModuleService(StoreModuleService):
    BUNDLE = GROCERY_BUNDLE


class GroceryReportModuleService(StoreModuleService):
    BUNDLE = GROCERY_BUNDLE
