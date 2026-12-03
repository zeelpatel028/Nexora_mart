from ..._base.router import build_report_router
from ..bundle import PLASTIC_BUNDLE
from .service import PlasticReportService

router = build_report_router(PLASTIC_BUNDLE, service_cls=PlasticReportService)
