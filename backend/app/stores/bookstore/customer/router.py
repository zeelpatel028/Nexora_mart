from ..._base.router import build_customer_router
from ..bundle import BOOKSTORE_BUNDLE
from .service import BookstoreCustomerService

router = build_customer_router(BOOKSTORE_BUNDLE, service_cls=BookstoreCustomerService)
