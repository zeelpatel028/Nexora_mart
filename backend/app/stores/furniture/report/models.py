from ..._base.models_factory import make_expense_model
from ..bill.models import FurnitureBill
from ..product.models import FurnitureProduct

FurnitureExpense = make_expense_model("furniture")
__all__ = ["FurnitureExpense", "FurnitureBill", "FurnitureProduct"]
