from ..._base.router import build_customer_router
from ..bundle import AGRO_BUNDLE
from .service import AgroCustomerService

router = build_customer_router(AGRO_BUNDLE, service_cls=AgroCustomerService)
