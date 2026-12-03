from ..._base.router import build_report_router
from ..bundle import AGRO_BUNDLE
from .service import AgroReportService

router = build_report_router(AGRO_BUNDLE, service_cls=AgroReportService)
