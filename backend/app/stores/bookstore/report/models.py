from ..._base.models_factory import make_expense_model
from ..bill.models import BookstoreBill
from ..product.models import BookstoreProduct

BookstoreExpense = make_expense_model("bookstore")
__all__ = ["BookstoreExpense", "BookstoreBill", "BookstoreProduct"]
