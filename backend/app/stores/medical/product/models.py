from ..._base.models_factory import make_product_model, make_product_batch_model

MedicalProduct = make_product_model("medical")
MedicalProductBatch = make_product_batch_model("medical")
__all__ = ["MedicalProduct", "MedicalProductBatch"]
