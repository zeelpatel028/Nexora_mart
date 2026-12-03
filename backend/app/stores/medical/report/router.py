from ..._base.router import build_report_router
from ..bundle import MEDICAL_BUNDLE
from .service import MedicalReportService

router = build_report_router(MEDICAL_BUNDLE, service_cls=MedicalReportService)
