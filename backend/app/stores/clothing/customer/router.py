from ..._base.router import build_customer_router
from ..bundle import CLOTHING_BUNDLE
from .service import ClothingCustomerService

router = build_customer_router(CLOTHING_BUNDLE, service_cls=ClothingCustomerService)
