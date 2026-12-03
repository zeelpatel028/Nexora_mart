from ..._base.router import build_bill_router
from ..bundle import AGRO_BUNDLE
from .service import AgroBillService

router = build_bill_router(AGRO_BUNDLE, service_cls=AgroBillService)
