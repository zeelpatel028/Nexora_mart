# Tulsi Mart — Store Isolation & Authorization Security Report

**Enforcement Architecture**:
1. **Authentication Dependency**: Extracts authenticated `user_id`, `store_id`, and authoritative `store.store_type` strictly from the database via verified JWT bearer token (frontend-supplied `store_id` or `store_type` route hints are never trusted for authorization).
2. **Store Type Guard (`require_store_type`)**: Rejects requests when a merchant of store type `A` (e.g., `bookstore` or `grocery`) invokes an API router belonging to store type `B` (e.g., `clothing`) with HTTP `403 Forbidden`.
3. **Tenant Row Ownership Filtering**: Every query in `StoreQueries` and store services filters by `Model.store_id == store.id` and `is_deleted == False`, returning HTTP `404 Not Found` for another store's record IDs.
4. **Physical Table Separation**: All 8 stores persist business data inside independent `<store>_*` tables.

---

## 1. Executed Isolation Test Cases

| Test Case ID | Scenario Tested | Actor Store / Tenant | Target Store / Record | Expected Response | Observed Response | Status |
|---|---|---|---|---|---|---|
| `ISO-01` | Cross-store-type product create | Bookstore Merchant A | `POST /api/v1/clothing/product` | HTTP `403 Forbidden` | HTTP `403 Forbidden` (`test_05`) | **PASS** |
| `ISO-02` | Cross-store-type product list (Live Axios) | Grocery Merchant | `GET /api/v1/bookstore/product` | HTTP `403 Forbidden` | HTTP `403 Forbidden` (`FE-ISO-01`) | **PASS** |
| `ISO-03` | Cross-store-type billing access | Bookstore Merchant A | `GET /api/v1/grocery/home/overview` | HTTP `403 Forbidden` | HTTP `403 Forbidden` (`test_05`) | **PASS** |
| `ISO-04` | Same-store-type cross-tenant read | Bookstore Merchant B | Bookstore Merchant A's product ID (`GET /api/v1/bookstore/product/{id}`) | HTTP `404 Not Found` | HTTP `404 Not Found` (`test_05`) | **PASS** |
| `ISO-05` | Same-store-type cross-tenant update | Bookstore Merchant B | Bookstore Merchant A's customer ID (`PUT /api/v1/bookstore/customer/{id}`) | HTTP `404 Not Found` | HTTP `404 Not Found` (`test_05`) | **PASS** |
| `ISO-06` | Same-store-type cross-tenant delete | Bookstore Merchant B | Bookstore Merchant A's supplier ID (`DELETE /api/v1/bookstore/supplier/{id}`) | HTTP `404 Not Found` | HTTP `404 Not Found` (`test_05`) | **PASS** |
| `ISO-07` | List isolation verification | Bookstore Merchant B | `GET /api/v1/bookstore/product` | `total == 0`, zero rows from Merchant A | `total == 0`, empty items list (`test_05`) | **PASS** |
| `ISO-08` | Unauthenticated / forged token access | Missing / Invalid Bearer JWT | Protected `/api/v1/medical/product`, `/auth/me` | HTTP `401 Unauthorized` | HTTP `401 Unauthorized` (`test_06`, `test_03`) | **PASS** |
| `ISO-09` | Multi-store analytics cache isolation | Merchant Store 1 vs Store 2 | `/api/reports/sales-analytics` | Distinct cache keys per `(store_id, days)` | Passed zero-leakage test (`Suite 7`, `Suite 2`) | **PASS** |
| `ISO-10` | Revoked JWT after logout | Logged-out Merchant | `GET /api/auth/me` with revoked token | HTTP `401 Unauthorized` | HTTP `401 Unauthorized` (`test_03`) | **PASS** |
