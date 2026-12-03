from ..._base.models_factory import make_bill_model, make_bill_item_model

PlasticBill = make_bill_model("plastic")
PlasticBillItem = make_bill_item_model("plastic")
__all__ = ["PlasticBill", "PlasticBillItem"]
