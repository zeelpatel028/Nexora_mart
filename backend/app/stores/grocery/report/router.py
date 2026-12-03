from ..._base.router import build_report_router
from ..bundle import GROCERY_BUNDLE
from .service import GroceryReportService

router = build_report_router(GROCERY_BUNDLE, service_cls=GroceryReportService)
