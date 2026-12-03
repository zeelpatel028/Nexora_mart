"""
Common infrastructure package: configuration, security, permissions, exceptions, and shared utilities.
"""
from .config import Settings, settings
from .security import (
    verify_password,
    get_password_hash,
    generate_refresh_token,
    hash_refresh_token,
    create_access_token,
    decode_access_token,
)
from .exceptions import (
    StoreAccessDeniedException,
    EntityNotFoundException,
    InsufficientStockException,
    DuplicateEntityException,
    InvalidOperationException,
)
from .permissions import (
    CANONICAL_STORES,
    check_store_access,
    resolve_canonical_store_type,
    require_store_type,
)
from .utils import (
    utc_now,
    paginate,
    validate_phone,
    validate_gst,
    success_response,
    error_response,
    compute_gst_breakdown,
)

__all__ = [
    "Settings",
    "settings",
    "verify_password",
    "get_password_hash",
    "generate_refresh_token",
    "hash_refresh_token",
    "create_access_token",
    "decode_access_token",
    "StoreAccessDeniedException",
    "EntityNotFoundException",
    "InsufficientStockException",
    "DuplicateEntityException",
    "InvalidOperationException",
    "CANONICAL_STORES",
    "check_store_access",
    "resolve_canonical_store_type",
    "require_store_type",
    "utc_now",
    "paginate",
    "validate_phone",
    "validate_gst",
    "success_response",
    "error_response",
    "compute_gst_breakdown",
]
