from ..._base.router import build_bill_router
from ..bundle import GROCERY_BUNDLE
from .service import GroceryBillService

router = build_bill_router(GROCERY_BUNDLE, service_cls=GroceryBillService)
