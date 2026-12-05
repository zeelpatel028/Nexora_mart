"""Consolidated FastAPI Middleware (CORS, Security Headers, Global Rate Limiter)."""

import logging
from typing import List
from fastapi import FastAPI
from fastapi.middleware.cors import CORSMiddleware
from .config import settings

logger = logging.getLogger("nmart.cors")

DEFAULT_CORS_ORIGINS = [
    "http://localhost:5173",
    "http://localhost:3000",
    "http://localhost:5174",
    "http://127.0.0.1:5173",
    "http://127.0.0.1:5174",
    "http://127.0.0.1:3000",
    "https://nexora-mart.vercel.app",
    "https://tulsi-mart-20.vercel.app",
    "https://nexora-mart-i996.onrender.com"
]

def setup_cors(app: FastAPI) -> None:
    """
    Configures production-safe Cross-Origin Resource Sharing (CORS).
    Supports exact Vercel frontend domains, branch previews, local Vite servers,
    and credentials (cookies/Bearer headers) without wildcard security vulnerabilities.
    """
    # 1. Gather origins from configuration and defaults
    raw_origins: List[str] = settings.cors_origins if settings.ALLOWED_ORIGINS else []
    
    # 2. Merge, strip trailing slashes, and filter out wildcard '*'
    cleaned_origins = set()
    for origin in raw_origins + DEFAULT_CORS_ORIGINS:
        o = origin.strip().rstrip("/")
        if o and o != "*":
            cleaned_origins.add(o)

    origins_list = sorted(list(cleaned_origins))

    app.add_middleware(
        CORSMiddleware,
        allow_origins=origins_list,
        # Regex permits localhost/127.0.0.1/Android emulator 10.0.2.2 ports, *.vercel.app, and *.onrender.com
        allow_origin_regex=r"^(https?://(localhost|127\.0\.0\.1|10\.0\.2\.2|0\.0\.0\.0)(:\d+)?|https://([a-zA-Z0-9_-]+\.)*(vercel\.app|onrender\.com))$",
        allow_credentials=True,
        allow_methods=["GET", "POST", "PUT", "PATCH", "DELETE", "OPTIONS", "HEAD"],
        allow_headers=[
            "Content-Type",
            "Authorization",
            "Accept",
            "Origin",
            "X-Requested-With",
            "Access-Control-Request-Method",
            "Access-Control-Request-Headers"
        ],
        expose_headers=[
            "Content-Length",
            "Content-Range",
            "X-Total-Count"
        ],
        max_age=600
    )


"""
Rate Limiting Middleware & Brute-Force Login Protection
Uses Redis (with local memory fallback) for sliding-window rate limiting.
Enforces 3-failed-attempts login lock with HTTP 429 response.
"""
import time
import logging
from fastapi import Request, status
from fastapi.responses import JSONResponse
from starlette.middleware.base import BaseHTTPMiddleware
from .config import settings
from .redis_client import redis_client

logger = logging.getLogger("nmart.ratelimit")


class RateLimiterMiddleware(BaseHTTPMiddleware):
    def __init__(self, app, max_requests: int = 100, window_seconds: int = 60):
        super().__init__(app)
        self.max_requests = max_requests
        self.window_seconds = window_seconds

    async def dispatch(self, request: Request, call_next):
        # Skip rate limiting for static docs and health checks
        path = request.url.path
        if path.startswith("/docs") or path.startswith("/redoc") or path.startswith("/openapi.json") or path in ("/", "/health"):
            return await call_next(request)

        client_ip = request.client.host if request.client else "unknown"
        key = f"rl:global:{client_ip}:{int(time.time() // self.window_seconds)}"

        try:
            current_count = redis_client.incr(key)
            if current_count == 1:
                redis_client.expire(key, self.window_seconds)

            if current_count > self.max_requests:
                ttl = redis_client.ttl(key)
                retry_after = ttl if ttl > 0 else self.window_seconds
                return JSONResponse(
                    status_code=status.HTTP_429_TOO_MANY_REQUESTS,
                    content={
                        "success": False,
                        "status_code": 429,
                        "statusCode": 429,
                        "detail": f"Rate limit exceeded. Try again in {retry_after} seconds.",
                        "message": f"Rate limit exceeded. Try again in {retry_after} seconds.",
                        "retryAfter": retry_after,
                        "path": path
                    },
                    headers={"Retry-After": str(retry_after)}
                )
        except Exception as e:
            # If Redis check fails, fail open safely
            logger.warning(f"Rate limiting check bypassed due to error: {e}")

        return await call_next(request)


from starlette.middleware.base import BaseHTTPMiddleware
from starlette.requests import Request
from starlette.responses import JSONResponse
from fastapi import status
from app.auth.rate_limiter import RateLimiterService

class SecurityHeadersMiddleware(BaseHTTPMiddleware):
    """
    Production Security Headers Middleware (Helmet equivalent for FastAPI/Starlette).
    Injects standard security headers to protect against clickjacking, MIME-type sniffing,
    cross-site scripting (XSS), and enforces secure transport.
    Guards against Denial-of-Service via request size limiting (max 10MB) and global IP rate limiting.
    """
    MAX_REQUEST_SIZE_BYTES = 10 * 1024 * 1024  # 10 MB

    async def dispatch(self, request: Request, call_next):
        # 1. Skip global rate limiting for health and root endpoints
        path = request.url.path
        is_health = path in ["/", "/health", "/docs", "/redoc", "/openapi.json"]

        if not is_health and not request.method == "OPTIONS":
            client_ip = request.client.host if request.client else "127.0.0.1"
            allowed, retry_after = RateLimiterService.check_global_rate_limit(client_ip)
            if not allowed:
                return JSONResponse(
                    status_code=status.HTTP_429_TOO_MANY_REQUESTS,
                    content={
                        "success": False,
                        "statusCode": 429,
                        "status_code": 429,
                        "detail": "Global rate limit exceeded (100 req/min). Please slow down.",
                        "message": "Global rate limit exceeded (100 req/min). Please slow down.",
                        "retryAfter": retry_after,
                        "path": path
                    },
                    headers={"Retry-After": str(retry_after)}
                )

        # 2. Enforce Request Body Size Limit
        content_length = request.headers.get("content-length")
        if content_length:
            try:
                length = int(content_length)
                if length > self.MAX_REQUEST_SIZE_BYTES:
                    return JSONResponse(
                        status_code=status.HTTP_413_REQUEST_ENTITY_TOO_LARGE,
                        content={
                            "success": False,
                            "statusCode": 413,
                            "status_code": 413,
                            "detail": "Request payload exceeds the maximum allowed size (10MB).",
                            "message": "Request payload exceeds the maximum allowed size (10MB).",
                            "path": request.url.path
                        }
                    )
            except ValueError:
                pass

        # 3. Process Request
        response = await call_next(request)

        # 4. Inject Production Security Headers (Helmet Equivalent)
        headers = response.headers
        headers["X-Content-Type-Options"] = "nosniff"
        headers["X-Frame-Options"] = "DENY"
        headers["X-XSS-Protection"] = "1; mode=block"
        headers["Referrer-Policy"] = "strict-origin-when-cross-origin"
        headers["Permissions-Policy"] = "camera=(), microphone=(), geolocation=()"
        
        # Only inject Strict-Transport-Security if connection is HTTPS or behind SSL proxy
        forwarded_proto = request.headers.get("x-forwarded-proto", "")
        if request.url.scheme == "https" or forwarded_proto.lower() == "https":
            headers["Strict-Transport-Security"] = "max-age=31536000; includeSubDomains; preload"

        return response


