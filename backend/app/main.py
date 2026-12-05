import os
import sys
import threading
from pathlib import Path

# Ensure the backend root directory is in sys.path so 'app.*' imports work reliably
_CURRENT_DIR = Path(__file__).resolve().parent
_BACKEND_DIR = _CURRENT_DIR.parent
if str(_BACKEND_DIR) not in sys.path:
    sys.path.insert(0, str(_BACKEND_DIR))
if str(_CURRENT_DIR) not in sys.path:
    sys.path.insert(0, str(_CURRENT_DIR))

from contextlib import asynccontextmanager
import logging
import time
from fastapi import FastAPI, Request, status
from fastapi.responses import JSONResponse
from fastapi.exceptions import RequestValidationError, ResponseValidationError
from starlette.exceptions import HTTPException as StarletteHTTPException
from starlette.middleware.gzip import GZipMiddleware
from sqlalchemy import inspect, text

logger = logging.getLogger("nmart.api")

from app.stores._platform.config import settings
from app.stores._platform.redis_client import redis_client
from app.stores._platform.database import Base, engine, SessionLocal
from app.stores._platform.middleware import setup_cors
from app.stores._platform.middleware import RateLimiterMiddleware
from app.stores._platform.middleware import SecurityHeadersMiddleware
from app.stores._base.models_registry import register_all_models

register_all_models()
from app.stores._platform.seed import seed_categories_and_fields
from app.api_router import register_api_routes


def run_db_migrations():
    """
    Automatically applies pending Alembic database migrations on startup.
    Skips redundant DDL/schema sync if Alembic is already at head to avoid startup table locks.
    """
    already_at_head = False
    try:
        from alembic.config import Config
        from alembic import command
        from alembic.script import ScriptDirectory
        alembic_ini = _BACKEND_DIR / "alembic.ini"
        if alembic_ini.exists():
            alembic_cfg = Config(str(alembic_ini))
            alembic_cfg.set_main_option("script_location", str(_BACKEND_DIR / "alembic"))
            script = ScriptDirectory.from_config(alembic_cfg)
            head_rev = script.get_current_head()
            try:
                with engine.connect() as conn:
                    row = conn.execute(text("SELECT version_num FROM alembic_version LIMIT 1")).fetchone()
                    if row and row[0] == head_rev:
                        already_at_head = True
            except Exception:
                already_at_head = False

            if not already_at_head:
                logger.info("Applying pending Alembic database migrations...")
                command.upgrade(alembic_cfg, "head")
                logger.info("Alembic database migrations up to date.")
            else:
                logger.info(f"Alembic already at head ({head_rev}); skipping startup DDL.")
    except Exception as e:
        logger.warning(f"Notice: Automatic migration runner encountered ({e})")

    if not already_at_head:
        try:
            from app.stores._platform.migrations import ensure_employee_schema
            from app.stores.grocery.utils.grocery_migrations import ensure_grocery_schema
            ensure_grocery_schema(engine)
            ensure_employee_schema(engine)
        except Exception as e:
            logger.warning(f"Notice: Schema sync encountered ({e})")


def seed_initial_data():
    """
    Seed system-level store types, categories, and units only.
    Never inserts demo users, demo customers, demo suppliers, demo products, or sample bills.
    """
    db = SessionLocal()
    try:
        from app.stores._platform.store_type_model import StoreType
        from app.stores._platform.store_model import ShopCategory
        if db.query(StoreType).count() >= 8 and db.query(ShopCategory).count() >= 8:
            return
        seed_categories_and_fields(db)
    except Exception as e:
        db.rollback()
        logger.error(f"Error seeding system metadata: {e}", exc_info=True)
    finally:
        db.close()


_db_init_lock = threading.Lock()
_db_initialized = False


def initialize_database():
    global _db_initialized
    with _db_init_lock:
        if _db_initialized:
            return
        try:
            has_users = inspect(engine).has_table("users")
            if not has_users:
                # Fresh database: create all ORM tables cleanly, then stamp Alembic head
                Base.metadata.create_all(bind=engine)
                try:
                    from alembic.config import Config
                    from alembic import command
                    alembic_ini = _BACKEND_DIR / "alembic.ini"
                    if alembic_ini.exists():
                        alembic_cfg = Config(str(alembic_ini))
                        alembic_cfg.set_main_option("script_location", str(_BACKEND_DIR / "alembic"))
                        command.stamp(alembic_cfg, "head")
                except Exception as e:
                    logger.warning(f"Notice: Alembic stamp on fresh DB encountered ({e})")
            else:
                run_db_migrations()
            from app.stores._platform.migrations import ensure_invoice_pref_schema
            ensure_invoice_pref_schema(engine)
            seed_initial_data()
            _db_initialized = True
        except Exception as e:
            logger.error(f"Database initialization error: {e}", exc_info=True)


@asynccontextmanager
async def lifespan(_app: FastAPI):
    # Run initial seeding in a background daemon thread so Uvicorn binds $PORT immediately
    threading.Thread(target=initialize_database, name="startup-seed", daemon=True).start()
    yield


def create_application() -> FastAPI:
    app = FastAPI(
        title=settings.PROJECT_NAME,
        version="2.0.0",
        description="Tulsi Mart All-in-One Multi-Category Store Management API",
        lifespan=lifespan,
    )

    # Starlette GZip compression for high-performance payload delivery
    app.add_middleware(GZipMiddleware, minimum_size=1000)

    # Setup Helmet-equivalent Security Headers, Request Size Limit, and Global Rate Limiting
    app.add_middleware(SecurityHeadersMiddleware)

    # Structured request logging without exposing sensitive tokens or credentials
    @app.middleware("http")
    async def request_logging_middleware(request: Request, call_next):
        start_time = time.time()
        response = await call_next(request)
        duration_ms = round((time.time() - start_time) * 1000, 2)
        # Exclude passwords and authorization tokens from logs
        if not request.url.path.startswith("/docs") and not request.url.path.startswith("/openapi"):
            logger.info(f"HTTP {request.method} {request.url.path} - Status {response.status_code} ({duration_ms}ms)")
        return response

    # Register CORS outermost so OPTIONS preflights resolve immediately without middleware overhead
    setup_cors(app)

    # Register centralized exception handlers for production error responses
    @app.exception_handler(StarletteHTTPException)
    async def http_exception_handler(request: Request, exc: StarletteHTTPException):
        headers = dict(exc.headers) if exc.headers else {}
        origin = request.headers.get("origin")
        if origin:
            headers["Access-Control-Allow-Origin"] = origin
            headers["Access-Control-Allow-Credentials"] = "true"

        content = {
            "success": False,
            "status_code": exc.status_code,
            "statusCode": exc.status_code,
            "detail": exc.detail,
            "message": exc.detail if isinstance(exc.detail, str) else "Request error",
            "path": request.url.path,
        }

        # If 429 Too Many Requests, extract and propagate retry-after duration
        if exc.status_code == 429:
            retry_header = headers.get("Retry-After") or headers.get("retry-after") or "300"
            try:
                content["retryAfter"] = int(retry_header)
            except Exception:
                content["retryAfter"] = 300

        return JSONResponse(
            status_code=exc.status_code,
            content=content,
            headers=headers
        )

    @app.exception_handler(RequestValidationError)
    async def validation_exception_handler(request: Request, exc: RequestValidationError):
        first_error_msg = "Request validation error"
        if exc.errors():
            first_err = exc.errors()[0]
            loc = " -> ".join([str(l) for l in first_err.get("loc", []) if l != "body"])
            msg = first_err.get("msg", "Invalid value")
            first_error_msg = f"{loc}: {msg}" if loc else msg

        origin = request.headers.get("origin")
        cors_hdrs = {}
        if origin:
            cors_hdrs["Access-Control-Allow-Origin"] = origin
            cors_hdrs["Access-Control-Allow-Credentials"] = "true"

        return JSONResponse(
            status_code=status.HTTP_422_UNPROCESSABLE_ENTITY,
            content={
                "success": False,
                "status_code": 422,
                "statusCode": 422,
                "detail": first_error_msg,
                "message": first_error_msg,
                "errors": exc.errors(),
                "path": request.url.path,
            },
            headers=cors_hdrs
        )

    @app.exception_handler(ResponseValidationError)
    async def response_validation_exception_handler(request: Request, exc: ResponseValidationError):
        logger.error(f"Response validation error on {request.method} {request.url.path}: {exc.errors()}", exc_info=True)
        origin = request.headers.get("origin")
        cors_hdrs = {
            "Access-Control-Allow-Origin": origin if origin else "*",
            "Access-Control-Allow-Credentials": "true",
            "Access-Control-Allow-Methods": "*",
            "Access-Control-Allow-Headers": "*",
        }
        return JSONResponse(
            status_code=status.HTTP_500_INTERNAL_SERVER_ERROR,
            content={
                "success": False,
                "status_code": 500,
                "detail": "Server response validation error",
                "errors": [str(e) for e in exc.errors()],
                "path": request.url.path,
            },
            headers=cors_hdrs
        )

    @app.exception_handler(Exception)
    async def general_exception_handler(request: Request, exc: Exception):
        logger.error(f"Unhandled server error on {request.method} {request.url.path}: {exc}", exc_info=True)
        origin = request.headers.get("origin")
        cors_hdrs = {
            "Access-Control-Allow-Origin": origin if origin else "*",
            "Access-Control-Allow-Credentials": "true",
            "Access-Control-Allow-Methods": "*",
            "Access-Control-Allow-Headers": "*",
        }
        return JSONResponse(
            status_code=status.HTTP_500_INTERNAL_SERVER_ERROR,
            content={
                "success": False,
                "status_code": 500,
                "detail": "Internal server error occurred",
                "path": request.url.path,
            },
            headers=cors_hdrs
        )

    # Mount all common, legacy, and 8 store-wise routers via central api_router
    register_api_routes(app, api_prefix=settings.API_V1_PREFIX)

    @app.get("/", tags=["Root"], operation_id="root_get")
    def root():
        """API Root & Health Check: Supports GET and HEAD requests for Render deployment health checks"""
        return {
            "status": "success",
            "message": "Tulsi Mart API Running",
            "service": settings.PROJECT_NAME,
            "version": "2.0.0",
            "environment": settings.ENVIRONMENT,
            "docs_url": "/docs",
            "redoc_url": "/redoc",
            "cache": redis_client.get_status()
        }

    @app.head("/", include_in_schema=False)
    def root_head():
        """Render container health check HEAD endpoint (resolves HTTP 405 Method Not Allowed)"""
        return root()

    @app.get("/health", tags=["Health"], operation_id="health_check_get")
    @app.get("/api/health", include_in_schema=False)
    def health_check():
        db_ok = False
        db_dialect = engine.dialect.name
        try:
            with engine.connect() as conn:
                conn.execute(text("SELECT 1"))
            db_ok = True
        except Exception:
            db_ok = False
        return {
            "status": "success" if db_ok else "degraded",
            "message": "Tulsi Mart API Healthy" if db_ok else "Tulsi Mart API Degraded",
            "service": settings.PROJECT_NAME,
            "environment": settings.ENVIRONMENT,
            "database": {"connected": db_ok, "dialect": db_dialect, "initialized": _db_initialized},
            "redis": redis_client.get_status()
        }

    @app.head("/health", include_in_schema=False)
    def health_check_head():
        return health_check()

    return app


app = create_application()

if __name__ == "__main__":
    import uvicorn
    uvicorn.run(
        "app.main:app",
        host=os.getenv("HOST", settings.HOST),
        port=int(os.getenv("PORT", settings.PORT)),
        reload=settings.is_dev
    )
