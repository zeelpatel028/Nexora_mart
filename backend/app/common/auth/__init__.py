"""Shared authentication and store-context dependencies."""
from ...routes.auth_routes import router as auth_router
from ...dependencies.auth import get_current_user
from ...dependencies.store_access import (
    get_current_store,
    get_current_store_context,
    verify_store_access,
    require_store_type,
    canonicalize_store_type,
    StoreContext,
)

__all__ = [
    "auth_router",
    "get_current_user",
    "get_current_store",
    "get_current_store_context",
    "verify_store_access",
    "require_store_type",
    "canonicalize_store_type",
    "StoreContext",
]
