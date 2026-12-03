from ..._base.models_factory import make_product_model, make_product_batch_model

FurnitureProduct = make_product_model("furniture")
FurnitureProductBatch = make_product_batch_model("furniture")
__all__ = ["FurnitureProduct", "FurnitureProductBatch"]
