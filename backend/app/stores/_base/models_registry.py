"""Centralized SQLAlchemy model registration for FastAPI startup and Alembic migrations."""


def register_all_models() -> None:
    """Import every SQLAlchemy model module across auth, platform, base, legacy, and all stores."""
    # Auth models
    from app.auth.user_model import PasswordResetOtp, User  # noqa: F401
    from app.auth.refresh_token_model import RefreshToken  # noqa: F401
    from app.auth.store_user_model import StoreUser  # noqa: F401

    # Platform models
    from app.stores._platform.store_type_model import StoreType  # noqa: F401
    from app.stores._platform.store_setting_model import StoreSetting  # noqa: F401
    from app.stores._platform.store_prefix_model import StorePrefix  # noqa: F401
    from app.stores._platform.activity_model import ActivityLog, DailySalesAnalytics  # noqa: F401
    from app.stores._platform.store_model import (  # noqa: F401
        DocumentSequence,
        ShopCategory,
        Store,
        StoreAddress,
        StoreBankDetails,
        StoreBusinessDetails,
        StoreConfiguration,
        StoreInvoicePreference,
        StoreOwnerDetails,
    )

    # Shared store base models
    from app.stores._base.brand_model import Brand  # noqa: F401
    from app.stores._base.unit_model import Unit  # noqa: F401
    from app.stores._base.category_model import Category, ProductCategory  # noqa: F401
    from app.stores._base.catalog_master_models import (  # noqa: F401
        HsnCode,
        InventoryTransaction,
        ProductSubcategory,
        ProductUnitConversion,
        StockLocation,
        TaxRate,
        Warehouse,
    )

    # Legacy & cross-store models
    import app.stores._legacy.models  # noqa: F401

    # Grocery & Employee Management System models
    import app.stores.grocery.models  # noqa: F401

    # Store-specific legacy product extension models
    from app.stores.clothing.product.legacy_models import (  # noqa: F401
        ClothingProduct as LegacyClothingProduct,
        ClothingProductDetail,
        ClothingProductVariant,
    )
    from app.stores.medical.product.legacy_models import (  # noqa: F401
        MedicalProduct as LegacyMedicalProduct,
        MedicalProductDetail,
        MedicalProductBatch as LegacyMedicalProductBatch,
    )
    from app.stores.plastic.product.legacy_models import (  # noqa: F401
        PlasticProduct as LegacyPlasticProduct,
        PlasticProductDetail,
        PlasticProductVariant,
    )
    from app.stores.handloom.product.legacy_models import (  # noqa: F401
        HandloomProduct as LegacyHandloomProduct,
        HandloomProductDetail,
        HandloomProductVariant,
    )
    from app.stores.furniture.product.legacy_models import (  # noqa: F401
        FurnitureProduct as LegacyFurnitureProduct,
        FurnitureProductDetail,
        FurnitureProductVariant,
    )
    from app.stores.agro.product.legacy_models import (  # noqa: F401
        AgroCropDetail,
        AgroFertilizerDetail,
        AgroMedicineDetail,
        AgroProduct as LegacyAgroProduct,
        AgroSeedDetail,
    )

    # Standardized independent store-wise bundles (7 non-grocery stores)
    from app.stores.clothing.bundle import CLOTHING_BUNDLE  # noqa: F401
    from app.stores.agro.bundle import AGRO_BUNDLE  # noqa: F401
    from app.stores.plastic.bundle import PLASTIC_BUNDLE  # noqa: F401
    from app.stores.handloom.bundle import HANDLOOM_BUNDLE  # noqa: F401
    from app.stores.furniture.bundle import FURNITURE_BUNDLE  # noqa: F401
    from app.stores.bookstore.bundle import BOOKSTORE_BUNDLE  # noqa: F401
    from app.stores.medical.bundle import MEDICAL_BUNDLE  # noqa: F401
