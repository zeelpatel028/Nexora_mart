from .._base.models_factory import StoreModelsBundle
from .customer.models import FurnitureCustomer
from .supplier.models import FurnitureSupplier, FurniturePurchaseOrder
from .product.models import FurnitureProduct, FurnitureProductBatch
from .bill.models import FurnitureBill, FurnitureBillItem
from .setting.models import FurnitureSetting, FurniturePrefix, FurnitureIdCounter
from .report.models import FurnitureExpense

FURNITURE_BUNDLE = StoreModelsBundle(
    store_key="furniture",
    Customer=FurnitureCustomer,
    Supplier=FurnitureSupplier,
    Product=FurnitureProduct,
    ProductBatch=FurnitureProductBatch,
    PurchaseOrder=FurniturePurchaseOrder,
    Bill=FurnitureBill,
    BillItem=FurnitureBillItem,
    Setting=FurnitureSetting,
    Prefix=FurniturePrefix,
    IdCounter=FurnitureIdCounter,
    Expense=FurnitureExpense,
)
