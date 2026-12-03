from ..._base.router import build_home_router
from ..bundle import AGRO_BUNDLE
from .service import AgroHomeService

router = build_home_router(AGRO_BUNDLE, service_cls=AgroHomeService)
