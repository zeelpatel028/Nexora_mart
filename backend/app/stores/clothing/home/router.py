from ..._base.router import build_home_router
from ..bundle import CLOTHING_BUNDLE
from .service import ClothingHomeService

router = build_home_router(CLOTHING_BUNDLE, service_cls=ClothingHomeService)
