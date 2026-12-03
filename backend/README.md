# Tulsi Mart (NMART) Backend API

FastAPI backend providing isolated store-wise RESTful API endpoints for **Tulsi Mart** across 8 store categories:
`grocery`, `clothing`, `agro`, `plastic`, `handloom`, `furniture`, `bookstore`, and `medical`.

## Architecture

- **`app/common/`**: Centralized settings (`config.py`), password/JWT security (`security.py`), store-type permissions (`permissions.py`), exceptions, CORS/security/rate-limit middleware (`middleware.py`), Redis client (`redis_client.py`), cache (`cache.py`), rate limiter (`rate_limiter.py`), ID/PDF/pagination/validation utilities, and system metadata seeding (`seed.py`).
- **`app/auth/`**: Unified JWT authentication, refresh-token rotation, OTP password recovery, rate-limited login protection (`router.py`, `service.py`, `schemas.py`), and consolidated user/store ownership dependencies (`dependencies.py`).
- **`app/database/`**: SQLAlchemy engine, connection pooling, session dependency (`session.py`, `connection.py`), declarative `base.py`, and `migrations/`.
- **`app/models/`**: Core platform ORM models (`User`, `Store`, `StoreType`, etc.).
- **`app/stores/`**: Independent store packages (`grocery`, `clothing`, `agro`, `plastic`, `handloom`, `furniture`, `bookstore`, `medical`), each organized into 7 modules (`home`, `customer`, `supplier`, `product`, `bill`, `setting`, `report`) with dedicated `models.py`, `schemas.py`, `queries.py`, `service.py`, `router.py`, plus store-specific `strategy.py`, `product/rules.py`, and backward-compatible `product/legacy_routes.py` (alongside `_base/`, `_platform/`, and `_legacy/` adapters).
- **`app/api_router.py` & `app/main.py`**: Central router registry (`/api/v1/<store>/*` + backward-compatible routes), CORS, rate limiting, and security middleware.
- **`alembic/`**: Database schema migrations (`alembic upgrade head`).
- **`tests/`**: Pytest + FastAPI `TestClient` suites (`tests/test_all_8_stores_e2e.py`) and integration checks.

## Setup Instructions

1. **Create and activate a virtual environment**:
   ```powershell
   python -m venv .venv
   .venv\Scripts\Activate.ps1
   ```

2. **Install dependencies**:
   ```powershell
   pip install -r requirements.txt
   ```

3. **Configure environment variables**:
   ```powershell
   copy .env.example .env
   ```

4. **Apply database migrations**:
   ```powershell
   alembic upgrade head
   ```

5. **Run the development server**:
   ```powershell
   uvicorn app.main:app --reload --port 8000
   ```

6. **Run automated tests**:
   ```powershell
   pytest tests/test_all_8_stores_e2e.py -v
   ```

7. **API Documentation**:
   - Swagger Interactive UI: `http://localhost:8000/docs`
   - ReDoc UI: `http://localhost:8000/redoc`
