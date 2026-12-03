from ..._base.router import build_home_router
from ..bundle import FURNITURE_BUNDLE
from .service import FurnitureHomeService

router = build_home_router(FURNITURE_BUNDLE, service_cls=FurnitureHomeService)
