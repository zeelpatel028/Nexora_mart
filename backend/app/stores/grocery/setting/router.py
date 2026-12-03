from ..._base.router import build_setting_router
from ..bundle import GROCERY_BUNDLE
from .service import GrocerySettingService

router = build_setting_router(GROCERY_BUNDLE, service_cls=GrocerySettingService)
