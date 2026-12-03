from ..._base.router import build_bill_router
from ..bundle import HANDLOOM_BUNDLE
from .service import HandloomBillService

router = build_bill_router(HANDLOOM_BUNDLE, service_cls=HandloomBillService)
