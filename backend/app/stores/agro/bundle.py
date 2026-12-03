from .._base.models_factory import StoreModelsBundle
from .customer.models import AgroCustomer
from .supplier.models import AgroSupplier, AgroPurchaseOrder
from .product.models import AgroProduct, AgroProductBatch
from .bill.models import AgroBill, AgroBillItem
from .setting.models import AgroSetting, AgroPrefix, AgroIdCounter
from .report.models import AgroExpense

AGRO_BUNDLE = StoreModelsBundle(
    store_key="agro",
    Customer=AgroCustomer,
    Supplier=AgroSupplier,
    Product=AgroProduct,
    ProductBatch=AgroProductBatch,
    PurchaseOrder=AgroPurchaseOrder,
    Bill=AgroBill,
    BillItem=AgroBillItem,
    Setting=AgroSetting,
    Prefix=AgroPrefix,
    IdCounter=AgroIdCounter,
    Expense=AgroExpense,
)
