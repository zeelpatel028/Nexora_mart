from typing import Dict, List, Optional, Any
from app.stores._base.strategy_base import BaseStoreTypeStrategy
from app.stores.grocery.core.grocery_strategy import GroceryStoreStrategy
from app.stores.clothing.strategy import ClothingStoreStrategy
from app.stores.medical.strategy import MedicalPharmacyStoreStrategy
from app.stores.bookstore.strategy import BookstoreStoreStrategy
from app.stores.plastic.strategy import PlasticStoreStrategy
from app.stores.handloom.strategy import HandloomStoreStrategy
from app.stores.furniture.strategy import FurnitureStoreStrategy
from app.stores.agro.strategy import AgroStoreStrategy


class StoreTypeRegistry:
    _strategies: Dict[str, BaseStoreTypeStrategy] = {}
    _default_strategy: BaseStoreTypeStrategy = GroceryStoreStrategy()

    @classmethod
    def register(cls, strategy: BaseStoreTypeStrategy):
        cls._strategies[strategy.code.lower()] = strategy

    @classmethod
    def get_strategy(cls, code_or_name: Optional[str]) -> BaseStoreTypeStrategy:
        if not code_or_name:
            return cls._default_strategy

        key = str(code_or_name).strip().lower()
        if key in cls._strategies:
            return cls._strategies[key]

        alias_map = {
            "pharmacy": "medical",
            "supermarket": "grocery",
            "grocery store": "grocery",
            "clothing store": "clothing",
            "medical / pharmacy store": "medical",
            "bookstore": "bookstore",
            "book store": "bookstore",
            "books": "bookstore",
            "stationery": "bookstore",
            "plastic store": "plastic",
            "handloom store": "handloom",
            "furniture store": "furniture",
            "agro store": "agro",
        }
        mapped_key = alias_map.get(key)
        if mapped_key and mapped_key in cls._strategies:
            return cls._strategies[mapped_key]

        for s_key, strategy in cls._strategies.items():
            if s_key in key or key in s_key or strategy.name.lower() in key:
                return strategy

        return cls._default_strategy

    @classmethod
    def get_strategy_for_store(cls, store: Any) -> BaseStoreTypeStrategy:
        if hasattr(store, "store_type_rel") and store.store_type_rel:
            return cls.get_strategy(store.store_type_rel.code)
        if hasattr(store, "shop_category") and store.shop_category:
            return cls.get_strategy(store.shop_category.code)
        if hasattr(store, "store_type") and store.store_type:
            return cls.get_strategy(store.store_type)
        return cls._default_strategy

    @classmethod
    def list_all_strategies(cls) -> List[BaseStoreTypeStrategy]:
        return [
            cls._strategies["grocery"],
            cls._strategies["clothing"],
            cls._strategies["agro"],
            cls._strategies["plastic"],
            cls._strategies["handloom"],
            cls._strategies["furniture"],
            cls._strategies["bookstore"],
            cls._strategies["medical"],
        ]


StoreTypeRegistry.register(GroceryStoreStrategy())
StoreTypeRegistry.register(ClothingStoreStrategy())
StoreTypeRegistry.register(AgroStoreStrategy())
StoreTypeRegistry.register(PlasticStoreStrategy())
StoreTypeRegistry.register(HandloomStoreStrategy())
StoreTypeRegistry.register(FurnitureStoreStrategy())
StoreTypeRegistry.register(BookstoreStoreStrategy())
StoreTypeRegistry.register(MedicalPharmacyStoreStrategy())
