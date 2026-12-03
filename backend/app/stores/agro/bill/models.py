from ..._base.models_factory import make_bill_model, make_bill_item_model

AgroBill = make_bill_model("agro")
AgroBillItem = make_bill_item_model("agro")
__all__ = ["AgroBill", "AgroBillItem"]
