"""Authentication, JWT Bearer, and Store Ownership Dependencies."""
from fastapi import Depends, HTTPException, status
from fastapi.security import HTTPBearer, HTTPAuthorizationCredentials
from sqlalchemy.orm import Session
from app.database.connection import get_db
from app.common.security import decode_access_token
from app.common.cache import CacheService
from app.models.user import User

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


from typing import Optional, List
from fastapi import Depends, HTTPException, status
from fastapi.security import HTTPAuthorizationCredentials
from sqlalchemy.orm import Session
from ..database.connection import get_db
from ..models.user import User
from ..models.store import Store
from ..models.store_user import StoreUser


class StoreContext:
    def __init__(self, store: Store, user: Optional[User] = None, role: str = "OWNER"):
        self.store = store
        self.store_id = store.id
        self.user = user
        self.user_id = user.id if user else getattr(store, "user_id", None)
        self.role = role.upper() if role else "OWNER"

    @property
    def store_type_code(self) -> str:
        if self.store.store_type_rel and self.store.store_type_rel.code:
            return self.store.store_type_rel.code.lower()
        if self.store.shop_category and self.store.shop_category.code:
            return self.store.shop_category.code.lower()
        if self.store.store_type:
            return self.store.store_type.lower()
        return "grocery"

    @property
    def can_manage_products(self) -> bool:
        return self.role in ("OWNER", "ADMIN", "MANAGER")

    @property
    def can_delete_products(self) -> bool:
        return self.role in ("OWNER", "ADMIN")

    @property
    def can_manage_pricing(self) -> bool:
        return self.role in ("OWNER", "ADMIN", "MANAGER")

    def require_permission(self, action: str):
        if action in ("create_product", "edit_product", "manage_pricing") and not self.can_manage_products:
            raise HTTPException(
                status_code=status.HTTP_403_FORBIDDEN,
                detail=f"Role '{self.role}' does not have permission to {action.replace('_', ' ')}."
            )
        if action == "delete_product" and not self.can_delete_products:
            raise HTTPException(
                status_code=status.HTTP_403_FORBIDDEN,
                detail=f"Role '{self.role}' does not have permission to delete products."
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
    # 1. Check direct store ownership
    owned_store = db.query(Store).filter(Store.user_id == current_user.id, Store.is_active == True).first()
    if owned_store:
        # Check if an explicit store_user record overrides role
        su = db.query(StoreUser).filter(StoreUser.store_id == owned_store.id, StoreUser.user_id == current_user.id).first()
        role = su.role if su else "OWNER"
        return StoreContext(store=owned_store, user=current_user, role=role)

    # 2. Check store_users membership (e.g. employee / staff / manager)
    store_user = db.query(StoreUser).filter(StoreUser.user_id == current_user.id).first()
    if store_user:
        if not store_user.is_active:
            raise HTTPException(
                status_code=status.HTTP_403_FORBIDDEN,
                detail="Your membership in this store has been deactivated. Access revoked."
            )
        target_store = db.query(Store).filter(Store.id == store_user.store_id, Store.is_active == True).first()
        if not target_store:
            raise HTTPException(
                status_code=status.HTTP_404_NOT_FOUND,
                detail="Store not found or inactive."
            )
        return StoreContext(store=target_store, user=current_user, role=store_user.role)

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

from ..common.permissions import require_store_type


def get_current_store(
    ctx: StoreContext = Depends(get_current_store_context)
) -> Store:
    """Dependency that returns the verified Store model for the active user session."""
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
