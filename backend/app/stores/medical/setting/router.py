from ..._base.router import build_setting_router
from ..bundle import MEDICAL_BUNDLE
from .service import MedicalSettingService

router = build_setting_router(MEDICAL_BUNDLE, service_cls=MedicalSettingService)
