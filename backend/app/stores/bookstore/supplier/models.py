from ..._base.models_factory import make_supplier_model, make_purchase_order_model

BookstoreSupplier = make_supplier_model("bookstore")
BookstorePurchaseOrder = make_purchase_order_model("bookstore")
__all__ = ["BookstoreSupplier", "BookstorePurchaseOrder"]
