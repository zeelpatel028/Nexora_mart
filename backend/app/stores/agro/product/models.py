from ..._base.models_factory import make_product_model, make_product_batch_model

AgroProduct = make_product_model("agro")
AgroProductBatch = make_product_batch_model("agro")
__all__ = ["AgroProduct", "AgroProductBatch"]
