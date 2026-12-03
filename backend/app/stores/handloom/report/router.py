from ..._base.router import build_report_router
from ..bundle import HANDLOOM_BUNDLE
from .service import HandloomReportService

router = build_report_router(HANDLOOM_BUNDLE, service_cls=HandloomReportService)
