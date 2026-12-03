"""
Common Authentication Package.
Provides auth router, service, schemas, and dependencies.
"""
from .router import router
from .service import AuthService, AuthController
from .dependencies import (
    get_current_user,
    get_current_store_context,
    get_current_store,
    verify_store_access,
    require_store_type,
    security_scheme,
)
from .schemas import (
    StoreTypeSummary,
    StoreSummary,
    UserLoginRequest,
    RefreshTokenRequest,
    UserRegisterRequest,
    ForgotPasswordRequest,
    VerifyOtpRequest,
    ResetPasswordRequest,
    UpdateProfileRequest,
    SafeUser,
    UserResponse,
    TokenResponse,
)

__all__ = [
    "router",
    "AuthService",
    "AuthController",
    "get_current_user",
    "get_current_store_context",
    "get_current_store",
    "verify_store_access",
    "require_store_type",
    "security_scheme",
    "StoreTypeSummary",
    "StoreSummary",
    "UserLoginRequest",
    "RefreshTokenRequest",
    "UserRegisterRequest",
    "ForgotPasswordRequest",
    "VerifyOtpRequest",
    "ResetPasswordRequest",
    "UpdateProfileRequest",
    "SafeUser",
    "UserResponse",
    "TokenResponse",
]
