from ..._base.models_factory import make_setting_model, make_prefix_model, make_id_counter_model

ClothingSetting = make_setting_model("clothing")
ClothingPrefix = make_prefix_model("clothing")
ClothingIdCounter = make_id_counter_model("clothing")
__all__ = ["ClothingSetting", "ClothingPrefix", "ClothingIdCounter"]
