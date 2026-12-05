"""
Grocery Store Core Configuration & Model Bundle.
"""
from app.stores._base.models_factory import StoreModelsBundle
from ..models.grocery_customer_model import GroceryCustomer
from ..models.grocery_supplier_model import GrocerySupplier
from ..models.grocery_purchase_order_model import GroceryPurchaseOrder
from ..models.grocery_product_model import GroceryProduct, GroceryProductBatch
from ..models.grocery_bill_model import GroceryBill, GroceryBillItem
from ..models.grocery_setting_model import GrocerySetting
from ..models.grocery_prefix_model import GroceryPrefix, GroceryIdCounter
from ..models.grocery_finance_model import GroceryExpense

GROCERY_STORE_CANONICAL_CODES = {"grocery", "supermarket", "kirana", "grocery store"}

DEFAULT_GST_RATES = [0.0, 5.0, 12.0, 18.0, 28.0]
DEFAULT_UNITS = [
    ("Kilogram", "kg"),
    ("Gram", "g"),
    ("Litre", "litre"),
    ("Millilitre", "ml"),
    ("Piece", "piece"),
    ("Packet", "packet"),
    ("Box", "box"),
    ("Dozen", "dozen"),
]

GROCERY_BUNDLE = StoreModelsBundle(
    store_key="grocery",
    Customer=GroceryCustomer,
    Supplier=GrocerySupplier,
    PurchaseOrder=GroceryPurchaseOrder,
    Product=GroceryProduct,
    ProductBatch=GroceryProductBatch,
    Bill=GroceryBill,
    BillItem=GroceryBillItem,
    Setting=GrocerySetting,
    Prefix=GroceryPrefix,
    IdCounter=GroceryIdCounter,
    Expense=GroceryExpense,
)


def is_grocery_store(store) -> bool:
    """Return True if the given Store ORM object belongs to the Grocery store type."""
    if not store:
        return False
    code = ""
    if getattr(store, "store_type_rel", None) and getattr(store.store_type_rel, "code", None):
        code = str(store.store_type_rel.code).strip().lower()
    elif getattr(store, "shop_category", None) and getattr(store.shop_category, "code", None):
        code = str(store.shop_category.code).strip().lower()
    elif getattr(store, "store_type", None):
        code = str(store.store_type).strip().lower()
    return code in GROCERY_STORE_CANONICAL_CODES or "grocery" in code or "kirana" in code or "supermarket" in code
