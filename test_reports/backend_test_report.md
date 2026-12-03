# Tulsi Mart — Backend Test Report

**Environment**: Python 3.13.7, FastAPI 0.162.0, Starlette 1.10.0, SQLAlchemy 2.x, Pytest 9.2.0 (`FastAPI TestClient`)  
**Scope**: Application startup, health check, authentication lifecycle, all 8 store-wise modules (`home`, `customer`, `supplier`, `product`, `bill`, `setting`, `report`), backward-compatible legacy suites, and validation/error handling.

---

## 1. Execution Summary

| Suite / Command | Scope Covered | Executed Cases | Passed | Failed | Skipped | Duration | Result |
|---|---|---:|---:|---:|---:|---:|---|
| `pytest tests/test_all_8_stores_e2e.py -v` | Startup, DB, Auth, All 8 Stores E2E CRUD + Billing + Reports, Isolation, Validation | 13 | 13 | 0 | 0 | 23.44s | **PASS** |
| `python tests/run_all_tests.py` | 8 Multi-Store Security, Cache, Auth, Prefix & Orders Suites | 8 suites | 8 | 0 | 0 | — | **PASS** |
| `python tests/test_grocery_store_apis.py` | Legacy `/api/v1/grocery/*` Products, Suppliers, POs, Billing, Khata, Dashboard | 7 | 7 | 0 | 0 | 4.58s | **PASS** |
| `python tests/test_http_e2e_verification.py` | Route ordering (no shadowing), Middleware stack, Security & SQL Index checks | 1 suite | 1 | 0 | 0 | `28.2ms` | **PASS** |
| `python tests/test_store_info_and_invoice_templates.py` | Store profile (`business_type`, `logo`) & GST invoice template persistence | 2 | 2 | 0 | 0 | 3.48s | **PASS** |
| Live Aiven MySQL + Upstash Redis Smoke Check | `/health` & Alembic upgrade (`b1c2d3e4f5a6 -> c2d3e4f5a6b7`) | 1 | 1 | 0 | 0 | 11.87s | **PASS** |

---

## 2. Detailed Test Cases (`tests/test_all_8_stores_e2e.py` & Core Suites)

| Test Case ID | Store Name | Module | Test Description | Expected Result | Actual Result | Status |
|---|---|---|---|---|---|---|
| `BE-01` | Common | Startup & Health | Verify FastAPI `GET /` and `GET /health` startup connectivity | HTTP 200, `"Tulsi Mart API Running"`, DB connected | HTTP 200, `database.connected=True`, `initialized=True` | **PASS** |
| `BE-02` | Common | Schema & Metadata | Verify 8 canonical active `store_types` (`grocery`..`medical`), `<store>_*` tables, FKs, indexes | 8 active canonical store types; zero legacy `mobile_electronics` | Exact 8 canonical types & all 77 non-grocery + grocery tables present | **PASS** |
| `BE-03` | Common | Authentication | Register -> login -> `/auth/me` -> 3 wrong passwords -> 4th locked (`429`) -> `/auth/refresh` -> `/auth/logout` | Strict `429` lockout (`600s`), JWT rotation & refresh revocation | Locked on 4th failed attempt (`429`), refresh rotated cleanly | **PASS** |
| `BE-04-GRO` | Grocery Store | All 7 Modules | Empty-store zero metrics, Supplier/Customer/Product CRUD, Search/Sort/Page, PO Receive/Pay, Walk-in & Khata Bills, PDFs, Settings, Reports, Soft Delete | Full CRUD + FEFO/Stock `-5` + Tax calc + Revenue `700.0` + PDFs | All assertions passed (HTTP 200/201/400 as expected) | **PASS** |
| `BE-04-CLO` | Clothing Store | All 7 Modules | Same full 7-module E2E lifecycle on `clothing_*` tables | Isolated `clothing_*` CRUD, billing, GST, PDF, settings, reports | All assertions passed (`_PRD_` code, stock `30->25`, rev `700.0`) | **PASS** |
| `BE-04-AGR` | Agro Store | All 7 Modules | Same full 7-module E2E lifecycle on `agro_*` tables | Isolated `agro_*` CRUD, billing, GST, PDF, settings, reports | All assertions passed | **PASS** |
| `BE-04-PLS` | Plastic Store | All 7 Modules | Same full 7-module E2E lifecycle on `plastic_*` tables | Isolated `plastic_*` CRUD, billing, GST, PDF, settings, reports | All assertions passed | **PASS** |
| `BE-04-HND` | Handloom Store | All 7 Modules | Same full 7-module E2E lifecycle on `handloom_*` tables | Isolated `handloom_*` CRUD, billing, GST, PDF, settings, reports | All assertions passed | **PASS** |
| `BE-04-FRN` | Furniture Store | All 7 Modules | Same full 7-module E2E lifecycle on `furniture_*` tables | Isolated `furniture_*` CRUD, billing, GST, PDF, settings, reports | All assertions passed | **PASS** |
| `BE-04-BKS` | Bookstore | All 7 Modules | Same full 7-module E2E lifecycle on `bookstore_*` tables (replacing `mobile_electronics`) | Isolated `bookstore_*` CRUD, ISBN/author attributes, billing, PDF, reports | All assertions passed | **PASS** |
| `BE-04-MED` | Medical Store | All 7 Modules | Same full 7-module E2E lifecycle on `medical_*` tables | Isolated `medical_*` CRUD, billing, GST, PDF, settings, reports | All assertions passed | **PASS** |
| `BE-05` | Cross-Store / Cross-Tenant | Permissions & Ownership | Store type mismatch (`bookstore` token -> `clothing` routes) & same-store cross-owner access | HTTP 403 on store-type mismatch; HTTP 404 on another merchant's record IDs | HTTP 403 across endpoints; HTTP 404 on cross-tenant read/update/delete | **PASS** |
| `BE-06` | Medical Store | Validation & Errors | Missing required fields (`POST /product` `{}`), missing product ID, invalid auth token | HTTP 422 Pydantic error, HTTP 404 not found, HTTP 401 unauthorized | HTTP 422, HTTP 404, HTTP 401 returned consistently | **PASS** |
| `BE-REG-01` | Multi-Store | `tests/run_all_tests.py` | Security, 3-attempt lockout, Cart/Wishlist Redis & in-memory fallback, Returns stock restore | 8 / 8 suites pass cleanly | 8 / 8 suites passed (exit code 0) | **PASS** |
| `BE-REG-02` | Grocery | `tests/test_grocery_store_apis.py` | Legacy `/api/v1/grocery/*` full contract compatibility | 7 / 7 test cases pass | `Ran 7 tests in 4.575s - OK` | **PASS** |
| `BE-REG-03` | Common / Grocery | `tests/test_http_e2e_verification.py` | FastAPI route resolution order & performance SLA (`overview+search+report`) | Pass without route shadowing | Passed (`29.4ms`) | **PASS** |
| `BE-REG-04` | Store Settings | `tests/test_store_info_and_invoice_templates.py` | Store profile update & invoice template selection persistence | 2 / 2 test cases pass | `Ran 2 tests in 3.322s - OK` | **PASS** |

---

## 3. Issues Discovered & Resolved During Testing

1. **Duplicate Startup DDL Execution**: Added thread lock & idempotency guard (`_db_init_lock` / `_db_initialized`) in `app/main.py` and fixed `test_01` startup health check to eliminate concurrent Alembic DDL races.
2. **Cold-Start Seeding Race (`Uvicorn`)**: Added on-demand seeding guard in `GET /api/store-types` and `AuthService.resolve_store_type` if `store_types` is empty during background startup seeding.
3. **`grocery_purchase_orders` SQLite FK Constraint**: Added Alembic revision `d3e4f5a6b7c8_fix_sqlite_grocery_po_supplier_fk.py` so SQLite cleanly references `grocery_suppliers(id)` instead of legacy `suppliers(id)` and syncs legacy columns (`product_alerts.expiry_date`, `product_clothing_details.color`).
4. **Customer Khata Statement PDF Signature**: Fixed argument passing in `StoreModuleService.generate_customer_statement_pdf` (`app/stores/_base/service.py`) to pass `(customer_data, bills)`.
