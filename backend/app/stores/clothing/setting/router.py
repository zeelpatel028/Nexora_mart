from ..._base.router import build_setting_router
from ..bundle import CLOTHING_BUNDLE
from .service import ClothingSettingService

router = build_setting_router(CLOTHING_BUNDLE, service_cls=ClothingSettingService)
