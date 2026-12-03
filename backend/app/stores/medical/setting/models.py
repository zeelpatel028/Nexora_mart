from ..._base.models_factory import make_setting_model, make_prefix_model, make_id_counter_model

MedicalSetting = make_setting_model("medical")
MedicalPrefix = make_prefix_model("medical")
MedicalIdCounter = make_id_counter_model("medical")
__all__ = ["MedicalSetting", "MedicalPrefix", "MedicalIdCounter"]
