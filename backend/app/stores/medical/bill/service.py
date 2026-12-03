from ..._base.service import StoreModuleService
from ..bundle import MEDICAL_BUNDLE


class MedicalBillService(StoreModuleService):
    BUNDLE = MEDICAL_BUNDLE
