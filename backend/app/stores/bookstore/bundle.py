from .._base.models_factory import StoreModelsBundle
from .customer.models import BookstoreCustomer
from .supplier.models import BookstoreSupplier, BookstorePurchaseOrder
from .product.models import BookstoreProduct, BookstoreProductBatch
from .bill.models import BookstoreBill, BookstoreBillItem
from .setting.models import BookstoreSetting, BookstorePrefix, BookstoreIdCounter
from .report.models import BookstoreExpense

BOOKSTORE_BUNDLE = StoreModelsBundle(
    store_key="bookstore",
    Customer=BookstoreCustomer,
    Supplier=BookstoreSupplier,
    Product=BookstoreProduct,
    ProductBatch=BookstoreProductBatch,
    PurchaseOrder=BookstorePurchaseOrder,
    Bill=BookstoreBill,
    BillItem=BookstoreBillItem,
    Setting=BookstoreSetting,
    Prefix=BookstorePrefix,
    IdCounter=BookstoreIdCounter,
    Expense=BookstoreExpense,
)
