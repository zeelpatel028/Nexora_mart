from ..._base.models_factory import make_bill_model, make_bill_item_model

HandloomBill = make_bill_model("handloom")
HandloomBillItem = make_bill_item_model("handloom")
__all__ = ["HandloomBill", "HandloomBillItem"]
