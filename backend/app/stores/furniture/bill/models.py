from ..._base.models_factory import make_bill_model, make_bill_item_model

FurnitureBill = make_bill_model("furniture")
FurnitureBillItem = make_bill_item_model("furniture")
__all__ = ["FurnitureBill", "FurnitureBillItem"]
