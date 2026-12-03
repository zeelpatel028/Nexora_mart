from ..._base.models_factory import make_supplier_model, make_purchase_order_model

ClothingSupplier = make_supplier_model("clothing")
ClothingPurchaseOrder = make_purchase_order_model("clothing")
__all__ = ["ClothingSupplier", "ClothingPurchaseOrder"]
