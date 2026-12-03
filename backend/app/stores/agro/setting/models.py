from ..._base.models_factory import make_setting_model, make_prefix_model, make_id_counter_model

AgroSetting = make_setting_model("agro")
AgroPrefix = make_prefix_model("agro")
AgroIdCounter = make_id_counter_model("agro")
__all__ = ["AgroSetting", "AgroPrefix", "AgroIdCounter"]
