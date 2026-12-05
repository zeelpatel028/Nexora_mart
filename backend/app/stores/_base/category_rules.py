from typing import Dict, Any, List, Optional
from pydantic import BaseModel

class ValidationResult(BaseModel):
    is_valid: bool
    errors: List[str] = []
    warnings: List[str] = []

class BaseCategoryRule:
    """
    Base class for category-specific business rules.
    Default implementation provides common validation and behavior.
    """
    code: str = "default"
    name: str = "Standard Category"

    def validate_product_data(self, product_data: Dict[str, Any], attributes: Dict[str, Any]) -> ValidationResult:
        """
        Validates product attributes against category rules before save/update.
        """
        return ValidationResult(is_valid=True)

    def validate_sale_item(self, item_data: Dict[str, Any], product: Any, inventory: Any) -> ValidationResult:
        """
        Validates a sale line item (e.g. batch availability, expiry check, weight billing).
        """
        return ValidationResult(is_valid=True)

    def get_inventory_alert_type(self, product: Any, inventory: Any) -> Optional[str]:
        """
        Returns alert type if product requires attention (e.g. 'EXPIRED', 'EXPIRING_SOON', 'LOW_STOCK').
        """
        return None



from typing import Dict
from ..grocery.core.grocery_rules import GroceryRules, VegetableFruitRules
from ..clothing.product.rules import ClothingRules, FootwearRules
from ..medical.product.rules import MedicalRules


class CategoryRuleRegistry:
    _rules: Dict[str, BaseCategoryRule] = {}
    _default_rule = BaseCategoryRule()

    @classmethod
    def register(cls, rule: BaseCategoryRule):
        cls._rules[rule.code] = rule

    @classmethod
    def get_rule_for_category(cls, category_code: str) -> BaseCategoryRule:
        return cls._rules.get(category_code.lower(), cls._default_rule)


CategoryRuleRegistry.register(MedicalRules())
CategoryRuleRegistry.register(ClothingRules())
CategoryRuleRegistry.register(FootwearRules())
CategoryRuleRegistry.register(GroceryRules())
CategoryRuleRegistry.register(VegetableFruitRules())
