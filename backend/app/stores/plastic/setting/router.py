from ..._base.router import build_setting_router
from ..bundle import PLASTIC_BUNDLE
from .service import PlasticSettingService

router = build_setting_router(PLASTIC_BUNDLE, service_cls=PlasticSettingService)
