from ..._base.router import build_customer_router
from ..bundle import HANDLOOM_BUNDLE
from .service import HandloomCustomerService

router = build_customer_router(HANDLOOM_BUNDLE, service_cls=HandloomCustomerService)
