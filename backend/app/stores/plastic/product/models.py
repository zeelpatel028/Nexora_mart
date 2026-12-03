from ..._base.models_factory import make_product_model, make_product_batch_model

PlasticProduct = make_product_model("plastic")
PlasticProductBatch = make_product_batch_model("plastic")
__all__ = ["PlasticProduct", "PlasticProductBatch"]
