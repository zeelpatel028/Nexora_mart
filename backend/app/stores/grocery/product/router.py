from ..._base.router import build_product_router
from ..bundle import GROCERY_BUNDLE
from .service import GroceryProductService

router = build_product_router(GROCERY_BUNDLE, service_cls=GroceryProductService)
