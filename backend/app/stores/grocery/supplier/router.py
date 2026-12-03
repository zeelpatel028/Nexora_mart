from ..._base.router import build_supplier_router
from ..bundle import GROCERY_BUNDLE
from .service import GrocerySupplierService

router = build_supplier_router(GROCERY_BUNDLE, service_cls=GrocerySupplierService)
