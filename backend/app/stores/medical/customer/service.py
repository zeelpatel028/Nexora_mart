from ..._base.service import StoreModuleService
from ..bundle import MEDICAL_BUNDLE


class MedicalCustomerService(StoreModuleService):
    BUNDLE = MEDICAL_BUNDLE
