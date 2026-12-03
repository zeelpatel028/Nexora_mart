from ..._base.router import build_customer_router
from ..bundle import PLASTIC_BUNDLE
from .service import PlasticCustomerService

router = build_customer_router(PLASTIC_BUNDLE, service_cls=PlasticCustomerService)
