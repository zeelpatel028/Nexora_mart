from ..._base.router import build_bill_router
from ..bundle import MEDICAL_BUNDLE
from .service import MedicalBillService

router = build_bill_router(MEDICAL_BUNDLE, service_cls=MedicalBillService)
