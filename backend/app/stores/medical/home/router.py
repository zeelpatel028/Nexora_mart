from ..._base.router import build_home_router
from ..bundle import MEDICAL_BUNDLE
from .service import MedicalHomeService

router = build_home_router(MEDICAL_BUNDLE, service_cls=MedicalHomeService)
