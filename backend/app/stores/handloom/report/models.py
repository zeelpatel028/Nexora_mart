from ..._base.models_factory import make_expense_model
from ..bill.models import HandloomBill
from ..product.models import HandloomProduct

HandloomExpense = make_expense_model("handloom")
__all__ = ["HandloomExpense", "HandloomBill", "HandloomProduct"]
