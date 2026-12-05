"""
Grocery Store Permissions & Access Control Helpers.
Integrates with shared Tulsi Mart RBAC permissions while isolating grocery-specific constants.
"""
from app.common.permissions import (
    PERMISSION_MODULES,
    PERMISSION_ACTIONS,
    get_store_type_code,
    require_owner,
    require_store_type,
    require_permission,
)

GROCERY_STORE_CODE = "grocery"


def require_grocery_owner():
    """FastAPI dependency ensuring caller is an owner of the active store."""
    return require_owner()


def require_grocery_store():
    """FastAPI dependency ensuring the active store belongs to canonical type 'grocery'."""
    return require_store_type(GROCERY_STORE_CODE)


def require_grocery_permission(module: str, action: str = "view"):
    """FastAPI dependency enforcing store-level RBAC permission checks for Grocery routes."""
    return require_permission(module, action)


__all__ = [
    "GROCERY_STORE_CODE",
    "PERMISSION_MODULES",
    "PERMISSION_ACTIONS",
    "get_store_type_code",
    "require_owner",
    "require_store_type",
    "require_permission",
    "require_grocery_owner",
    "require_grocery_store",
    "require_grocery_permission",
]
