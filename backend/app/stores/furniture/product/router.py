from ..._base.router import build_product_router
from ..bundle import FURNITURE_BUNDLE
from .service import FurnitureProductService

router = build_product_router(FURNITURE_BUNDLE, service_cls=FurnitureProductService)
