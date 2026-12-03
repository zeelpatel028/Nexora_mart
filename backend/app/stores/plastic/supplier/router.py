from ..._base.router import build_supplier_router
from ..bundle import PLASTIC_BUNDLE
from .service import PlasticSupplierService

router = build_supplier_router(PLASTIC_BUNDLE, service_cls=PlasticSupplierService)
