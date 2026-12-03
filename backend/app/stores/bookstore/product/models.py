from ..._base.models_factory import make_product_model, make_product_batch_model

BookstoreProduct = make_product_model("bookstore")
BookstoreProductBatch = make_product_batch_model("bookstore")
__all__ = ["BookstoreProduct", "BookstoreProductBatch"]
