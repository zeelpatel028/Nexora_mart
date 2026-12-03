# Tulsi Mart — Frontend Test Report

**Application**: React 19 + Vite 8 + Axios (`d:\Nexora\Nmart\frontend`)  
**Verification Method**: Static analysis (`npm run lint` / `oxlint`), production bundle build (`npm run build` / `vite build`), and live HTTP end-to-end integration against FastAPI + Uvicorn (`127.0.0.1:8765`) using `axios`.

---

## 1. Execution Summary

| Check / Suite | Scope | Executed | Passed | Failed | Duration / Output | Result |
|---|---|---:|---:|---:|---|---|
| `npm run lint` (`oxlint`) | 294 source files across `src/` | 294 files | 294 | 0 | `0 errors` (34 pre-existing hook/react-compiler warnings in legacy files), `369ms` | **PASS** |
| `npm run build` (`vite build`) | Full production ES bundle + CSS + chunks | 358 modules | 358 | 0 | Built cleanly to `dist/` in `1.04s` | **PASS** |
| Live Axios Integration (`test_frontend_api_live.mjs`) | Health, 8 store types, JWT register/refresh, zero-data check, CRUD/bill/report across 8 stores, 403/422 errors | 36 | 36 | 0 | `total=36 passed=36 failed=0` | **PASS** |

---

## 2. Detailed Test Cases

| Test Case ID | Store Name | Module | Test Description | Endpoint / Artifact | Expected Result | Actual Result | Status |
|---|---|---|---|---|---|---|---|
| `FE-LINT-01` | All | Build & Static Analysis | Run `oxlint` across entire `frontend/src` tree | `npm run lint` | 0 syntax/import/error violations | `Found 34 warnings and 0 errors` (369ms) | **PASS** |
| `FE-BUILD-01` | All | Vite Production Build | Compile `App.jsx`, `stores/*`, `api/client.js`, `auth/*` | `npm run build` | Clean production build with 0 errors | `358 modules transformed`, `built in 1.04s` | **PASS** |
| `FE-01` | Common | Health Connectivity | Axios GET `/health` with CORS Origin `localhost:5173` | `GET /health` | HTTP 200, DB connected | HTTP 200, DB initialized | **PASS** |
| `FE-02` | Common | Store Registry | Fetch canonical store types for registration dropdown | `GET /api/store-types` | 8 canonical stores including `bookstore` | `grocery,clothing,medical,bookstore,plastic,handloom,furniture,agro` | **PASS** |
| `FE-REG-*` | All 8 Stores | Auth Registration | Register 1 merchant per store (`grocery`..`medical`) | `POST /api/auth/register` | HTTP 201 + JWT access & refresh tokens | 8 / 8 returned HTTP 201 + tokens | **PASS** |
| `FE-REF-*` | All 8 Stores | Token Refresh | Refresh access token via centralized refresh flow | `POST /api/auth/refresh` | HTTP 200 + rotated `access_token` | 8 / 8 returned HTTP 200 + new JWT | **PASS** |
| `FE-HOME-*` | All 8 Stores | Home Dashboard | Verify newly registered stores start with zero data (no dummy data) | `GET /api/v1/<store>/home/overview` | HTTP 200, `total_revenue === 0`, `total_products === 0` | 8 / 8 returned exact `0` baseline metrics | **PASS** |
| `FE-CRUD-*` | All 8 Stores | Customer/Product/Bill/Report | Create Customer -> Create Product -> Make Khata Bill -> Verify Sales Report | `POST /customer`, `/product`, `/bill/make-bill`, `GET /report/sales` | HTTP 201 create chain + `total_revenue === 200` | 8 / 8 completed full chain with `rev=200` | **PASS** |
| `FE-ISO-01` | Cross-Store | Route / Auth Isolation | Send Grocery JWT token to Bookstore product API | `GET /api/v1/bookstore/product` | HTTP 403 Forbidden | HTTP 403 returned | **PASS** |
| `FE-VAL-01` | Medical | Form / Payload Validation | Submit empty customer payload to `/api/v1/medical/customer` | `POST /api/v1/medical/customer` | HTTP 422 Unprocessable Entity | HTTP 422 returned | **PASS** |

---

## 3. Architectural Verification

- **Centralized API Client**: Verified `src/api/client.js`, `src/api/endpoints.js`, `src/api/auth.api.js`, `src/api/apiHandlers.js`, and `src/config/environment.js` handle `401`, `403`, `404`, `422`, `429`, `500`, token refresh queueing, and in-flight GET request deduplication.
- **No Dummy Fallbacks**: Verified `AnalyticsDashboardView.jsx` no longer falls back to hardcoded revenue/sales/stock figures when API calls return empty/zero values.
- **Store Module Structure**: All 8 stores (`grocery`, `clothing`, `agro`, `plastic`, `handloom`, `furniture`, `bookstore`, `medical`) contain dedicated `{home, customer, supplier, product, bill, setting, report}` modules wired through `src/stores/storeResolver.js`.
