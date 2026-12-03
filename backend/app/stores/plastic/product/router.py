from ..._base.router import build_product_router
from ..bundle import PLASTIC_BUNDLE
from .service import PlasticProductService

router = build_product_router(PLASTIC_BUNDLE, service_cls=PlasticProductService)
