"""
Comprehensive Pytest + FastAPI TestClient End-to-End Test Suite
Covers:
- Application startup & health check
- All 8 canonical store types (grocery, clothing, agro, plastic, handloom, furniture, bookstore, medical)
- Auth lifecycle (register, empty-store verification, login, 3-attempt lockout 429, refresh, logout)
- Full CRUD, Search, Filter, Sort, Pagination, Billing (Walk-in & Khata + GST + Idempotency),
  Purchase Orders, Settings, Prefixes, and Reports across ALL 8 stores
- Cross-store type isolation (403) & Cross-tenant ownership isolation (404)
- Database table naming, foreign keys, and index verification
"""
import datetime
import time
import pytest
from fastapi.testclient import TestClient
from sqlalchemy import inspect

from app.main import app, initialize_database
from app.stores._platform.database import engine, SessionLocal
from app.stores._platform.store_type_model import StoreType
from app.auth.rate_limiter import RateLimiterService

ALL_8_STORES = [
    ("grocery", "Grocery Store", {"net_weight": "1kg"}),
    ("clothing", "Clothing Store", {"size": "L", "color": "Navy Blue", "fabric": "Cotton"}),
    ("agro", "Agro Store", {"product_type": "Seeds", "target_crop": "Wheat"}),
    ("plastic", "Plastic Store", {"plastic_type": "PP", "capacity": "5L"}),
    ("handloom", "Handloom Store", {"weave_type": "Banarasi", "color": "Crimson"}),
    ("furniture", "Furniture Store", {"material": "Teak Wood", "dimensions": "72x36x30"}),
    ("bookstore", "Bookstore", {"author": "R.K. Narayan", "publisher": "Penguin", "isbn": "978-0-14-344229-5"}),
    ("medical", "Medical / Pharmacy Store", {"manufacturer": "Cipla", "batch_number": "MED-01"}),
]


@pytest.fixture(scope="module")
def client():
    RateLimiterService.reset_all()
    with TestClient(app) as c:
        # Call initialize_database once cleanly inside lock
        initialize_database()
        yield c


def _register_store_owner(client: TestClient, store_code: str, tag: str = "a"):
    RateLimiterService.reset_all()
    ts = int(time.time() * 1000)
    email = f"pytest_{store_code}_{tag}_{ts}@tulsimart.com"
    resp = client.post(
        "/api/auth/register",
        json={
            "firstName": f"{store_code.capitalize()}",
            "surname": "Merchant",
            "email": email,
            "phone": "9876543210",
            "store_type_code": store_code,
            "store_name": f"Tulsi {store_code.capitalize()} {tag.upper()}",
            "password": "Password@123",
        },
    )
    assert resp.status_code == 201, f"Register failed for {store_code}: {resp.text}"
    data = resp.json()
    return {
        "email": email,
        "password": "Password@123",
        "token": data["access_token"],
        "refresh_token": data["refresh_token"],
        "user": data["user"],
        "store": data["store"],
        "headers": {"Authorization": f"Bearer {data['access_token']}"},
    }


def test_01_startup_and_health(client: TestClient):
    res = client.get("/health")
    assert res.status_code == 200
    body = res.json()
    assert body["status"] == "success"
    assert body["database"]["connected"] is True

    root = client.get("/")
    assert root.status_code == 200
    assert "Tulsi Mart" in root.json()["message"]


def test_02_database_tables_naming_fks_and_indexes():
    insp = inspect(engine)
    tables = set(insp.get_table_names())

    # Verify exactly 8 active canonical store types
    db = SessionLocal()
    try:
        active_types = db.query(StoreType).filter(StoreType.is_active == True).all()
        codes = sorted(st.code for st in active_types)
        assert codes == sorted([s[0] for s in ALL_8_STORES]), f"Got store types: {codes}"
    finally:
        db.close()

    # Verify grocery tables & all 7 other store-specific tables exist with FKs and indexes
    for store_key in ("clothing", "agro", "plastic", "handloom", "furniture", "bookstore", "medical"):
        for suffix in ("customer", "supplier", "product", "bill", "bill_item", "setting", "purchase_order"):
            tname = f"{store_key}_{suffix}"
            assert tname in tables, f"Missing table {tname}"
            fks = insp.get_foreign_keys(tname)
            assert len(fks) >= 1, f"Missing foreign keys on {tname}"
            idxs = insp.get_indexes(tname)
            assert len(idxs) >= 1, f"Missing indexes on {tname}"

    for g_tbl in ("grocery_customers", "grocery_suppliers", "grocery_products", "grocery_bills", "grocery_settings"):
        assert g_tbl in tables, f"Missing grocery table {g_tbl}"


def test_03_auth_lifecycle_lockout_refresh_logout(client: TestClient):
    acct = _register_store_owner(client, "bookstore", "auth")

    # 1. /auth/me returns real store & bookstore storeTypeCode
    me = client.get("/api/auth/me", headers=acct["headers"])
    assert me.status_code == 200
    assert me.json()["storeTypeCode"] == "bookstore"

    # 2. Unauthenticated rejected with 401
    unauth = client.get("/api/v1/bookstore/product")
    assert unauth.status_code == 401

    # 3. 3 wrong login attempts trigger 429 lockout
    RateLimiterService.reset_all()
    for i in range(2):
        bad = client.post("/api/auth/login", json={"email": acct["email"], "password": "WrongPassword1!"})
        assert bad.status_code == 401
    locked = client.post("/api/auth/login", json={"email": acct["email"], "password": "WrongPassword1!"})
    assert locked.status_code == 429

    # Reset lockout and verify clean login + refresh + logout
    RateLimiterService.reset_all()
    ok = client.post("/api/auth/login", json={"email": acct["email"], "password": acct["password"]})
    assert ok.status_code == 200
    rt = ok.json()["refresh_token"]

    ref = client.post("/api/auth/refresh", json={"refresh_token": rt})
    assert ref.status_code == 200
    new_access = ref.json()["access_token"]

    out = client.post("/api/auth/logout", headers={"Authorization": f"Bearer {new_access}"})
    assert out.status_code == 200


@pytest.mark.parametrize("store_code,store_label,attrs", ALL_8_STORES)
def test_04_all_8_stores_full_crud_billing_reports(client: TestClient, store_code: str, store_label: str, attrs: dict):
    acct = _register_store_owner(client, store_code, "crud")
    hdrs = acct["headers"]
    base = f"/api/v1/{store_code}"

    # 1. Fresh registration MUST start with an empty store (no demo data)
    home0 = client.get(f"{base}/home/overview", headers=hdrs)
    assert home0.status_code == 200, home0.text
    hdata0 = home0.json()
    assert hdata0["total_products"] == 0
    assert hdata0["total_customers"] == 0
    assert hdata0["total_suppliers"] == 0
    assert hdata0["total_bills_count"] == 0
    assert hdata0["total_revenue"] == 0.0

    # 2. Supplier CRUD + Search + Pagination
    supp_res = client.post(
        f"{base}/supplier",
        headers=hdrs,
        json={
            "store_name": f"{store_code.title()} Distributors",
            "seller_name": "Rameshbhai",
            "phone": "9825012345",
            "address": "Ahmedabad",
        },
    )
    assert supp_res.status_code == 201, supp_res.text
    supp_id = supp_res.json()["id"]

    supp_list = client.get(f"{base}/supplier?search=Rameshbhai&page=1&limit=10", headers=hdrs)
    assert supp_list.status_code == 200
    assert supp_list.json()["total"] == 1

    # 3. Customer CRUD + Search
    cust_res = client.post(
        f"{base}/customer",
        headers=hdrs,
        json={"name": "Kiran Patel", "phone": "9898011223", "address": "Navrangpura"},
    )
    assert cust_res.status_code == 201, cust_res.text
    cust_id = cust_res.json()["id"]

    cust_list = client.get(f"{base}/customer?search=Kiran&page=1&limit=10", headers=hdrs)
    assert cust_list.status_code == 200
    assert cust_list.json()["total"] == 1

    # 4. Product Form Config + Create + Read + Update + Search + Filter + Sort + Pagination
    fcfg = client.get(f"{base}/product/form-config", headers=hdrs)
    assert fcfg.status_code == 200
    assert fcfg.json()["code"] == store_code

    prod_res = client.post(
        f"{base}/product",
        headers=hdrs,
        json={
            "name": f"{store_code.title()} Flagship Item",
            "supplier_id": supp_id,
            "purchase_price_with_tax": 100.0,
            "purchase_gst_rate": 5.0,
            "purchase_unit": "Piece",
            "selling_price_with_tax": 126.0,
            "selling_unit": "Piece",
            "selling_gst_rate": 5.0,
            "available_stock": 20.0,
            "low_stock_enabled": True,
            "low_stock_qty": 5.0,
            "expiry_alert_enabled": False,
            "attributes": attrs,
        },
    )
    assert prod_res.status_code == 201, prod_res.text
    prod_id = prod_res.json()["id"]
    assert "_PRD_" in prod_res.json()["product_code"]

    upd_prod = client.put(
        f"{base}/product/{prod_id}",
        headers=hdrs,
        json={"selling_price_with_tax": 140.0},
    )
    assert upd_prod.status_code == 200
    assert upd_prod.json()["selling_price_with_tax"] == 140.0

    plist = client.get(f"{base}/product?search=Flagship&sort_by=name&sort_order=asc&page=1&limit=10", headers=hdrs)
    assert plist.status_code == 200
    assert plist.json()["total"] == 1

    # 5. Purchase Order Place -> Receive -> Pay
    po_res = client.post(
        f"{base}/supplier/orders",
        headers=hdrs,
        json={"supplier_id": supp_id, "product_id": prod_id, "qty": 10.0, "unit": "Piece", "purchase_price": 95.0},
    )
    assert po_res.status_code == 201, po_res.text
    po_id = po_res.json()["id"]

    recv_res = client.post(f"{base}/supplier/orders/{po_id}/receive", headers=hdrs, json={})
    assert recv_res.status_code == 200
    assert recv_res.json()["available_stock"] == 30.0

    pay_po = client.post(f"{base}/supplier/orders/{po_id}/pay", headers=hdrs, json={"payment_method": "UPI"})
    assert pay_po.status_code == 200
    assert pay_po.json()["payment_status"] == "paid"

    # 6. Billing: Walk-in (paid) + Idempotency + Khata (unpaid -> settle) + PDF
    idem_key = f"idem-{store_code}-{int(time.time()*1000)}"
    bill_payload = {
        "customer_type": "walk_in",
        "walk_in_name": "Walkin Buyer",
        "payment_method": "CASH",
        "idempotency_key": idem_key,
        "items": [
            {
                "product_id": prod_id,
                "product_name": f"{store_code.title()} Flagship Item",
                "price_with_tax": 140.0,
                "gst_rate": 5.0,
                "unit": "Piece",
                "qty": 2.0,
            }
        ],
    }
    b1 = client.post(f"{base}/bill/make-bill", headers=hdrs, json=bill_payload)
    assert b1.status_code == 201, b1.text
    assert b1.json()["grand_total"] == 280.0
    assert b1.json()["payment_status"] == "paid"
    assert b1.json()["total_tax"] > 0

    # Duplicate idempotency_key must NOT deduct stock again
    b1_dup = client.post(f"{base}/bill/make-bill", headers=hdrs, json=bill_payload)
    assert b1_dup.status_code == 201
    assert b1_dup.json()["id"] == b1.json()["id"]

    # Khata bill -> unpaid -> settle via customer payment
    b2 = client.post(
        f"{base}/bill/make-bill",
        headers=hdrs,
        json={
            "customer_type": "khata",
            "customer_id": cust_id,
            "payment_method": "KHATA",
            "items": [
                {
                    "product_id": prod_id,
                    "product_name": f"{store_code.title()} Flagship Item",
                    "price_with_tax": 140.0,
                    "gst_rate": 5.0,
                    "unit": "Piece",
                    "qty": 3.0,
                }
            ],
        },
    )
    assert b2.status_code == 201
    assert b2.json()["payment_status"] == "unpaid"
    assert b2.json()["grand_total"] == 420.0

    # Stock: 30 - 2 - 3 = 25
    p_after = client.get(f"{base}/product/{prod_id}", headers=hdrs)
    assert p_after.json()["available_stock"] == 25.0

    # Insufficient stock rejected with 400
    bad_bill = client.post(
        f"{base}/bill/make-bill",
        headers=hdrs,
        json={
            "customer_type": "walk_in",
            "items": [
                {
                    "product_id": prod_id,
                    "product_name": "Too Many",
                    "price_with_tax": 140.0,
                    "gst_rate": 5.0,
                    "qty": 999.0,
                }
            ],
        },
    )
    assert bad_bill.status_code == 400

    # Settle khata bill
    settle = client.post(f"{base}/customer/{cust_id}/payment", headers=hdrs, json={"amount": 420.0, "payment_method": "UPI"})
    assert settle.status_code == 200
    assert settle.json()["bills_settled"] == 1

    # Invoice PDF & Statement PDFs
    pdf_bill = client.get(f"{base}/bill/invoices/{b1.json()['id']}/pdf", headers=hdrs)
    assert pdf_bill.status_code == 200
    assert pdf_bill.headers["content-type"] == "application/pdf"

    pdf_cust = client.get(f"{base}/customer/{cust_id}/statement/pdf", headers=hdrs)
    assert pdf_cust.status_code == 200

    # 7. Settings & Prefixes
    stg = client.get(f"{base}/setting", headers=hdrs)
    assert stg.status_code == 200
    upd_stg = client.put(f"{base}/setting", headers=hdrs, json={"theme": "dark", "language": "hi"})
    assert upd_stg.status_code == 200
    assert upd_stg.json()["theme"] == "dark"

    # 8. Home Overview & Reports
    home1 = client.get(f"{base}/home/overview", headers=hdrs)
    assert home1.status_code == 200
    assert home1.json()["total_bills_count"] == 2
    assert home1.json()["total_revenue"] == 700.0

    rep_sales = client.get(f"{base}/report/sales?days=7", headers=hdrs)
    assert rep_sales.status_code == 200
    assert rep_sales.json()["total_revenue"] == 700.0

    rep_inv = client.get(f"{base}/report/inventory-valuation", headers=hdrs)
    assert rep_inv.status_code == 200
    assert rep_inv.json()["total_products"] == 1

    # 9. Soft deletes
    assert client.delete(f"{base}/product/{prod_id}", headers=hdrs).status_code == 200
    assert client.delete(f"{base}/customer/{cust_id}", headers=hdrs).status_code == 200
    assert client.delete(f"{base}/supplier/{supp_id}", headers=hdrs).status_code == 200


def test_05_cross_store_and_cross_tenant_isolation(client: TestClient):
    bookstore_a = _register_store_owner(client, "bookstore", "iso_a")
    bookstore_b = _register_store_owner(client, "bookstore", "iso_b")
    clothing_c = _register_store_owner(client, "clothing", "iso_c")

    # Bookstore A creates a product & customer
    p_a = client.post(
        "/api/v1/bookstore/product",
        headers=bookstore_a["headers"],
        json={"name": "Clean Code", "selling_price_with_tax": 550.0, "available_stock": 10},
    )
    assert p_a.status_code == 201
    p_a_id = p_a.json()["id"]

    # Same-type different-store tenant B cannot read/update/delete A's product
    assert client.get(f"/api/v1/bookstore/product/{p_a_id}", headers=bookstore_b["headers"]).status_code == 404
    assert client.put(f"/api/v1/bookstore/product/{p_a_id}", headers=bookstore_b["headers"], json={"name": "Hacked"}).status_code == 404
    assert client.delete(f"/api/v1/bookstore/product/{p_a_id}", headers=bookstore_b["headers"]).status_code == 404

    # Different-store-type C (clothing) cannot access ANY bookstore endpoint -> 403 Forbidden
    assert client.get("/api/v1/bookstore/product", headers=clothing_c["headers"]).status_code == 403
    assert client.get("/api/v1/bookstore/home/overview", headers=clothing_c["headers"]).status_code == 403
    assert client.get("/api/v1/grocery/home/overview", headers=clothing_c["headers"]).status_code == 403

    # Bookstore A cannot access clothing endpoints -> 403 Forbidden
    assert client.get("/api/v1/clothing/product", headers=bookstore_a["headers"]).status_code == 403


def test_06_validation_and_error_handling(client: TestClient):
    acct = _register_store_owner(client, "medical", "val")
    hdrs = acct["headers"]

    # Invalid negative selling price -> 422
    bad_prod = client.post(
        "/api/v1/medical/product",
        headers=hdrs,
        json={"name": "Bad Med", "selling_price_with_tax": -10.0},
    )
    assert bad_prod.status_code == 422

    # Invalid pagination page=0 -> 422
    bad_page = client.get("/api/v1/medical/product?page=0", headers=hdrs)
    assert bad_page.status_code == 422

    # Non-existent entity -> 404
    not_found = client.get("/api/v1/medical/product/does-not-exist", headers=hdrs)
    assert not_found.status_code == 404
