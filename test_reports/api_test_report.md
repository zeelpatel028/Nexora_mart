# Tulsi Mart — API Integration Test Report

**Base Prefixes**: `/api/auth/*`, `/api/store-types`, `/api/stores/*`, `/api/v1/<store>/*` (for all 8 canonical stores), plus preserved `/api/<store>/*` and `/api/*` aliases.  
**Clients Verified**: FastAPI `TestClient`, Node `axios` live client against `uvicorn` (`:8765`), and Mobile endpoint verifier against `uvicorn` (`:8766`).

---

## 1. Execution Summary

| Endpoint Group | Stores Covered | Methods Verified | Auth / Isolation | Result |
|---|---|---|---|---|
| Health & Store Types | System | `GET /`, `GET /health`, `GET /api/store-types` | Public health & 8 canonical types | **PASS** |
| Authentication & Security | Common | `POST /register`, `/login`, `/refresh`, `/logout`, `GET /me` | JWT Bearer, 3-attempt lockout (`429`), blacklist on logout | **PASS** |
| Home (`/<store>/home`) | All 8 Stores | `GET /overview` | JWT + `require_store_type(<store>)` | **PASS** |
| Customer (`/<store>/customer`) | All 8 Stores | `GET`, `POST`, `GET /{id}`, `PUT /{id}`, `DELETE /{id}`, `POST /{id}/payment`, `GET /{id}/statement/pdf`, `GET /dashboard` | Store ownership + PDF streaming | **PASS** |
| Supplier & PO (`/<store>/supplier`) | All 8 Stores | `GET`, `POST`, `GET /{id}`, `PUT /{id}`, `DELETE /{id}`, `GET /orders`, `POST /orders`, `POST /orders/{id}/receive`, `POST /orders/{id}/pay` | Store ownership + atomic stock increase | **PASS** |
| Product (`/<store>/product`) | All 8 Stores | `GET /form-config`, `GET`, `POST`, `GET /{id}`, `PUT /{id}`, `DELETE /{id}`, plus `/api/<store>/products` | Search, Filter, Sort, Pagination (`page`/`limit`) | **PASS** |
| Billing (`/<store>/bill`) | All 8 Stores | `POST /make-bill`, `GET /invoices`, `GET /invoices/{id}`, `GET /invoices/{id}/pdf` | Walk-in/Khata, GST breakdown, Idempotency key, Insufficient stock `400` | **PASS** |
| Setting (`/<store>/setting`) | All 8 Stores | `GET`, `PUT` | Per-store theme, language, prefix & template config | **PASS** |
| Report (`/<store>/report`) | All 8 Stores | `GET /sales?days=7`, `GET /inventory-valuation` | SQL-aggregated totals without N+1 queries | **PASS** |

---

## 2. Detailed API Verification Matrix (`test_all_8_stores_e2e.py` + Live Uvicorn Runs)

| Test Case ID | Store | Endpoint | HTTP Method | Expected Status | Actual Status | Verified Payload / Behavior | Status |
|---|---|---|---|---:|---:|---|---|
| `API-01` | Common | `/api/auth/register` | `POST` | 201 | 201 | Creates user, store, JWT + refresh token across all 8 `store_type_code` values | **PASS** |
| `API-02` | Common | `/api/auth/login` (wrong pwd x3 + x4) | `POST` | 401 -> 429 | 401 -> 429 | Locks login for 600s after 3 wrong attempts with `Retry-After` | **PASS** |
| `API-03` | Common | `/api/auth/refresh` & `/logout` | `POST` | 200 | 200 | Rotates JWT access token; blacklists old token on logout (`401` afterward) | **PASS** |
| `API-04` | All 8 | `/api/v1/<store>/home/overview` | `GET` | 200 | 200 | Initial merchant store returns `total_revenue=0`, `total_products=0` (no demo data) | **PASS** |
| `API-05` | All 8 | `/api/v1/<store>/supplier` | `POST` / `GET` | 201 / 200 | 201 / 200 | Creates supplier with atomic code; `search=` & `page=1&limit=10` filters accurately | **PASS** |
| `API-06` | All 8 | `/api/v1/<store>/customer` | `POST` / `GET` | 201 / 200 | 201 / 200 | Creates customer; pagination & search return exact `total=1` | **PASS** |
| `API-07` | All 8 | `/api/v1/<store>/product` | `POST` / `PUT` / `GET` / `DELETE` | 201 / 200 | 201 / 200 | Stores custom attributes (`isbn`/`author` for bookstore, etc.), updates price, soft-deletes | **PASS** |
| `API-08` | All 8 | `/api/v1/<store>/supplier/orders` & `/receive` & `/pay` | `POST` | 201 / 200 | 201 / 200 | Places PO -> receiving adds `+10` stock (`20->30`) -> payment marks `paid` | **PASS** |
| `API-09` | All 8 | `/api/v1/<store>/bill/make-bill` (idempotent + khata + invalid qty) | `POST` | 201 / 400 | 201 / 400 | Reusing `idempotency_key` avoids double deduction; qty `999` returns HTTP 400 | **PASS** |
| `API-10` | All 8 | `/api/v1/<store>/customer/{id}/payment` & `/statement/pdf` | `POST` / `GET` | 200 | 200 | Settles Khata invoice (`bills_settled=1`); returns `application/pdf` stream | **PASS** |
| `API-11` | All 8 | `/api/v1/<store>/setting` | `GET` / `PUT` | 200 | 200 | Persists theme (`dark`) and language (`hi`) per store | **PASS** |
| `API-12` | All 8 | `/api/v1/<store>/report/sales` & `/inventory-valuation` | `GET` | 200 | 200 | Returns accurate SQL-aggregated `total_revenue=700.0` & `total_products=1` | **PASS** |
| `API-13` | All 8 | `/api/<store>/products` (Mobile legacy paths) | `GET` | 200 | 200 | All 7 store product endpoints + bookstore `/v1/bookstore/product` returned 200 OK | **PASS** |
