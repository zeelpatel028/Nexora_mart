from ..._base.models_factory import make_expense_model
from ..bill.models import AgroBill
from ..product.models import AgroProduct

AgroExpense = make_expense_model("agro")
__all__ = ["AgroExpense", "AgroBill", "AgroProduct"]
