from ..._base.router import build_product_router
from ..bundle import HANDLOOM_BUNDLE
from .service import HandloomProductService

router = build_product_router(HANDLOOM_BUNDLE, service_cls=HandloomProductService)
