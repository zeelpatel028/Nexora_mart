"""Standardized StoreQueries Repositories for Grocery Store Base Modules."""
from app.stores._base.queries import StoreQueries
from ..core.grocery_config import GROCERY_BUNDLE


class GroceryHomeQueries(StoreQueries):
    BUNDLE = GROCERY_BUNDLE


class GroceryCustomerQueries(StoreQueries):
    BUNDLE = GROCERY_BUNDLE


class GrocerySupplierQueries(StoreQueries):
    BUNDLE = GROCERY_BUNDLE


class GroceryProductQueries(StoreQueries):
    BUNDLE = GROCERY_BUNDLE


class GroceryBillQueries(StoreQueries):
    BUNDLE = GROCERY_BUNDLE


class GrocerySettingQueries(StoreQueries):
    BUNDLE = GROCERY_BUNDLE


class GroceryReportQueries(StoreQueries):
    BUNDLE = GROCERY_BUNDLE
