from ..._base.models_factory import make_expense_model
from ..bill.models import MedicalBill
from ..product.models import MedicalProduct

MedicalExpense = make_expense_model("medical")
__all__ = ["MedicalExpense", "MedicalBill", "MedicalProduct"]
