from ..._base.models_factory import make_bill_model, make_bill_item_model

MedicalBill = make_bill_model("medical")
MedicalBillItem = make_bill_item_model("medical")
__all__ = ["MedicalBill", "MedicalBillItem"]
