from ..._base.models_factory import make_bill_model, make_bill_item_model

ClothingBill = make_bill_model("clothing")
ClothingBillItem = make_bill_item_model("clothing")
__all__ = ["ClothingBill", "ClothingBillItem"]
