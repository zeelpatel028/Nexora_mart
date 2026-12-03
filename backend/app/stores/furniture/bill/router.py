from ..._base.router import build_bill_router
from ..bundle import FURNITURE_BUNDLE
from .service import FurnitureBillService

router = build_bill_router(FURNITURE_BUNDLE, service_cls=FurnitureBillService)
