from ..._base.router import build_home_router
from ..bundle import GROCERY_BUNDLE
from .service import GroceryHomeService

router = build_home_router(GROCERY_BUNDLE, service_cls=GroceryHomeService)
