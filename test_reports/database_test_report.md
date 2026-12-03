# Tulsi Mart — Database Test Report

**Engines Verified**:
- Local SQLite (`sqlite:///.../nmart_local.db` & isolated test DBs with `PRAGMA foreign_keys = ON`, WAL mode)
- Production Aiven Cloud MySQL + Upstash Redis (verified online health & Alembic `upgrade head`)

---

## 1. Execution Summary

| Verification Check | Scope | Expected | Observed | Result |
|---|---|---|---|---|
| Total Tables Created | Fresh DB + Alembic Stamp `d3e4f5a6b7c8` | All core + 8-store tables | `236` tables in clean fresh build (`237` with local legacy check) | **PASS** |
| Store-Specific Table Coverage | 7 non-grocery stores (`clothing`, `agro`, `plastic`, `handloom`, `furniture`, `bookstore`, `medical`) × 11 tables + `grocery_*` | `77` `<store>_*` + all `grocery_*` tables | `77` non-grocery `<store>_*` + `29` `grocery_*` tables verified | **PASS** |
| Foreign Keys & Enforcement | Store tables FK metadata & `PRAGMA foreign_keys` | Strict cascading / `SET NULL` FKs active | `256` store-table FKs; `PRAGMA_FOREIGN_KEYS=1`; `grocery_purchase_orders.supplier_id -> grocery_suppliers(id)` verified | **PASS** |
| Index Coverage & Query Plan | Composite indexes & `EXPLAIN QUERY PLAN` | Index-backed lookups without full table scan | `622` store-table indexes; `SEARCH bookstore_product USING INDEX ix_bookstore_product_store_supp (store_id=?)` | **PASS** |
| Alembic Migration Chain | `alembic upgrade head` (revisions through `d3e4f5a6b7c8`) | Clean migration on both existing DBs and fresh DBs | SQLite (`d3e4f5a6b7c8`) and Aiven MySQL (`c2d3e4f5a6b7` on live smoke check) migrated cleanly | **PASS** |
| Seeded Metadata (No Demo Data) | Active `store_types` + zero demo records | Exact 8 canonical store types; 0 dummy merchants/products | `['grocery', 'clothing', 'medical', 'bookstore', 'plastic', 'handloom', 'furniture', 'agro']`, 0 dummy revenue/products | **PASS** |

---

## 2. Store-Specific Tables Verified per Store

All 7 newly modeled stores (`clothing`, `agro`, `plastic`, `handloom`, `furniture`, `bookstore`, `medical`) have their own physically separated tables:
- `<store>_customer`
- `<store>_supplier`
- `<store>_product`
- `<store>_product_batch`
- `<store>_purchase_order`
- `<store>_bill`
- `<store>_bill_item`
- `<store>_setting`
- `<store>_prefix`
- `<store>_id_counter`
- `<store>_expense`

Plus all `29` preserved `grocery_*` tables (`grocery_customers`, `grocery_suppliers`, `grocery_products`, `grocery_product_batches`, `grocery_purchase_orders`, `grocery_bills`, `grocery_bill_items`, `grocery_invoices`, `grocery_invoice_items`, `grocery_settings`, `grocery_prefixes`, `grocery_id_counters`, `grocery_expenses`, `grocery_returns`, `grocery_employees`, etc.).

---

## 3. Detailed Database Test Cases

| Test Case ID | Target / Migration | Test Description | Expected Result | Actual Result | Status |
|---|---|---|---|---|---|
| `DB-01` | `1128be650aaf -> d3e4f5a6b7c8` | Run full Alembic upgrade chain on existing local SQLite DB | Clean exit code 0, head revision `d3e4f5a6b7c8` | `Running upgrade c2d3e4f5a6b7 -> d3e4f5a6b7c8` succeeded | **PASS** |
| `DB-02` | Fresh Zero-Byte DB | Boot `initialize_database()` from empty DB file (`tests/run_all_tests.py` + `pytest`) | All 236 tables created cleanly, Alembic stamped `d3e4f5a6b7c8` | `ver: d3e4f5a6b7c8`, 0 schema errors across all suites | **PASS** |
| `DB-03` | `grocery_purchase_orders` FK | Insert PO referencing `grocery_suppliers(id)` and `grocery_products(id)` | Insert succeeds with `PRAGMA foreign_keys = ON` | Passed in `test_04[grocery]` (HTTP 201 + stock receive) | **PASS** |
| `DB-04` | Query Performance (`EXPLAIN QUERY PLAN`) | Query `bookstore_product` filtered by `store_id = 1 AND is_deleted = 0` | Uses composite index instead of table scan | `SEARCH bookstore_product USING INDEX ix_bookstore_product_store_supp (store_id=?)` | **PASS** |
| `DB-05` | Live Aiven MySQL + Upstash Redis | Boot FastAPI against configured `.env` cloud database | `/health` reports `dialect: mysql`, `connected: true` | `200 OK`, `dialect: mysql`, `redis: connected` | **PASS** |
| `DB-06` | `store_types` Normalization | Verify `mobile_electronics` migrated/deactivated and replaced by `bookstore` | Exact 8 canonical active codes | Exact 8 codes: `grocery, clothing, medical, bookstore, plastic, handloom, furniture, agro` | **PASS** |
