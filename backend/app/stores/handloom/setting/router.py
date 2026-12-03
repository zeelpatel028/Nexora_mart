from ..._base.router import build_setting_router
from ..bundle import HANDLOOM_BUNDLE
from .service import HandloomSettingService

router = build_setting_router(HANDLOOM_BUNDLE, service_cls=HandloomSettingService)
