from ..._base.router import build_supplier_router
from ..bundle import AGRO_BUNDLE
from .service import AgroSupplierService

router = build_supplier_router(AGRO_BUNDLE, service_cls=AgroSupplierService)
