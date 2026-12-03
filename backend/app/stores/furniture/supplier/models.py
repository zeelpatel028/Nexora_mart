from ..._base.models_factory import make_supplier_model, make_purchase_order_model

FurnitureSupplier = make_supplier_model("furniture")
FurniturePurchaseOrder = make_purchase_order_model("furniture")
__all__ = ["FurnitureSupplier", "FurniturePurchaseOrder"]
