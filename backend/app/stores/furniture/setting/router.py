from ..._base.router import build_setting_router
from ..bundle import FURNITURE_BUNDLE
from .service import FurnitureSettingService

router = build_setting_router(FURNITURE_BUNDLE, service_cls=FurnitureSettingService)
