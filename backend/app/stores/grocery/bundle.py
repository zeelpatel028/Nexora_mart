from .._base.models_factory import StoreModelsBundle
from .customer.models import GroceryCustomer
from .supplier.models import GrocerySupplier, GroceryPurchaseOrder
from .product.models import GroceryProduct, GroceryProductBatch
from .bill.models import GroceryBill, GroceryBillItem
from .setting.models import GrocerySetting, GroceryPrefix, GroceryIdCounter
from .report.models import GroceryExpense

GROCERY_BUNDLE = StoreModelsBundle(
    store_key="grocery",
    Customer=GroceryCustomer,
    Supplier=GrocerySupplier,
    Product=GroceryProduct,
    ProductBatch=GroceryProductBatch,
    PurchaseOrder=GroceryPurchaseOrder,
    Bill=GroceryBill,
    BillItem=GroceryBillItem,
    Setting=GrocerySetting,
    Prefix=GroceryPrefix,
    IdCounter=GroceryIdCounter,
    Expense=GroceryExpense,
)
