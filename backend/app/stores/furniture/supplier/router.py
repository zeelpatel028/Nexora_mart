from ..._base.router import build_supplier_router
from ..bundle import FURNITURE_BUNDLE
from .service import FurnitureSupplierService

router = build_supplier_router(FURNITURE_BUNDLE, service_cls=FurnitureSupplierService)
