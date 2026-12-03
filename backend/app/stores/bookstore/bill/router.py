from ..._base.router import build_bill_router
from ..bundle import BOOKSTORE_BUNDLE
from .service import BookstoreBillService

router = build_bill_router(BOOKSTORE_BUNDLE, service_cls=BookstoreBillService)
