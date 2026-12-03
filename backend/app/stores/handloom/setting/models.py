from ..._base.models_factory import make_setting_model, make_prefix_model, make_id_counter_model

HandloomSetting = make_setting_model("handloom")
HandloomPrefix = make_prefix_model("handloom")
HandloomIdCounter = make_id_counter_model("handloom")
__all__ = ["HandloomSetting", "HandloomPrefix", "HandloomIdCounter"]
