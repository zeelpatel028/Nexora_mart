from ..._base.router import build_home_router
from ..bundle import HANDLOOM_BUNDLE
from .service import HandloomHomeService

router = build_home_router(HANDLOOM_BUNDLE, service_cls=HandloomHomeService)
