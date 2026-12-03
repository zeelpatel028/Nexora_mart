from ..._base.models_factory import make_product_model, make_product_batch_model

ClothingProduct = make_product_model("clothing")
ClothingProductBatch = make_product_batch_model("clothing")
__all__ = ["ClothingProduct", "ClothingProductBatch"]
