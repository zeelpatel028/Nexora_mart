from ..._base.router import build_report_router
from ..bundle import BOOKSTORE_BUNDLE
from .service import BookstoreReportService

router = build_report_router(BOOKSTORE_BUNDLE, service_cls=BookstoreReportService)
