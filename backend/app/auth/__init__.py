"""
Common Authentication Package (non-eager to prevent circular imports during model loading).
"""
from importlib import import_module

_EXPORT_MAP = {
    "router": (".router", "router"),
    "AuthService": (".service", "AuthService"),
    "AuthController": (".service", "AuthController"),
    "get_current_user": (".dependencies", "get_current_user"),
    "get_current_store_context": (".dependencies", "get_current_store_context"),
    "get_current_store": (".dependencies", "get_current_store"),
    "verify_store_access": (".dependencies", "verify_store_access"),
    "require_store_type": (".dependencies", "require_store_type"),
    "security_scheme": (".dependencies", "security_scheme"),
    "StoreTypeSummary": (".schemas", "StoreTypeSummary"),
    "StoreSummary": (".schemas", "StoreSummary"),
    "UserLoginRequest": (".schemas", "UserLoginRequest"),
    "RefreshTokenRequest": (".schemas", "RefreshTokenRequest"),
    "UserRegisterRequest": (".schemas", "UserRegisterRequest"),
    "ForgotPasswordRequest": (".schemas", "ForgotPasswordRequest"),
    "VerifyOtpRequest": (".schemas", "VerifyOtpRequest"),
    "ResetPasswordRequest": (".schemas", "ResetPasswordRequest"),
    "UpdateProfileRequest": (".schemas", "UpdateProfileRequest"),
    "SafeUser": (".schemas", "SafeUser"),
    "UserResponse": (".schemas", "UserResponse"),
    "TokenResponse": (".schemas", "TokenResponse"),
}


def __getattr__(name: str):
    if name in _EXPORT_MAP:
        mod_name, attr_name = _EXPORT_MAP[name]
        module = import_module(mod_name, __name__)
        return getattr(module, attr_name)
    raise AttributeError(f"module {__name__!r} has no attribute {name!r}")


__all__ = list(_EXPORT_MAP.keys())
