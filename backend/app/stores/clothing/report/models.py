from ..._base.models_factory import make_expense_model
from ..bill.models import ClothingBill
from ..product.models import ClothingProduct

ClothingExpense = make_expense_model("clothing")
__all__ = ["ClothingExpense", "ClothingBill", "ClothingProduct"]
