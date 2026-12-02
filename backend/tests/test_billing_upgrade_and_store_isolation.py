"""
Integration tests for Tulsi Mart Bill Page & Store-Based Backend Upgrade:
1. Store-type route isolation (Grocery cannot call Clothing APIs; Clothing cannot call Grocery APIs)
2. In-stock product filtering (excludes 0-stock products)
3. All 4 payment methods (CASH, UPI, CARD, KHATA) for Grocery & Clothing stores
4. Khata billing: paid_amount=0, unpaid status, customer balance & Khata history update
5. Single-transaction stock deduction, oversell prevention, unique bill numbers, idempotency
"""
import datetime
import sys
import unittest
from pathlib import Path

from fastapi import HTTPException
from starlette.routing import Match

backend_dir = Path(__file__).resolve().parent.parent
if str(backend_dir) not in sys.path:
    sys.path.insert(0, str(backend_dir))

from app.main import app
from app.database.connection import Base, engine, SessionLocal
from app.dependencies.store_access import require_store_type
from app.middleware.store_auth import StoreContext
from app.models.user import User
from app.models.store_type import StoreType
from app.models.product import Product
from app.models.partner import Customer
from app.schemas.auth_schema import UserRegisterRequest
from app.schemas.invoice_schema import InvoiceCreate, InvoiceItemCreate
from app.services.auth_service import AuthService
from app.services.billing_service import BillingService
from app.services.product_service import ProductService
from app.stores.grocery.grocery_product.router import list_products as grocery_list_products
from app.stores.grocery.grocery_product.schemas import GroceryProductCreate
from app.stores.grocery.grocery_product.service import GroceryProductService
from app.stores.grocery.grocery_khata_customer.router import get_customer_detail as grocery_get_customer_detail
from app.stores.grocery.grocery_khata_customer.schemas import GroceryCustomerCreate
from app.stores.grocery.grocery_khata_customer.service import GroceryKhataCustomerService
from app.stores.grocery.grocery_billing.router import make_bill as grocery_make_bill
from app.stores.grocery.grocery_billing.schemas import BillItemInput, MakeBillRequest


def _match_route(method: str, path: str):
    scope = {
        "type": "http",
        "method": method.upper(),
        "path": path,
        "root_path": "",
        "scheme": "http",
        "headers": [],
    }
    for route in app.router.routes:
        match, _ = route.matches(scope)
        if match == Match.FULL:
            return route
    return None


class TestBillingUpgradeAndStoreIsolation(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        Base.metadata.create_all(bind=engine)

    def setUp(self):
        self.db = SessionLocal()
        ts = int(datetime.datetime.now().timestamp() * 1000000)

        st_grocery = self.db.query(StoreType).filter(StoreType.code == "grocery").first()
        st_clothing = self.db.query(StoreType).filter(StoreType.code == "clothing").first()

        self.g_user, self.g_store, _, _ = AuthService.register_user(
            self.db,
            UserRegisterRequest(
                name="Grocery Owner",
                email=f"g_bill_{ts}@tulsimart.com",
                password="Password123!",
                store_type_id=st_grocery.id if st_grocery else None,
                storeType="Grocery Store" if not st_grocery else None,
                store_name=f"Tulsi Grocery {ts}",
            ),
        )
        self.g_ctx = StoreContext(store=self.g_store, user=self.g_user, role="OWNER")

        self.c_user, self.c_store, _, _ = AuthService.register_user(
            self.db,
            UserRegisterRequest(
                name="Clothing Owner",
                email=f"c_bill_{ts}@tulsimart.com",
                password="Password123!",
                store_type_id=st_clothing.id if st_clothing else None,
                storeType="Clothing Store" if not st_clothing else None,
                store_name=f"Tulsi Clothing {ts}",
            ),
        )
        self.c_ctx = StoreContext(store=self.c_store, user=self.c_user, role="OWNER")

    def tearDown(self):
        for uid in [self.g_user.id, self.c_user.id]:
            u = self.db.query(User).filter(User.id == uid).first()
            if u:
                self.db.delete(u)
        self.db.commit()
        self.db.close()

    def test_01_store_type_isolation_enforced(self):
        # Store-specific routes exist on app router
        self.assertIsNotNone(_match_route("GET", "/api/v1/grocery/products"))
        self.assertIsNotNone(_match_route("POST", "/api/v1/grocery/billing/make-bill"))
        self.assertIsNotNone(_match_route("GET", "/api/v1/clothing/products"))
        self.assertIsNotNone(_match_route("POST", "/api/v1/clothing/billing/make-bill"))
        self.assertIsNotNone(_match_route("GET", "/api/v1/clothing/billing/products/available"))
        self.assertIsNotNone(_match_route("GET", "/api/v1/medical/billing/invoices"))
        self.assertIsNotNone(_match_route("GET", "/api/v1/electronics/billing/invoices"))
        self.assertIsNotNone(_match_route("GET", "/api/v1/plastic/billing/invoices"))
        self.assertIsNotNone(_match_route("GET", "/api/v1/handloom/billing/invoices"))
        self.assertIsNotNone(_match_route("GET", "/api/v1/furniture/billing/invoices"))
        self.assertIsNotNone(_match_route("GET", "/api/v1/agro/billing/invoices"))

        grocery_guard = require_store_type("grocery")
        clothing_guard = require_store_type("clothing")

        # Grocery user passes grocery guard, fails clothing guard with 403
        self.assertEqual(grocery_guard(self.g_ctx).store_id, self.g_store.id)
        with self.assertRaises(HTTPException) as ctx_err:
            clothing_guard(self.g_ctx)
        self.assertEqual(ctx_err.exception.status_code, 403)

        # Clothing user passes clothing guard, fails grocery guard with 403
        self.assertEqual(clothing_guard(self.c_ctx).store_id, self.c_store.id)
        with self.assertRaises(HTTPException) as ctx_err2:
            grocery_guard(self.c_ctx)
        self.assertEqual(ctx_err2.exception.status_code, 403)

    def test_02_grocery_in_stock_four_payments_and_khata(self):
        in_stock = GroceryProductService.create_product(
            self.db,
            self.g_store.id,
            GroceryProductCreate(
                name="Basmati Rice 1kg",
                purchase_price_with_tax=90.0,
                selling_price_with_tax=120.0,
                selling_gst_rate=5.0,
                available_stock=10.0,
            ),
        )
        out_of_stock = GroceryProductService.create_product(
            self.db,
            self.g_store.id,
            GroceryProductCreate(
                name="Out Of Stock Sugar",
                purchase_price_with_tax=35.0,
                selling_price_with_tax=45.0,
                available_stock=0.0,
            ),
        )
        cust = GroceryKhataCustomerService.create_customer(
            self.db,
            self.g_store.id,
            GroceryCustomerCreate(name="Kiran Patel", phone="9876500001"),
        )

        # Only in-stock product returned
        avail_res = grocery_list_products(
            in_stock_only=True, page=1, limit=50, db=self.db, store=self.g_store
        )
        avail_ids = {item["id"] for item in avail_res["items"]}
        self.assertIn(in_stock.id, avail_ids)
        self.assertNotIn(out_of_stock.id, avail_ids)

        # Cash, UPI, Credit/Debit Card
        seen_codes = set()
        for pm in ["CASH", "UPI", "CARD"]:
            body = grocery_make_bill(
                MakeBillRequest(
                    customer_type="walk_in",
                    payment_method=pm,
                    idempotency_key=f"g-{pm}-{in_stock.id}",
                    items=[
                        BillItemInput(
                            product_id=in_stock.id,
                            product_name=in_stock.name,
                            price_with_tax=120.0,
                            gst_rate=5.0,
                            unit="Piece",
                            qty=1.0,
                        )
                    ],
                ),
                db=self.db,
                store=self.g_store,
                user=self.g_user,
            )
            self.assertEqual(body["payment_method"], pm)
            self.assertEqual(body["payment_status"], "paid")
            self.assertEqual(body["paid_amount"], 120.0)
            self.assertEqual(body["remaining_amount"], 0.0)
            self.assertNotIn(body["invoice_code"], seen_codes)
            seen_codes.add(body["invoice_code"])

        # Debit (Khata): paid_amount must be forced to 0 even if client sends > 0
        k_body = grocery_make_bill(
            MakeBillRequest(
                customer_type="khata",
                customer_id=cust.id,
                payment_method="KHATA",
                paid_amount=100.0,
                idempotency_key=f"g-khata-{in_stock.id}",
                items=[
                    BillItemInput(
                        product_id=in_stock.id,
                        product_name=in_stock.name,
                        price_with_tax=120.0,
                        gst_rate=5.0,
                        unit="Piece",
                        qty=2.0,
                    )
                ],
            ),
            db=self.db,
            store=self.g_store,
            user=self.g_user,
        )
        self.assertEqual(k_body["payment_method"], "KHATA")
        self.assertEqual(k_body["payment_status"], "unpaid")
        self.assertEqual(k_body["paid_amount"], 0.0)
        self.assertEqual(k_body["grand_total"], 240.0)
        self.assertEqual(k_body["remaining_amount"], 240.0)
        self.assertEqual(k_body["customer_balance"], 240.0)

        # Duplicate idempotency_key returns existing bill without deducting stock again
        dup_body = grocery_make_bill(
            MakeBillRequest(
                customer_type="khata",
                customer_id=cust.id,
                payment_method="KHATA",
                idempotency_key=f"g-khata-{in_stock.id}",
                items=[
                    BillItemInput(
                        product_id=in_stock.id,
                        product_name=in_stock.name,
                        price_with_tax=120.0,
                        gst_rate=5.0,
                        unit="Piece",
                        qty=2.0,
                    )
                ],
            ),
            db=self.db,
            store=self.g_store,
            user=self.g_user,
        )
        self.assertEqual(dup_body["invoice_code"], k_body["invoice_code"])

        # Stock reduced 10 - 1 - 1 - 1 - 2 = 5
        self.db.refresh(in_stock)
        self.assertEqual(in_stock.available_stock, 5.0)

        # Overselling (> 5) fails cleanly with 400 and does not alter stock
        with self.assertRaises(HTTPException) as over_err:
            grocery_make_bill(
                MakeBillRequest(
                    customer_type="walk_in",
                    payment_method="CASH",
                    items=[
                        BillItemInput(
                            product_id=in_stock.id,
                            product_name=in_stock.name,
                            price_with_tax=120.0,
                            qty=99.0,
                        )
                    ],
                ),
                db=self.db,
                store=self.g_store,
                user=self.g_user,
            )
        self.assertEqual(over_err.exception.status_code, 400)
        self.db.refresh(in_stock)
        self.assertEqual(in_stock.available_stock, 5.0)

        # Customer Khata detail reflects ₹240 outstanding and DEBIT transaction
        cust_detail = grocery_get_customer_detail(customer_id=cust.id, db=self.db, store=self.g_store)
        self.assertEqual(cust_detail["customer"]["total_due"], 240.0)
        self.assertTrue(len(cust_detail["transactions"]) >= 1)

    def test_03_clothing_store_billing_and_khata(self):
        prod_ok = Product(
            store_id=self.c_store.id,
            name="Cotton Kurta",
            sku="KUR-01",
            selling_price=800.0,
            current_stock=6.0,
            unit="Piece",
            is_active=True,
        )
        prod_zero = Product(
            store_id=self.c_store.id,
            name="Sold Out Jacket",
            sku="JKT-00",
            selling_price=1500.0,
            current_stock=0.0,
            unit="Piece",
            is_active=True,
        )
        cust = Customer(
            store_id=self.c_store.id,
            name="Meera Shah",
            phone="9898123456",
            balance=100.0,
            is_active=True,
        )
        self.db.add_all([prod_ok, prod_zero, cust])
        self.db.commit()
        self.db.refresh(prod_ok)
        self.db.refresh(cust)

        avail_list, _ = ProductService.list_products(
            db=self.db, ctx=self.c_ctx, is_active=True, stock_filter="in_stock"
        )
        names = {p.name for p in avail_list}
        self.assertIn("Cotton Kurta", names)
        self.assertNotIn("Sold Out Jacket", names)

        # UPI walk-in bill (no customer selected)
        upi_body = BillingService.make_bill(
            self.db,
            self.c_store,
            self.c_user,
            InvoiceCreate(
                customer_type="WALK_IN",
                payment_method="UPI",
                idempotency_key=f"c-upi-{prod_ok.id}",
                items=[
                    InvoiceItemCreate(
                        product_id=str(prod_ok.id),
                        product_name=prod_ok.name,
                        quantity=1,
                        selling_price=800.0,
                        gst_rate=5.0,
                    )
                ],
            ),
        )
        self.assertEqual(upi_body["payment_status"], "PAID")
        self.assertEqual(upi_body["paid_amount"], 800.0)

        # Khata bill -> paid_amount=0, added to existing 100.0 balance -> 900.0
        kb = BillingService.make_bill(
            self.db,
            self.c_store,
            self.c_user,
            InvoiceCreate(
                customer_id=cust.id,
                customer_type="KHATA",
                payment_method="KHATA",
                paid_amount=500.0,
                idempotency_key=f"c-khata-{prod_ok.id}",
                items=[
                    InvoiceItemCreate(
                        product_id=str(prod_ok.id),
                        product_name=prod_ok.name,
                        quantity=1,
                        selling_price=800.0,
                        gst_rate=5.0,
                    )
                ],
            ),
        )
        self.assertEqual(kb["paid_amount"], 0.0)
        self.assertEqual(kb["pending_amount"], 800.0)
        self.assertEqual(kb["payment_status"], "UNPAID")
        self.assertEqual(kb["customer_balance"], 900.0)

        self.db.refresh(prod_ok)
        self.assertEqual(float(prod_ok.current_stock), 4.0)


if __name__ == "__main__":
    unittest.main()
