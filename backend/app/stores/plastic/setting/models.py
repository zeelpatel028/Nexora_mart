from ..._base.models_factory import make_setting_model, make_prefix_model, make_id_counter_model

PlasticSetting = make_setting_model("plastic")
PlasticPrefix = make_prefix_model("plastic")
PlasticIdCounter = make_id_counter_model("plastic")
__all__ = ["PlasticSetting", "PlasticPrefix", "PlasticIdCounter"]
