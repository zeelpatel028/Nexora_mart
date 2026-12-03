from ..._base.models_factory import make_setting_model, make_prefix_model, make_id_counter_model

FurnitureSetting = make_setting_model("furniture")
FurniturePrefix = make_prefix_model("furniture")
FurnitureIdCounter = make_id_counter_model("furniture")
__all__ = ["FurnitureSetting", "FurniturePrefix", "FurnitureIdCounter"]
