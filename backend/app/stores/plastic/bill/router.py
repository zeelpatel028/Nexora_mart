from ..._base.router import build_bill_router
from ..bundle import PLASTIC_BUNDLE
from .service import PlasticBillService

router = build_bill_router(PLASTIC_BUNDLE, service_cls=PlasticBillService)
