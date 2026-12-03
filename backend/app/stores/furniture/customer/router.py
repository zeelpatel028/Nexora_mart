from ..._base.router import build_customer_router
from ..bundle import FURNITURE_BUNDLE
from .service import FurnitureCustomerService

router = build_customer_router(FURNITURE_BUNDLE, service_cls=FurnitureCustomerService)
