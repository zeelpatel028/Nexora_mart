from ..._base.router import build_product_router
from ..bundle import BOOKSTORE_BUNDLE
from .service import BookstoreProductService

router = build_product_router(BOOKSTORE_BUNDLE, service_cls=BookstoreProductService)
