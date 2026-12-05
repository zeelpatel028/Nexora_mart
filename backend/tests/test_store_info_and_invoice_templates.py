import datetime
import sys
import unittest
from pathlib import Path

backend_dir = Path(__file__).resolve().parent.parent
if str(backend_dir) not in sys.path:
    sys.path.insert(0, str(backend_dir))

from app.stores._platform.database import (
    Base,
    SessionLocal,
    engine,
)
from app.stores._legacy.models.product_model import Product
from app.stores._legacy.models.partner_model import Customer
from app.stores._platform.store_model import Store
from app.stores._platform.store_type_model import StoreType
from app.auth.user_model import User
from app.auth.schemas import UserRegisterRequest
from app.stores._legacy.schemas.invoice_schema import InvoiceCreate, InvoiceItemCreate
from app.stores.grocery.schemas.grocery_bill_schema import MakeBillRequest, BillItemInput
from app.stores.grocery.services.grocery_product_service import GroceryProductService
from app.stores.grocery.schemas.grocery_product_schema import GroceryProductCreate
from app.stores.grocery.services.grocery_customer_service import GroceryKhataCustomerService
from app.stores.grocery.schemas.grocery_customer_schema import GroceryCustomerCreate
from app.auth.service import AuthService
from app.stores._legacy.services.billing_service import BillingService
from app.stores.grocery.services.grocery_billing_service import GroceryBillingService
from app.stores._platform.store_routes import get_store_info, update_store_info
from app.stores._legacy.v1_routes.settings_router import (
    get_invoice_template_preference,
    update_invoice_template_preference,
)
from app.stores._legacy.v1_routes.billing_router import get_invoice_pdf as standard_get_invoice_pdf
from app.stores.grocery.routers.grocery_billing_router import get_invoice_pdf as grocery_get_invoice_pdf


class TestStoreInfoAndInvoiceTemplates(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        Base.metadata.create_all(bind=engine)
        from app.stores.grocery.utils.grocery_migrations import ensure_grocery_schema
        ensure_grocery_schema(engine)
        db = SessionLocal()
        try:
            for code, name in [
                ("grocery", "Grocery Store"),
                ("clothing", "Clothing Store"),
            ]:
                if not db.query(StoreType).filter(StoreType.code == code).first():
                    db.add(StoreType(name=name, code=code, description=name, is_active=True))
            db.commit()
        finally:
            db.close()

    def setUp(self):
        self.db = SessionLocal()

    def tearDown(self):
        self.db.close()

    def _register_user(self, prefix: str, store_type_code: str = "CLOTHING"):
        ts = int(datetime.datetime.now().timestamp() * 1000000)
        email = f"{prefix}_{ts}@example.com"
        AuthService.register_user(
            self.db,
            UserRegisterRequest(
                name="Test Owner",
                email=email,
                store_type_code=store_type_code,
                password="Password@123",
            ),
        )
        user = self.db.query(User).filter(User.email == email).first()
        store = self.db.query(Store).filter(Store.user_id == user.id).first()
        return user, store

    def test_01_new_user_has_empty_store_info_and_section_saves_persist(self):
        user, store = self._register_user("empty_store", "CLOTHING")

        # 1. Verify zero fake defaults on brand-new user
        initial = get_store_info(current_user=user, db=self.db)
        self.assertEqual(initial["basic_store_info"]["store_name"], "")
        self.assertEqual(initial["store_owner_details"]["owner_name"], "")
        self.assertEqual(initial["store_owner_details"]["owner_phone"], "")
        self.assertEqual(initial["store_address_details"]["address_line1"], "")
        self.assertEqual(initial["store_address_details"]["city"], "")
        self.assertEqual(initial["store_address_details"]["state"], "")
        self.assertEqual(initial["store_address_details"]["pincode"], "")
        self.assertEqual(initial["bank_details"]["bank_name"], "")
        self.assertEqual(initial["bank_details"]["account_number"], "")
        self.assertEqual(initial["business_details"]["gst_number"], "")

        # 2. Save Owner Details only -> address/bank/gst remain empty
        after_owner = update_store_info(
            payload={
                "store_owner_details": {
                    "owner_name": "Karan Mehta",
                    "owner_phone": "9898123456",
                    "owner_email": "karan@mehtafashion.in",
                }
            },
            current_user=user,
            db=self.db,
        )
        self.assertEqual(after_owner["store_owner_details"]["owner_name"], "Karan Mehta")
        self.assertEqual(after_owner["store_owner_details"]["owner_phone"], "9898123456")
        self.assertEqual(after_owner["store_address_details"]["city"], "")

        # 3. Save remaining 4 cards independently
        update_store_info(
            payload={"basic_store_info": {"store_name": "Mehta Fashion House", "store_code": "MFH1"}},
            current_user=user,
            db=self.db,
        )
        update_store_info(
            payload={
                "store_address_details": {
                    "address_line1": "14 Ring Road",
                    "city": "Surat",
                    "state": "Gujarat",
                    "pincode": "395002",
                }
            },
            current_user=user,
            db=self.db,
        )
        update_store_info(
            payload={
                "bank_details": {
                    "account_holder_name": "Mehta Fashion House",
                    "bank_name": "HDFC Bank",
                    "account_number": "50200012345678",
                    "ifsc_code": "HDFC0001234",
                    "upi_id": "mehta@hdfcbank",
                }
            },
            current_user=user,
            db=self.db,
        )
        update_store_info(
            payload={
                "business_details": {
                    "legal_name": "Mehta Apparels LLP",
                    "gst_number": "24AABCU9603R1ZM",
                    "pan_number": "AABCU9603R",
                    "default_tax_rate": 12.0,
                }
            },
            current_user=user,
            db=self.db,
        )

        # 4. Reload cleanly in fresh session
        fresh_db = SessionLocal()
        try:
            fresh_user = fresh_db.query(User).filter(User.id == user.id).first()
            fresh_store = fresh_db.query(Store).filter(Store.id == store.id).first()
            loaded = get_store_info(current_user=fresh_user, db=fresh_db)
            self.assertEqual(loaded["basic_store_info"]["store_name"], "Mehta Fashion House")
            self.assertEqual(loaded["store_owner_details"]["owner_name"], "Karan Mehta")
            self.assertEqual(loaded["store_address_details"]["city"], "Surat")
            self.assertEqual(loaded["bank_details"]["ifsc_code"], "HDFC0001234")
            self.assertEqual(loaded["business_details"]["gst_number"], "24AABCU9603R1ZM")

            # 5. Another user's store stays empty & isolated
            user2, store2 = self._register_user("isolated_user", "CLOTHING")
            loaded2 = get_store_info(current_user=user2, db=self.db)
            self.assertEqual(loaded2["basic_store_info"]["store_name"], "")
            self.assertEqual(loaded2["bank_details"]["bank_name"], "")
        finally:
            fresh_db.close()

    def test_02_invoice_template_grocery_and_standard_pdf_generation(self):
        # --- Part A: Grocery store template persistence, Khata bill & PDF ---
        g_user, g_store = self._register_user("tpl_grocery", "GROCERY")
        update_store_info(
            payload={
                "basic_store_info": {"store_name": "Annapurna Kirana"},
                "store_owner_details": {"owner_name": "Ramesh Shah", "owner_phone": "9825011223"},
                "store_address_details": {
                    "address_line1": "Station Bazaar",
                    "city": "Vadodara",
                    "state": "Gujarat",
                    "pincode": "390001",
                },
                "business_details": {"gst_number": "24AAAAA0000A1Z5"},
                "bank_details": {
                    "account_holder_name": "Annapurna Kirana",
                    "bank_name": "SBI",
                    "account_number": "1234567890",
                    "ifsc_code": "SBIN0000123",
                    "upi_id": "annapurna@sbi",
                },
            },
            current_user=g_user,
            db=self.db,
        )

        tpl_res = update_invoice_template_preference(
            data={
                "template_id": "classic_clean",
                "show_store_address": True,
                "show_owner_contact": True,
                "show_gst": True,
                "show_bank_details": True,
                "show_khata_balance": True,
                "footer_note": "Visit again soon!",
            },
            db=self.db,
            store=g_store,
        )
        self.assertEqual(tpl_res["template_id"], "classic_clean")
        fetched_tpl = get_invoice_template_preference(db=self.db, store=g_store)
        self.assertEqual(fetched_tpl["template_id"], "classic_clean")
        self.assertEqual(fetched_tpl["footer_note"], "Visit again soon!")

        g_prod = GroceryProductService.create_product(
            self.db,
            g_store.id,
            GroceryProductCreate(
                name="Toor Dal 1kg",
                purchase_price_with_tax=110.0,
                selling_price_with_tax=140.0,
                selling_gst_rate=5.0,
                available_stock=20.0,
            ),
        )
        g_cust = GroceryKhataCustomerService.create_customer(
            self.db,
            g_store.id,
            GroceryCustomerCreate(name="Suresh Bhai", phone="9898776655"),
        )

        bill1 = GroceryBillingService.make_bill(
            self.db,
            g_store,
            g_user.id,
            MakeBillRequest(
                customer_type="khata",
                customer_id=g_cust.id,
                payment_method="KHATA",
                paid_amount=0.0,
                discount_amount=0.0,
                items=[
                    BillItemInput(
                        product_id=g_prod.id,
                        product_name="Toor Dal 1kg",
                        qty=2,
                        unit="KG",
                        price_with_tax=140.0,
                        gst_rate=5.0,
                    )
                ],
            ),
        )
        inv1_id = bill1.get("invoice_id") or bill1.get("id")
        inv1_detail = GroceryBillingService.get_invoice_detail(self.db, g_store.id, inv1_id)
        self.assertEqual(inv1_detail["template_id"], "classic_clean")
        self.assertEqual(inv1_detail["store_name"], "Annapurna Kirana")
        self.assertGreater(inv1_detail["customer_balance"], 0)

        pdf_resp = grocery_get_invoice_pdf(
            bill_id=inv1_id, db=self.db, store=g_store
        )
        self.assertEqual(pdf_resp.media_type, "application/pdf")
        self.assertTrue(pdf_resp.body.startswith(b"%PDF-"))

        # Switch template -> old bill keeps classic_clean, new bill picks thermal_compact
        update_invoice_template_preference(
            data={"template_id": "thermal_compact"},
            db=self.db,
            store=g_store,
        )
        bill2 = GroceryBillingService.make_bill(
            self.db,
            g_store,
            g_user.id,
            MakeBillRequest(
                customer_type="walk_in",
                payment_method="CASH",
                paid_amount=140.0,
                discount_amount=0.0,
                items=[
                    BillItemInput(
                        product_id=g_prod.id,
                        product_name="Toor Dal 1kg",
                        qty=1,
                        unit="KG",
                        price_with_tax=140.0,
                        gst_rate=5.0,
                    )
                ],
            ),
        )
        inv2_id = bill2.get("invoice_id") or bill2.get("id")
        inv1_after = GroceryBillingService.get_invoice_detail(self.db, g_store.id, inv1_id)
        inv2_detail = GroceryBillingService.get_invoice_detail(self.db, g_store.id, inv2_id)
        self.assertEqual(inv1_after["template_id"], "classic_clean")
        self.assertEqual(inv2_detail["template_id"], "thermal_compact")

        # --- Part B: Standard non-grocery store (Clothing) template + PDF ---
        c_user, c_store = self._register_user("tpl_clothing", "CLOTHING")
        update_store_info(
            payload={"basic_store_info": {"store_name": "Vastra Kendra"}},
            current_user=c_user,
            db=self.db,
        )
        update_invoice_template_preference(
            data={"template_id": "minimal_gst"},
            db=self.db,
            store=c_store,
        )
        c_prod = Product(
            store_id=c_store.id,
            name="Cotton Kurta",
            sku=f"SKU-{int(datetime.datetime.now().timestamp() * 1000)}",
            purchase_price=400.0,
            selling_price=750.0,
            current_stock=10.0,
            unit="Piece",
            is_active=True,
        )
        c_cust = Customer(
            store_id=c_store.id,
            name="Neha Patel",
            phone="9725001122",
            balance=0.0,
        )
        self.db.add_all([c_prod, c_cust])
        self.db.commit()

        c_bill = BillingService.make_bill(
            self.db,
            c_store,
            c_user,
            InvoiceCreate(
                customer_type="KHATA",
                customer_id=c_cust.id,
                payment_method="KHATA",
                paid_amount=0.0,
                discount_amount=0.0,
                items=[
                    InvoiceItemCreate(
                        product_id=str(c_prod.id),
                        product_name="Cotton Kurta",
                        quantity=1,
                        selling_price=750.0,
                        gst_rate=5.0,
                    )
                ],
            ),
        )
        c_detail = BillingService.get_invoice_detail(self.db, c_store.id, c_bill["invoice_id"])
        self.assertEqual(c_detail["template_id"], "minimal_gst")
        self.assertEqual(c_detail["store_name"], "Vastra Kendra")

        c_pdf = standard_get_invoice_pdf(
            invoice_id=c_bill["invoice_id"], db=self.db, store=c_store, user=c_user
        )
        self.assertEqual(c_pdf.media_type, "application/pdf")
        self.assertTrue(c_pdf.body.startswith(b"%PDF-"))


if __name__ == "__main__":
    unittest.main()
