from ..._base.router import build_setting_router
from ..bundle import AGRO_BUNDLE
from .service import AgroSettingService

router = build_setting_router(AGRO_BUNDLE, service_cls=AgroSettingService)
