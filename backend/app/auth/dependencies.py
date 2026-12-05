"""Authentication, JWT Bearer, and Store Ownership Dependencies."""
from fastapi import Depends, HTTPException, Request, status
from fastapi.security import HTTPBearer, HTTPAuthorizationCredentials
from sqlalchemy.orm import Session, joinedload
from app.stores._platform.database import get_db
from app.auth.security import decode_access_token
from app.stores._platform.cache import CacheService
from app.auth.user_model import User

security_scheme = HTTPBearer(auto_error=False)

def get_current_user(
    credentials: HTTPAuthorizationCredentials = Depends(security_scheme),
    db: Session = Depends(get_db)
) -> User:
    if not credentials:
        raise HTTPException(
            status_code=status.HTTP_401_UNAUTHORIZED,
            detail="Authorization token required"
        )

    # 1. Check Redis token blacklist (fast in-memory lookup)
    if CacheService.is_token_blacklisted(credentials.credentials):
        raise HTTPException(
            status_code=status.HTTP_401_UNAUTHORIZED,
            detail="Session has been terminated. Please log in again."
        )

    payload = decode_access_token(credentials.credentials)
    if not payload or "sub" not in payload:
        raise HTTPException(
            status_code=status.HTTP_401_UNAUTHORIZED,
            detail="Invalid or expired authentication token"
        )

    user_id = int(payload["sub"])

    # 2. Fast Path: Check Redis for cached user (bypasses SQLite DB disk read)
    cached_profile = CacheService.get_user_profile(user_id)
    if cached_profile:
        if not cached_profile.get("isActive", True):
            raise HTTPException(
                status_code=status.HTTP_401_UNAUTHORIZED,
                detail="User not found or inactive"
            )
        # Construct active User model instance from Redis cache
        return User(
            id=cached_profile["id"],
            email=cached_profile["email"],
            first_name=cached_profile.get("firstName") or cached_profile.get("first_name", ""),
            surname=cached_profile.get("surname", ""),
            phone=cached_profile.get("phone", ""),
            store_type=cached_profile.get("storeType") or cached_profile.get("store_type", ""),
            shop_category_id=cached_profile.get("shop_category_id"),
            role=cached_profile.get("role", "owner"),
            is_active=cached_profile.get("isActive", True)
        )

    # 3. Slow Path (Cache Miss / Redis Down): Fallback to Relational Database
    user = db.query(User).filter(User.id == user_id).first()
    if not user or not user.is_active:
        raise HTTPException(
            status_code=status.HTTP_401_UNAUTHORIZED,
            detail="User not found or inactive"
        )

    # Populate Redis cache for subsequent fast-path requests
    user_dict = {
        "id": user.id,
        "email": user.email,
        "name": user.full_name,
        "firstName": user.first_name,
        "surname": user.surname,
        "phone": user.phone,
        "storeType": user.store_type,
        "shop_category_id": user.shop_category_id,
        "role": user.role,
        "isActive": user.is_active
    }
    CacheService.set_user_profile(user.id, user_dict)
    return user


from typing import Dict, Optional, List
from fastapi import Depends, HTTPException, status
from fastapi.security import HTTPAuthorizationCredentials
from sqlalchemy.orm import Session, joinedload
from app.stores._platform.redis_client import redis_client
from app.auth.permissions import (
    PERMISSION_MODULES,
    empty_permissions_map,
    full_permissions_map,
    require_store_type,
)
from app.stores._platform.database import get_db
from app.auth.user_model import User
from app.stores._platform.store_model import Store, ShopCategory
from app.stores._platform.store_type_model import StoreType
from app.auth.store_user_model import StoreUser
from app.stores.grocery.models.employee_model import Employee, EmployeePermission


def load_employee_permissions_map(db: Session, employee_id: int) -> Dict[str, Dict[str, bool]]:
    """Fetch normalized module->action permissions dict for an employee."""
    perms = empty_permissions_map()
    rows = (
        db.query(EmployeePermission)
        .filter(EmployeePermission.employee_id == employee_id)
        .all()
    )
    for r in rows:
        mod = (r.module or "").strip().lower()
        if mod in perms:
            perms[mod] = {
                "view": bool(r.can_view),
                "add": bool(r.can_add),
                "update": bool(r.can_update),
                "delete": bool(r.can_delete),
            }
    return perms


class StoreContext:
    def __init__(
        self,
        store: Store,
        user: Optional[User] = None,
        role: str = "OWNER",
        employee_id: Optional[int] = None,
        permissions: Optional[Dict[str, Dict[str, bool]]] = None,
    ):
        self.store = store
        self.store_id = store.id
        self.user = user
        self.user_id = user.id if user else getattr(store, "user_id", None)
        self.role = role.upper() if role else "OWNER"
        self.employee_id = employee_id
        self.is_owner = self.role == "OWNER"
        self.permissions: Dict[str, Dict[str, bool]] = (
            full_permissions_map()
            if self.is_owner
            else (permissions if permissions is not None else empty_permissions_map())
        )

    @property
    def store_type_code(self) -> str:
        if self.store.store_type_rel and self.store.store_type_rel.code:
            return self.store.store_type_rel.code.lower()
        if self.store.shop_category and self.store.shop_category.code:
            return self.store.shop_category.code.lower()
        if self.store.store_type:
            return self.store.store_type.lower()
        return "grocery"

    def has_permission(self, module: str, action: str = "view") -> bool:
        if self.is_owner:
            return True
        mod_perms = self.permissions.get(str(module).strip().lower())
        if not mod_perms:
            return False
        act = str(action).strip().lower()
        return bool(mod_perms.get(act, False))

    def require_module_permission(self, module: str, action: str = "view") -> None:
        if not self.has_permission(module, action):
            raise HTTPException(
                status_code=status.HTTP_403_FORBIDDEN,
                detail=f"Permission denied: '{module}.{action}' access is not enabled for your account.",
            )

    @property
    def can_manage_products(self) -> bool:
        if self.is_owner:
            return True
        return self.has_permission("products", "add") or self.has_permission("products", "update")

    @property
    def can_delete_products(self) -> bool:
        if self.is_owner:
            return True
        return self.has_permission("products", "delete")

    @property
    def can_manage_pricing(self) -> bool:
        if self.is_owner:
            return True
        return self.has_permission("products", "update")

    def require_permission(self, action: str):
        if action in ("create_product", "edit_product", "manage_pricing") and not self.can_manage_products:
            raise HTTPException(
                status_code=status.HTTP_403_FORBIDDEN,
                detail=f"Role '{self.role}' does not have permission to {action.replace('_', ' ')}.",
            )
        if action == "delete_product" and not self.can_delete_products:
            raise HTTPException(
                status_code=status.HTTP_403_FORBIDDEN,
                detail=f"Role '{self.role}' does not have permission to delete products.",
            )


def get_current_store_context(
    db: Session = Depends(get_db),
    current_user: User = Depends(get_current_user)
) -> StoreContext:
    """
    Strict Tenant Security Resolver:
    1. Extracts authenticated user directly from JWT (never trusts client headers or body).
    2. Resolves store membership:
       - Check if user is the store owner
       - Or check if user is an active employee in store_users
    3. Blocks deactivated employees with HTTP 403.
    4. Auto-provisions primary store if new owner registration.
    """
    # 1. Check direct store ownership (eager-load store_type_rel & shop_category to avoid extra roundtrips)
    owned_store = (
        db.query(Store)
        .options(joinedload(Store.store_type_rel), joinedload(Store.shop_category))
        .filter(Store.user_id == current_user.id, Store.is_active == True)
        .first()
    )
    if owned_store:
        return StoreContext(store=owned_store, user=current_user, role="OWNER")

    # 2. Check store_users membership (e.g. employee / staff / manager)
    store_user = db.query(StoreUser).filter(StoreUser.user_id == current_user.id).first()
    if store_user:
        if not store_user.is_active:
            raise HTTPException(
                status_code=status.HTTP_403_FORBIDDEN,
                detail="Your membership in this store has been deactivated. Access revoked."
            )
        emp = (
            db.query(Employee)
            .filter(
                Employee.store_id == store_user.store_id,
                Employee.user_id == current_user.id,
                Employee.is_deleted == False,
            )
            .first()
        )
        if emp and not emp.is_active:
            raise HTTPException(
                status_code=status.HTTP_403_FORBIDDEN,
                detail="Your employee account has been deactivated. Please contact the store owner."
            )
        target_store = (
            db.query(Store)
            .options(joinedload(Store.store_type_rel), joinedload(Store.shop_category))
            .filter(Store.id == store_user.store_id, Store.is_active == True)
            .first()
        )
        if not target_store:
            raise HTTPException(
                status_code=status.HTTP_404_NOT_FOUND,
                detail="Store not found or inactive."
            )
        perms = load_employee_permissions_map(db, emp.id) if emp else empty_permissions_map()
        resolved_role = "OWNER" if store_user.role.upper() == "OWNER" else "EMPLOYEE"
        return StoreContext(
            store=target_store,
            user=current_user,
            role=resolved_role,
            employee_id=emp.id if emp else None,
            permissions=full_permissions_map() if resolved_role == "OWNER" else perms,
        )

    # 3. Auto-provision primary store if owner has none
    from app.stores._platform.store_service import StoreService
    store = StoreService.get_user_store(db, current_user)
    # Ensure store_users entry exists for owner
    existing_su = db.query(StoreUser).filter(StoreUser.store_id == store.id, StoreUser.user_id == current_user.id).first()
    if not existing_su:
        new_su = StoreUser(
            store_id=store.id,
            user_id=current_user.id,
            role="OWNER",
            is_active=True
        )
        db.add(new_su)
        db.commit()

    return StoreContext(store=store, user=current_user, role="OWNER")


def get_optional_store_context(
    credentials: Optional[HTTPAuthorizationCredentials] = Depends(security_scheme),
    db: Session = Depends(get_db)
) -> Optional[StoreContext]:
    if not credentials or not credentials.credentials:
        return None
    try:
        current_user = get_current_user(credentials=credentials, db=db)
        return get_current_store_context(db=db, current_user=current_user)
    except Exception:
        return None


def require_store_role(allowed_roles: List[str]):
    """Role-based authorization dependency factory."""
    def role_checker(ctx: StoreContext = Depends(get_current_store_context)) -> StoreContext:
        upper_roles = [r.upper() for r in allowed_roles]
        if ctx.role not in upper_roles:
            raise HTTPException(
                status_code=status.HTTP_403_FORBIDDEN,
                detail=f"Operation requires one of roles: {', '.join(upper_roles)}. Current role: '{ctx.role}'."
            )
        return ctx
    return role_checker


def get_current_store(
    ctx: StoreContext = Depends(get_current_store_context)
) -> Store:
    """Dependency that returns the verified Store model for the active user session."""
    return ctx.store


def _build_transient_store(data: dict) -> Store:
    """Reconstruct an in-memory transient Store + type metadata from cached dict."""
    store = Store(
        id=data["id"],
        user_id=data["user_id"],
        shop_category_id=data.get("shop_category_id"),
        store_type_id=data.get("store_type_id"),
        name=data.get("name") or "TULSI MART",
        code=data.get("code"),
        store_code=data.get("store_code"),
        store_type=data.get("store_type"),
        store_category=data.get("store_category"),
        currency=data.get("currency") or "INR",
        currency_symbol=data.get("currency_symbol") or "₹",
        phone=data.get("phone"),
        address=data.get("address"),
        gst_number=data.get("gst_number"),
        is_active=data.get("is_active", True),
    )
    if data.get("store_type_rel_code"):
        store.store_type_rel = StoreType(code=data["store_type_rel_code"])
    if data.get("shop_category_code") or data.get("shop_category_name"):
        store.shop_category = ShopCategory(
            code=data.get("shop_category_code") or "",
            name=data.get("shop_category_name") or "Retail Store",
        )
    return store


def get_fast_store_context(
    db: Session = Depends(get_db),
    current_user: User = Depends(get_current_user)
) -> StoreContext:
    """L1-cached StoreContext for high-frequency read & store-module endpoints."""
    bind_key = id(db.get_bind()) if db.get_bind() is not None else 0
    cache_key = f"tulsimart:store:fastctx:{bind_key}:{current_user.id}"
    cached = redis_client.get_json(cache_key)
    if cached and cached.get("id"):
        return StoreContext(
            store=_build_transient_store(cached),
            user=current_user,
            role=cached.get("role", "OWNER"),
            employee_id=cached.get("employee_id"),
            permissions=cached.get("permissions"),
        )

    ctx = get_current_store_context(db=db, current_user=current_user)
    s = ctx.store
    payload = {
        "id": s.id,
        "user_id": s.user_id,
        "shop_category_id": s.shop_category_id,
        "store_type_id": s.store_type_id,
        "name": s.name,
        "code": s.code,
        "store_code": s.store_code,
        "store_type": s.store_type,
        "store_category": s.store_category,
        "currency": s.currency,
        "currency_symbol": s.currency_symbol,
        "phone": s.phone,
        "address": s.address,
        "gst_number": s.gst_number,
        "is_active": s.is_active,
        "role": ctx.role,
        "employee_id": ctx.employee_id,
        "permissions": ctx.permissions,
        "store_type_rel_code": s.store_type_rel.code if s.store_type_rel else None,
        "shop_category_code": s.shop_category.code if s.shop_category else None,
        "shop_category_name": s.shop_category.name if s.shop_category else None,
    }
    redis_client.set_json(cache_key, payload, expire=30)
    return ctx


def get_fast_store(
    ctx: StoreContext = Depends(get_fast_store_context)
) -> Store:
    """L1-cached Store dependency for module routers & analytics."""
    return ctx.store


def verify_store_access(
    store_id: int,
    db: Session = Depends(get_db),
    current_user: User = Depends(get_current_user)
) -> Store:
    """Validates that the authenticated user owns or is an active employee of store_id."""
    store = db.query(Store).filter(
        Store.id == store_id,
        Store.user_id == current_user.id,
        Store.is_active == True,
    ).first()
    if store:
        return store
    su = db.query(StoreUser).filter(
        StoreUser.store_id == store_id,
        StoreUser.user_id == current_user.id,
        StoreUser.is_active == True,
    ).first()
    if su:
        store = db.query(Store).filter(Store.id == store_id, Store.is_active == True).first()
        if store:
            return store
    raise HTTPException(
        status_code=status.HTTP_403_FORBIDDEN,
        detail="You do not have permission to access data for this store.",
    )


def enforce_route_rbac(
    request: Request,
    credentials: Optional[HTTPAuthorizationCredentials] = Depends(security_scheme),
    db: Session = Depends(get_db),
) -> None:
    """
    Centralized RBAC enforcement dependency for all store, grocery, and legacy routers.
    If request is authenticated as an employee, verifies module+action permission.
    """
    if not credentials or not credentials.credentials:
        return None

    from app.auth.permissions import _resolve_route_permission

    rule = _resolve_route_permission(request.method, request.url.path)
    if rule is None:
        return None

    current_user = get_current_user(credentials=credentials, db=db)
    ctx = get_fast_store_context(db=db, current_user=current_user)

    if ctx.is_owner:
        return None

    mod, act = rule
    if mod == "OWNER_ONLY":
        raise HTTPException(
            status_code=status.HTTP_403_FORBIDDEN,
            detail="Access forbidden: This action is restricted to the store owner.",
        )
    ctx.require_module_permission(mod, act)
    return None
