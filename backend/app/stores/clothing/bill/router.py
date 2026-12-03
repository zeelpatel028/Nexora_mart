from ..._base.router import build_bill_router
from ..bundle import CLOTHING_BUNDLE
from .service import ClothingBillService

router = build_bill_router(CLOTHING_BUNDLE, service_cls=ClothingBillService)
