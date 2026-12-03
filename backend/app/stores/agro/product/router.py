from ..._base.router import build_product_router
from ..bundle import AGRO_BUNDLE
from .service import AgroProductService

router = build_product_router(AGRO_BUNDLE, service_cls=AgroProductService)
