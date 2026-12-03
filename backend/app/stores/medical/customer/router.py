from ..._base.router import build_customer_router
from ..bundle import MEDICAL_BUNDLE
from .service import MedicalCustomerService

router = build_customer_router(MEDICAL_BUNDLE, service_cls=MedicalCustomerService)
