from ..._base.router import build_product_router
from ..bundle import MEDICAL_BUNDLE
from .service import MedicalProductService

router = build_product_router(MEDICAL_BUNDLE, service_cls=MedicalProductService)
