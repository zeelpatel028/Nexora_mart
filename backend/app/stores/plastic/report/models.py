from ..._base.models_factory import make_expense_model
from ..bill.models import PlasticBill
from ..product.models import PlasticProduct

PlasticExpense = make_expense_model("plastic")
__all__ = ["PlasticExpense", "PlasticBill", "PlasticProduct"]
