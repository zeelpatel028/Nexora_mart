from .._base.models_factory import StoreModelsBundle
from .customer.models import MedicalCustomer
from .supplier.models import MedicalSupplier, MedicalPurchaseOrder
from .product.models import MedicalProduct, MedicalProductBatch
from .bill.models import MedicalBill, MedicalBillItem
from .setting.models import MedicalSetting, MedicalPrefix, MedicalIdCounter
from .report.models import MedicalExpense

MEDICAL_BUNDLE = StoreModelsBundle(
    store_key="medical",
    Customer=MedicalCustomer,
    Supplier=MedicalSupplier,
    Product=MedicalProduct,
    ProductBatch=MedicalProductBatch,
    PurchaseOrder=MedicalPurchaseOrder,
    Bill=MedicalBill,
    BillItem=MedicalBillItem,
    Setting=MedicalSetting,
    Prefix=MedicalPrefix,
    IdCounter=MedicalIdCounter,
    Expense=MedicalExpense,
)
