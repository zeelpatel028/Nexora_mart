from ..._base.router import build_supplier_router
from ..bundle import MEDICAL_BUNDLE
from .service import MedicalSupplierService

router = build_supplier_router(MEDICAL_BUNDLE, service_cls=MedicalSupplierService)
