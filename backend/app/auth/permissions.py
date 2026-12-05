from typing import TYPE_CHECKING, Dict, Optional, Tuple
from fastapi import Depends, HTTPException, Request, status
from fastapi.security import HTTPAuthorizationCredentials, HTTPBearer

if TYPE_CHECKING:
    from app.auth.user_model import User
    from app.stores._platform.store_model import Store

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

PERMISSION_MODULES: Tuple[str, ...] = (
    "dashboard",
    "billing",
    "products",
    "customers",
    "suppliers",
    "reports",
    "expenses",
    "settings",
)

PERMISSION_ACTIONS: Tuple[str, ...] = ("view", "add", "update", "delete")


def empty_permissions_map() -> Dict[str, Dict[str, bool]]:
    return {
        mod: {"view": False, "add": False, "update": False, "delete": False}
        for mod in PERMISSION_MODULES
    }


def full_permissions_map() -> Dict[str, Dict[str, bool]]:
    return {
        mod: {"view": True, "add": True, "update": True, "delete": True}
        for mod in PERMISSION_MODULES
    }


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
    from .dependencies import get_fast_store

    expected = resolve_canonical_store_type(expected_store_type)

    def _dependency(store: "Store" = Depends(get_fast_store)) -> "Store":
        actual = get_store_type_code(store)
        if actual != expected:
            raise HTTPException(
                status_code=status.HTTP_403_FORBIDDEN,
                detail=f"Access forbidden: This endpoint belongs to '{expected}' stores, not '{actual}'.",
            )
        return store

    return _dependency


def require_permission(module: str, action: str = "view"):
    """
    FastAPI dependency factory enforcing module-level (view/add/update/delete)
    permissions for employees while allowing store owners full access.
    """
    from .dependencies import get_fast_store_context

    mod_key = str(module).strip().lower()
    act_key = str(action).strip().lower()

    def _perm_dep(ctx=Depends(get_fast_store_context)):
        ctx.require_module_permission(mod_key, act_key)
        return ctx

    return _perm_dep


def require_owner():
    """FastAPI dependency restricting endpoint access strictly to store owners."""
    from .dependencies import get_fast_store_context

    def _owner_dep(ctx=Depends(get_fast_store_context)):
        if not ctx.is_owner:
            raise HTTPException(
                status_code=status.HTTP_403_FORBIDDEN,
                detail="Access forbidden: This action is restricted to the store owner.",
            )
        return ctx

    return _owner_dep


_rbac_bearer = HTTPBearer(auto_error=False)


def _resolve_route_permission(method: str, raw_path: str) -> Optional[Tuple[str, str]]:
    """
    Map (HTTP method, request path) to ('OWNER_ONLY', '') or (module, action),
    or None if the endpoint is open/exempt for any authenticated store member.
    """
    path = (raw_path or "").strip().lower()
    for pfx in ("/api/v1", "/api"):
        if path.startswith(pfx + "/") or path == pfx:
            path = path[len(pfx):] or "/"
            break

    # Strip canonical store-type prefix if present (e.g. /grocery/..., /clothing/...)
    parts = [p for p in path.split("/") if p]
    if parts and parts[0] in CANONICAL_STORES:
        parts = parts[1:]
    subpath = "/" + "/".join(parts)

    m = method.upper()
    action = "view"
    if m == "POST":
        action = "add"
    elif m in ("PUT", "PATCH"):
        action = "update"
    elif m == "DELETE":
        action = "delete"

    # Exempt / auth / self-service / read-only store lookup endpoints
    if (
        subpath.startswith("/auth")
        or subpath.startswith("/store-types")
        or subpath.startswith("/employees")
        or subpath.startswith("/employee-portal")
        or subpath in ("/", "/health")
    ):
        return None

    if m in ("GET", "HEAD") and (
        subpath in ("/stores", "/stores/my-store", "/stores/current", "/account", "/settings/invoice-template")
        or subpath.startswith("/units")
        or subpath.startswith("/product-units")
        or subpath.startswith("/lookup")
    ):
        return None

    # Strictly Owner-Only routes
    if (
        subpath.startswith("/backup")
        or subpath.startswith("/settings/backup")
        or subpath.startswith("/settings/restore")
        or subpath.startswith("/dashboard/seed-demo")
    ):
        return ("OWNER_ONLY", "")

    if subpath.startswith("/stores") and subpath not in ("/stores/info", "/stores/account-details"):
        if m != "GET":
            return ("OWNER_ONLY", "")
        return None

    if subpath in ("/stores/info", "/stores/account-details"):
        return ("OWNER_ONLY", "") if m != "GET" else ("settings", "view")

    if subpath.startswith("/account") and m != "GET":
        return ("OWNER_ONLY", "")

    # Dashboard / Home
    if (
        subpath.startswith("/home")
        or subpath == "/dashboard/overview"
        or subpath in ("/reports/dashboard-summary", "/reports/analytics-overview")
    ):
        return ("dashboard", "view")

    # Reports & Analytics
    if (
        subpath.startswith("/report")
        or subpath.startswith("/dashboard/reports")
        or subpath.startswith("/analytics")
    ):
        return ("reports", "view")

    # Billing / Sales / Invoices / Returns / Cart
    if (
        subpath.startswith("/bill")
        or subpath.startswith("/sale")
        or subpath.startswith("/return")
        or subpath.startswith("/cart")
        or subpath.startswith("/wishlist")
    ):
        return ("billing", action)

    # Suppliers & Purchase Orders
    if (
        subpath.startswith("/supplier")
        or subpath.startswith("/purchase")
        or subpath.startswith("/order")
    ):
        if m == "POST" and ("/receive" in subpath or "/pay" in subpath):
            return ("suppliers", "update")
        return ("suppliers", action)

    # Customers & Khata
    if subpath.startswith("/customer") or subpath.startswith("/debit-customer"):
        if m == "POST" and ("/pay" in subpath or "/payment" in subpath):
            return ("customers", "update")
        return ("customers", action)

    # Products, Stock, Categories, Brands
    if (
        subpath.startswith("/product")
        or subpath.startswith("/inventory")
        or subpath.startswith("/categor")
        or subpath.startswith("/brand")
        or subpath.startswith("/unit-conversion")
        or subpath.startswith("/warehouse")
        or subpath.startswith("/tax-rate")
        or subpath.startswith("/hsn-code")
    ):
        if m == "POST" and ("/stock" in subpath or subpath.startswith("/inventory")):
            return ("products", "update")
        return ("products", action)

    # Expenses & Finance Payments
    if subpath.startswith("/expense") or subpath.startswith("/payment"):
        return ("expenses", action)

    # Settings & Prefixes
    if subpath.startswith("/setting") or subpath.startswith("/prefix"):
        return ("settings", action)

    return None
