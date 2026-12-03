from ..._base.router import build_product_router
from ..bundle import CLOTHING_BUNDLE
from .service import ClothingProductService

router = build_product_router(CLOTHING_BUNDLE, service_cls=ClothingProductService)
