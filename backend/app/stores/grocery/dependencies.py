"""
Grocery Store FastAPI Dependencies.
Centralizes DB session, authenticated user/store resolution, and Grocery store access dependencies.
"""
from app.stores._platform.database import get_db
from app.auth.dependencies import (
    get_current_user,
    get_current_store,
    get_current_store_context,
    StoreContext,
)
from .core.grocery_permissions import (
    require_grocery_owner,
    require_grocery_permission,
)

__all__ = [
    "get_db",
    "get_current_user",
    "get_current_store",
    "get_current_store_context",
    "StoreContext",
    "require_grocery_owner",
    "require_grocery_permission",
]
