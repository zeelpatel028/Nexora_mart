from typing import Optional
from fastapi import APIRouter, Depends, HTTPException, Request, status
from fastapi.security import HTTPAuthorizationCredentials
from sqlalchemy.orm import Session

from app.auth.security import decode_access_token
from app.stores._platform.database import get_db
from app.auth.user_model import User
from app.auth.rate_limiter import RateLimiterService
from app.stores._platform.redis_client import redis_client
from app.stores._platform.store_service import StoreService
from .dependencies import get_current_user, security_scheme
from .schemas import (
    ForgotPasswordRequest,
    RefreshTokenRequest,
    ResetPasswordRequest,
    TokenResponse,
    UpdateProfileRequest,
    UserLoginRequest,
    UserRegisterRequest,
    UserResponse,
    VerifyOtpRequest,
)
from .service import AuthController

router = APIRouter(prefix="/auth", tags=["Authentication"])


@router.post("/login", response_model=TokenResponse)
@router.post("/login/", response_model=TokenResponse, include_in_schema=False)
def login(request: Request, request_data: UserLoginRequest, db: Session = Depends(get_db)):
    """Authenticate merchant user and return short-lived access JWT and refresh token."""
    client_ip = request.client.host if request.client else "127.0.0.1"
    norm_email = request_data.email.strip().lower()

    is_locked, lock_seconds, _ = RateLimiterService.check_login_lockout(norm_email, client_ip)
    if is_locked:
        mins = lock_seconds // 60
        secs = lock_seconds % 60
        time_str = f"{mins:02d}:{secs:02d}"
        raise HTTPException(
            status_code=status.HTTP_429_TOO_MANY_REQUESTS,
            detail=f"Too many attempts. Try again in {time_str}",
            headers={"Retry-After": str(lock_seconds)},
        )

    try:
        response = AuthController.login(db, request_data)
        RateLimiterService.clear_failed_logins(norm_email, client_ip)
        return response
    except HTTPException as exc:
        if exc.status_code == status.HTTP_403_FORBIDDEN:
            raise exc
        new_count, attempts_left, lock_time = RateLimiterService.record_failed_login(norm_email, client_ip)
        if new_count >= RateLimiterService.MAX_FAILED_LOGIN_ATTEMPTS:
            mins = lock_time // 60
            secs = lock_time % 60
            time_str = f"{mins:02d}:{secs:02d}"
            raise HTTPException(
                status_code=status.HTTP_429_TOO_MANY_REQUESTS,
                detail=f"Too many attempts. Try again in {time_str}",
                headers={"Retry-After": str(lock_time)},
            )
        plural = "attempt" if attempts_left == 1 else "attempts"
        raise HTTPException(
            status_code=status.HTTP_401_UNAUTHORIZED,
            detail=f"Incorrect email or password. {attempts_left} {plural} remaining.",
        )
    except ValueError:
        new_count, attempts_left, lock_time = RateLimiterService.record_failed_login(norm_email, client_ip)
        if new_count >= RateLimiterService.MAX_FAILED_LOGIN_ATTEMPTS:
            mins = lock_time // 60
            secs = lock_time % 60
            time_str = f"{mins:02d}:{secs:02d}"
            raise HTTPException(
                status_code=status.HTTP_429_TOO_MANY_REQUESTS,
                detail=f"Too many attempts. Try again in {time_str}",
                headers={"Retry-After": str(lock_time)},
            )
        plural = "attempt" if attempts_left == 1 else "attempts"
        raise HTTPException(
            status_code=status.HTTP_401_UNAUTHORIZED,
            detail=f"Incorrect email or password. {attempts_left} {plural} remaining.",
        )


@router.post("/register", response_model=TokenResponse, status_code=status.HTTP_201_CREATED)
@router.post("/register/", response_model=TokenResponse, status_code=status.HTTP_201_CREATED, include_in_schema=False)
def register(request: Request, request_data: UserRegisterRequest, db: Session = Depends(get_db)):
    """Create new merchant store account (starts empty) and return access JWT and refresh token."""
    client_ip = request.client.host if request.client else "127.0.0.1"
    is_allowed, retry_after = RateLimiterService.check_endpoint_rate_limit(
        "register", client_ip, max_requests=10, window_seconds=60
    )
    if not is_allowed:
        raise HTTPException(
            status_code=status.HTTP_429_TOO_MANY_REQUESTS,
            detail="Too many registration attempts. Please try again later.",
            headers={"Retry-After": str(retry_after)},
        )
    return AuthController.register(db, request_data)


@router.post("/refresh", response_model=TokenResponse)
@router.post("/refresh/", response_model=TokenResponse, include_in_schema=False)
def refresh_token(request_data: RefreshTokenRequest, db: Session = Depends(get_db)):
    """Rotate refresh token and issue a fresh 15-minute access JWT."""
    return AuthController.refresh(db, request_data)


@router.post("/forgot-password")
@router.post("/forgot-password/", include_in_schema=False)
def forgot_password(request: Request, request_data: ForgotPasswordRequest, db: Session = Depends(get_db)):
    """Initiate password reset flow and issue 6-digit verification OTP."""
    client_ip = request.client.host if request.client else "127.0.0.1"
    is_allowed, retry_after = RateLimiterService.check_endpoint_rate_limit(
        "forgot-pw", client_ip, max_requests=5, window_seconds=300
    )
    if not is_allowed:
        raise HTTPException(
            status_code=status.HTTP_429_TOO_MANY_REQUESTS,
            detail="Too many password reset requests. Please try again in 5 minutes.",
            headers={"Retry-After": str(retry_after)},
        )
    return AuthController.forgot_password(db, request_data)


@router.post("/verify-otp")
@router.post("/verify-otp/", include_in_schema=False)
def verify_otp(request_data: VerifyOtpRequest, db: Session = Depends(get_db)):
    """Verify 6-digit OTP code sent to user email."""
    return AuthController.verify_otp(request_data, db=db)


@router.post("/reset-password")
@router.post("/reset-password/", include_in_schema=False)
def reset_password(request_data: ResetPasswordRequest, db: Session = Depends(get_db)):
    """Verify OTP and update user account password."""
    return AuthController.reset_password(db, request_data)


@router.get("/me", response_model=UserResponse)
@router.get("/me/", response_model=UserResponse, include_in_schema=False)
def get_me(
    db: Session = Depends(get_db),
    current_user: User = Depends(get_current_user),
):
    """Get authenticated merchant profile details and current store context."""
    cache_key = f"tulsimart:auth:me:{current_user.id}"
    cached = redis_client.get_json(cache_key)
    if cached is not None:
        return cached
    store = StoreService.get_user_store(db, current_user)
    res = AuthController.format_user_response(current_user, store, db=db)
    try:
        redis_client.set_json(cache_key, res.model_dump(mode="json"), expire=60)
    except Exception:
        pass
    return res


@router.put("/me", response_model=UserResponse)
@router.patch("/me", response_model=UserResponse)
def update_profile(
    request_data: UpdateProfileRequest,
    db: Session = Depends(get_db),
    current_user: User = Depends(get_current_user),
):
    """Update personal profile, contact information, or account password."""
    redis_client.delete(f"tulsimart:auth:me:{current_user.id}")
    return AuthController.update_profile(db, current_user, request_data)


@router.post("/logout")
@router.post("/logout/", include_in_schema=False)
def logout(
    request: Request,
    credentials: Optional[HTTPAuthorizationCredentials] = Depends(security_scheme),
    db: Session = Depends(get_db),
):
    """Sign out merchant session, revoke refresh token, and blacklist access token."""
    token_str = credentials.credentials if (credentials and credentials.credentials) else None
    user_id = None
    if token_str:
        payload = decode_access_token(token_str)
        if payload and "sub" in payload:
            try:
                user_id = int(payload["sub"])
            except Exception:
                pass
    return AuthController.logout(db, token=token_str, user_id=user_id)
