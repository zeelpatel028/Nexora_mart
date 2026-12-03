from ..._base.router import build_supplier_router
from ..bundle import CLOTHING_BUNDLE
from .service import ClothingSupplierService

router = build_supplier_router(CLOTHING_BUNDLE, service_cls=ClothingSupplierService)
