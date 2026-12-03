from ..._base.router import build_report_router
from ..bundle import CLOTHING_BUNDLE
from .service import ClothingReportService

router = build_report_router(CLOTHING_BUNDLE, service_cls=ClothingReportService)
