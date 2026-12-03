from ..._base.router import build_supplier_router
from ..bundle import HANDLOOM_BUNDLE
from .service import HandloomSupplierService

router = build_supplier_router(HANDLOOM_BUNDLE, service_cls=HandloomSupplierService)
