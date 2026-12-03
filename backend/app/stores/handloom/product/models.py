from ..._base.models_factory import make_product_model, make_product_batch_model

HandloomProduct = make_product_model("handloom")
HandloomProductBatch = make_product_batch_model("handloom")
__all__ = ["HandloomProduct", "HandloomProductBatch"]
