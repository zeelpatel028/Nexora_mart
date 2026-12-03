from .._base.models_factory import StoreModelsBundle
from .customer.models import ClothingCustomer
from .supplier.models import ClothingSupplier, ClothingPurchaseOrder
from .product.models import ClothingProduct, ClothingProductBatch
from .bill.models import ClothingBill, ClothingBillItem
from .setting.models import ClothingSetting, ClothingPrefix, ClothingIdCounter
from .report.models import ClothingExpense

CLOTHING_BUNDLE = StoreModelsBundle(
    store_key="clothing",
    Customer=ClothingCustomer,
    Supplier=ClothingSupplier,
    Product=ClothingProduct,
    ProductBatch=ClothingProductBatch,
    PurchaseOrder=ClothingPurchaseOrder,
    Bill=ClothingBill,
    BillItem=ClothingBillItem,
    Setting=ClothingSetting,
    Prefix=ClothingPrefix,
    IdCounter=ClothingIdCounter,
    Expense=ClothingExpense,
)
