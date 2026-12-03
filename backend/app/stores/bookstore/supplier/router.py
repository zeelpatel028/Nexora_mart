from ..._base.router import build_supplier_router
from ..bundle import BOOKSTORE_BUNDLE
from .service import BookstoreSupplierService

router = build_supplier_router(BOOKSTORE_BUNDLE, service_cls=BookstoreSupplierService)
