from ..._base.models_factory import make_bill_model, make_bill_item_model

BookstoreBill = make_bill_model("bookstore")
BookstoreBillItem = make_bill_item_model("bookstore")
__all__ = ["BookstoreBill", "BookstoreBillItem"]
