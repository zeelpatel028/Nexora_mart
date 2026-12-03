from ..._base.router import build_customer_router
from ..bundle import GROCERY_BUNDLE
from .service import GroceryCustomerService

router = build_customer_router(GROCERY_BUNDLE, service_cls=GroceryCustomerService)
