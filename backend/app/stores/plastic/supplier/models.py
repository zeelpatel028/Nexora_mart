from ..._base.models_factory import make_supplier_model, make_purchase_order_model

PlasticSupplier = make_supplier_model("plastic")
PlasticPurchaseOrder = make_purchase_order_model("plastic")
__all__ = ["PlasticSupplier", "PlasticPurchaseOrder"]
