from typing import TYPE_CHECKING, Optional, Tuple
from fastapi import Depends, HTTPException, status

if TYPE_CHECKING:
    from ..models.user import User
    from ..models.store import Store

CANONICAL_STORES: Tuple[str, ...] = (
    "grocery",
    "clothing",
    "agro",
    "plastic",
    "handloom",
    "furniture",
    "bookstore",
    "medical",
)


def resolve_canonical_store_type(raw: Optional[str]) -> str:
    """Normalize any store_type / shop_category string into one of the 8 canonical store keys."""
    if not raw:
        return "grocery"
    cleaned = str(raw).strip().lower()
    if cleaned in CANONICAL_STORES:
        return cleaned
    if "cloth" in cleaned or "garment" in cleaned or "apparel" in cleaned or "fashion" in cleaned or "footwear" in cleaned:
        return "clothing"
    if "medic" in cleaned or "pharm" in cleaned or "chemist" in cleaned:
        return "medical"
    if "book" in cleaned or "stationer" in cleaned or "publish" in cleaned:
        return "bookstore"
    if "plast" in cleaned:
        return "plastic"
    if "handloom" in cleaned or "saree" in cleaned or "weave" in cleaned:
        return "handloom"
    if "furnit" in cleaned or "wood" in cleaned:
        return "furniture"
    if "agro" in cleaned or "fertiliz" in cleaned or "seed" in cleaned or "farm" in cleaned:
        return "agro"
    return "grocery"


def get_store_type_code(store: Optional["Store"]) -> str:
    if not store:
        return "grocery"
    if getattr(store, "store_type_rel", None) and store.store_type_rel.code:
        return resolve_canonical_store_type(store.store_type_rel.code)
    if getattr(store, "shop_category", None) and store.shop_category.code:
        return resolve_canonical_store_type(store.shop_category.code)
    if getattr(store, "store_type", None):
        return resolve_canonical_store_type(store.store_type)
    return "grocery"


def check_store_access(user: "User", store: Optional["Store"]) -> bool:
    """Enforce strict tenant data isolation."""
    if not store:
        raise HTTPException(
            status_code=status.HTTP_404_NOT_FOUND,
            detail="Store not found.",
        )
    if store.user_id != user.id:
        raise HTTPException(
            status_code=status.HTTP_403_FORBIDDEN,
            detail="Access forbidden: You do not have permission to access or modify this store's records.",
        )
    return True


def require_store_type(expected_store_type: str):
    """
    FastAPI dependency factory ensuring the authenticated user's store
    matches `expected_store_type`. Prevents cross-store route tampering.
    """
    from ..auth.dependencies import get_current_store

    expected = resolve_canonical_store_type(expected_store_type)

    def _dependency(store: "Store" = Depends(get_current_store)) -> "Store":
        actual = get_store_type_code(store)
        if actual != expected:
            raise HTTPException(
                status_code=status.HTTP_403_FORBIDDEN,
                detail=f"Access forbidden: This endpoint belongs to '{expected}' stores, not '{actual}'.",
            )
        return store

    return _dependency
