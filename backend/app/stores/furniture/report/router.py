from ..._base.router import build_report_router
from ..bundle import FURNITURE_BUNDLE
from .service import FurnitureReportService

router = build_report_router(FURNITURE_BUNDLE, service_cls=FurnitureReportService)
