from ..._base.models_factory import make_supplier_model, make_purchase_order_model

MedicalSupplier = make_supplier_model("medical")
MedicalPurchaseOrder = make_purchase_order_model("medical")
__all__ = ["MedicalSupplier", "MedicalPurchaseOrder"]
