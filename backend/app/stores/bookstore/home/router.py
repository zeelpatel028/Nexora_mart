from ..._base.router import build_home_router
from ..bundle import BOOKSTORE_BUNDLE
from .service import BookstoreHomeService

router = build_home_router(BOOKSTORE_BUNDLE, service_cls=BookstoreHomeService)
