from .._base.models_factory import StoreModelsBundle
from .customer.models import PlasticCustomer
from .supplier.models import PlasticSupplier, PlasticPurchaseOrder
from .product.models import PlasticProduct, PlasticProductBatch
from .bill.models import PlasticBill, PlasticBillItem
from .setting.models import PlasticSetting, PlasticPrefix, PlasticIdCounter
from .report.models import PlasticExpense

PLASTIC_BUNDLE = StoreModelsBundle(
    store_key="plastic",
    Customer=PlasticCustomer,
    Supplier=PlasticSupplier,
    Product=PlasticProduct,
    ProductBatch=PlasticProductBatch,
    PurchaseOrder=PlasticPurchaseOrder,
    Bill=PlasticBill,
    BillItem=PlasticBillItem,
    Setting=PlasticSetting,
    Prefix=PlasticPrefix,
    IdCounter=PlasticIdCounter,
    Expense=PlasticExpense,
)
