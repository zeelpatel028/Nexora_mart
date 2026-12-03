from ..._base.router import build_home_router
from ..bundle import PLASTIC_BUNDLE
from .service import PlasticHomeService

router = build_home_router(PLASTIC_BUNDLE, service_cls=PlasticHomeService)
