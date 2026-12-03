from .._base.models_factory import StoreModelsBundle
from .customer.models import HandloomCustomer
from .supplier.models import HandloomSupplier, HandloomPurchaseOrder
from .product.models import HandloomProduct, HandloomProductBatch
from .bill.models import HandloomBill, HandloomBillItem
from .setting.models import HandloomSetting, HandloomPrefix, HandloomIdCounter
from .report.models import HandloomExpense

HANDLOOM_BUNDLE = StoreModelsBundle(
    store_key="handloom",
    Customer=HandloomCustomer,
    Supplier=HandloomSupplier,
    Product=HandloomProduct,
    ProductBatch=HandloomProductBatch,
    PurchaseOrder=HandloomPurchaseOrder,
    Bill=HandloomBill,
    BillItem=HandloomBillItem,
    Setting=HandloomSetting,
    Prefix=HandloomPrefix,
    IdCounter=HandloomIdCounter,
    Expense=HandloomExpense,
)
