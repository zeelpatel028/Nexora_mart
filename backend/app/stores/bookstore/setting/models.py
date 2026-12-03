from ..._base.models_factory import make_setting_model, make_prefix_model, make_id_counter_model

BookstoreSetting = make_setting_model("bookstore")
BookstorePrefix = make_prefix_model("bookstore")
BookstoreIdCounter = make_id_counter_model("bookstore")
__all__ = ["BookstoreSetting", "BookstorePrefix", "BookstoreIdCounter"]
