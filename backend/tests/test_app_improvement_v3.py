import datetime
import sys
import time
import unittest
from pathlib import Path
from types import SimpleNamespace

from fastapi import HTTPException

backend_dir = Path(__file__).resolve().parent.parent
if str(backend_dir) not in sys.path:
    sys.path.insert(0, str(backend_dir))

from app.auth.dependencies import StoreContext
from app.auth.permissions import require_owner
from app.auth.refresh_token_model import RefreshToken
from app.auth.schemas import RefreshTokenRequest, UserLoginRequest, UserRegisterRequest
from app.auth.security import hash_refresh_token, verify_password
from app.auth.service import AuthController, AuthService
from app.auth.user_model import User
from app.stores._base.csv_backup_service import BACKUP_SECTIONS, CsvBackupService
from app.stores._base.pdf import generate_invoice_pdf
from app.stores._legacy.models.partner_model import Customer, Supplier
from app.stores._legacy.models.product_model import Product
from app.stores._legacy.schemas.invoice_schema import InvoiceCreate, InvoiceItemCreate
from app.stores._legacy.services.billing_service import BillingService
from app.stores._legacy.v1_routes.settings_router import (
    TEMPLATE_DEFAULT_COLORS,
    VALID_INVOICE_TEMPLATES,
    export_store_csv_backup as legacy_export_csv_backup,
    restore_store_csv_backup as legacy_restore_csv_backup,
    update_invoice_template_preference,
)
from app.stores._platform.config import settings
from app.stores._platform.database import Base, SessionLocal, engine
from app.stores._platform.migrations import ensure_employee_schema, ensure_invoice_pref_schema
from app.stores._platform.store_model import Store
from app.stores._platform.store_type_model import StoreType
from app.stores.grocery.models.grocery_product_model import GroceryProduct
from app.stores.grocery.routers.grocery_backup_router import (
    export_csv_backup_get as grocery_export_csv_backup,
    restore_csv_backup as grocery_restore_csv_backup,
)
from app.stores.grocery.schemas.grocery_backup_schema import CsvRestoreRequest
from app.stores.grocery.schemas.grocery_bill_schema import BillItemInput, MakeBillRequest
from app.stores.grocery.schemas.grocery_customer_schema import GroceryCustomerCreate
from app.stores.grocery.schemas.grocery_product_schema import GroceryProductCreate
from app.stores.grocery.schemas.grocery_supplier_schema import GrocerySupplierCreate
from app.stores.grocery.schemas.employee_schema import EmployeeCreate, GenerateCredentialsRequest
from app.stores.grocery.services.employee_service import EmployeeManagementService
from app.stores.grocery.services.grocery_billing_service import GroceryBillingService
from app.stores.grocery.services.grocery_customer_service import GroceryKhataCustomerService
from app.stores.grocery.services.grocery_product_service import GroceryProductService
from app.stores.grocery.services.grocery_supplier_service import GrocerySupplierService
from app.stores.grocery.utils.grocery_migrations import ensure_grocery_schema


class TestAppImprovementV3(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        Base.metadata.create_all(bind=engine)
        ensure_employee_schema(engine)
        ensure_invoice_pref_schema(engine)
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

    def _register_owner(self, prefix: str, store_type_code: str = "GROCERY"):
        ts = int(time.time() * 1_000_000)
        email = f"{prefix}_{ts}@example.com"
        AuthService.register_user(
            self.db,
            UserRegisterRequest(
                name="Tulsi Owner",
                email=email,
                store_type_code=store_type_code,
                password="OwnerPass@123",
            ),
        )
        user = self.db.query(User).filter(User.email == email).first()
        store = self.db.query(Store).filter(Store.user_id == user.id).first()
        return user, store, email

    def test_01_three_day_refresh_token_and_login_payload(self):
        self.assertEqual(settings.REFRESH_TOKEN_EXPIRE_HOURS, 72)

        user, store, email = self._register_owner("refresh_3d", "GROCERY")
        login_res = AuthController.login(
            self.db, UserLoginRequest(email=email, password="OwnerPass@123")
        )
        self.assertEqual(login_res.refresh_expires_in, 72 * 3600)
        self.assertEqual(login_res.expires_in, settings.ACCESS_TOKEN_EXPIRE_MINUTES * 60)

        tok_hash = hash_refresh_token(login_res.refresh_token)
        row = self.db.query(RefreshToken).filter(RefreshToken.token_hash == tok_hash).first()
        self.assertIsNotNone(row)
        exp = row.expires_at
        if exp.tzinfo is None:
            exp = exp.replace(tzinfo=datetime.timezone.utc)
        remaining_hours = (exp - datetime.datetime.now(datetime.timezone.utc)).total_seconds() / 3600.0
        self.assertGreater(remaining_hours, 71.0)
        self.assertLessEqual(remaining_hours, 72.1)

        # Valid refresh succeeds and returns renewed 72h TTL
        refreshed = AuthController.refresh(
            self.db, RefreshTokenRequest(refresh_token=login_res.refresh_token)
        )
        self.assertTrue(refreshed.access_token)
        self.assertEqual(refreshed.refresh_expires_in, 72 * 3600)

        # Simulated expired refresh token must fail
        new_hash = hash_refresh_token(refreshed.refresh_token)
        new_row = self.db.query(RefreshToken).filter(RefreshToken.token_hash == new_hash).first()
        new_row.expires_at = datetime.datetime.now(datetime.timezone.utc) - datetime.timedelta(seconds=5)
        self.db.commit()

        with self.assertRaises(HTTPException) as ctx:
            AuthController.refresh(self.db, RefreshTokenRequest(refresh_token=refreshed.refresh_token))
        self.assertEqual(ctx.exception.status_code, 401)

    def test_02_multi_template_accent_color_and_pdf_generation(self):
        self.assertEqual(
            set(VALID_INVOICE_TEMPLATES),
            {
                "modern_orange",
                "classic_clean",
                "thermal_compact",
                "minimal_gst",
                "executive_striped",
                "royal_boxed",
            },
        )
        user, store, _ = self._register_owner("tpl_pdf", "GROCERY")

        for idx, tpl in enumerate(VALID_INVOICE_TEMPLATES):
            color = "#1E88E5" if idx % 2 == 0 else TEMPLATE_DEFAULT_COLORS[tpl]
            saved = update_invoice_template_preference(
                data={"template_id": tpl, "accent_color": color},
                db=self.db,
                store=store,
            )
            self.assertEqual(saved["template_id"], tpl)
            self.assertEqual(saved["accent_color"].upper(), color.upper())

            pdf_bytes = generate_invoice_pdf(
                {
                    "bill_number": f"TM-00{idx + 1}",
                    "store_name": store.name or "Tulsi Mart",
                    "created_at": datetime.datetime.now(datetime.timezone.utc).isoformat(),
                    "template_id": tpl,
                    "accent_color": color,
                    "invoice_preferences": saved,
                    "total_amount": 250.0,
                    "subtotal": 238.1,
                    "tax_amount": 11.9,
                    "paid_amount": 250.0,
                    "due_amount": 0.0,
                    "payment_method": "UPI",
                    "payment_status": "PAID",
                    "items": [
                        {
                            "product_name": "Organic Basmati Rice",
                            "quantity": 2,
                            "unit": "kg",
                            "price": 125.0,
                            "tax_percent": 5.0,
                            "total": 250.0,
                        }
                    ],
                }
            )
            self.assertTrue(pdf_bytes.startswith(b"%PDF"))
            self.assertGreater(len(pdf_bytes), 500)

        # Verify Grocery MakeBill picks up the saved template when template_id omitted
        prod = GroceryProductService.create_product(
            self.db,
            store.id,
            GroceryProductCreate(
                name="Mustard Oil",
                purchase_price_with_tax=135.0,
                selling_price_with_tax=160.0,
                available_stock=20.0,
            ),
        )
        bill = GroceryBillingService.make_bill(
            self.db,
            store,
            user.id,
            MakeBillRequest(
                customer_type="walk_in",
                walk_in_name="Cash Buyer",
                items=[
                    BillItemInput(
                        product_id=prod.id,
                        product_name=prod.name,
                        price_with_tax=160.0,
                        gst_rate=5.0,
                        unit="Bottle",
                        qty=1.0,
                    )
                ],
                amount_paid=160.0,
                payment_method="CASH",
            ),
        )
        inv_id = bill.get("invoice_id") or bill.get("id")
        inv_detail = GroceryBillingService.get_invoice_detail(self.db, store.id, inv_id)
        self.assertEqual(inv_detail["template_id"], "royal_boxed")
        self.assertEqual(
            inv_detail["invoice_preferences"]["accent_color"].upper(),
            TEMPLATE_DEFAULT_COLORS["royal_boxed"].upper(),
        )

    def test_03_csv_backup_owner_only_read_only_and_dedup_restore(self):
        owner, store, _ = self._register_owner("csv_owner", "GROCERY")
        supplier = GrocerySupplierService.create_supplier(
            self.db,
            store.id,
            GrocerySupplierCreate(
                store_name="Mahavir Wholesale",
                seller_name="Rakesh Bhai",
                phone="9825011223",
                email="mahavir@example.com",
            ),
        )
        customer = GroceryKhataCustomerService.create_customer(
            self.db,
            store.id,
            GroceryCustomerCreate(name="Kiran Patel", phone="9876500112"),
        )
        product = GroceryProductService.create_product(
            self.db,
            store.id,
            GroceryProductCreate(
                name="Refined Sugar",
                purchase_price_with_tax=40.0,
                selling_price_with_tax=48.0,
                available_stock=50.0,
                supplier_id=supplier.id,
            ),
        )
        GroceryBillingService.make_bill(
            self.db,
            store,
            owner.id,
            MakeBillRequest(
                customer_type="khata",
                customer_id=customer.id,
                items=[
                    BillItemInput(
                        product_id=product.id,
                        product_name=product.name,
                        price_with_tax=48.0,
                        gst_rate=5.0,
                        unit="kg",
                        qty=2.0,
                    )
                ],
                amount_paid=96.0,
                payment_method="CASH",
            ),
        )
        EmployeeManagementService.create_employee(
            self.db,
            store,
            EmployeeCreate(
                name="Suresh Staff",
                phone="9998887771",
                email=f"suresh_{int(time.time() * 1000)}@example.com",
                role="Cashier",
                salary=12000.0,
                generate_credentials=True,
            ),
        )

        # Employee must be blocked (HTTP 403) by require_owner dependency
        emp_ctx = StoreContext(user=owner, store=store, role="STAFF", employee_id=1)
        owner_guard = require_owner()
        with self.assertRaises(HTTPException) as exc_ctx:
            owner_guard(ctx=emp_ctx)
        self.assertEqual(exc_ctx.exception.status_code, 403)

        # Owner export all sections
        today = datetime.date.today().isoformat()
        owner_ctx = StoreContext(user=owner, store=store, role="OWNER")
        export_res = grocery_export_csv_backup(
            sections="all",
            start_date=today,
            end_date=today,
            db=self.db,
            ctx=owner_ctx,
        )
        self.assertTrue(export_res["success"])
        self.assertEqual(export_res["format"], "csv")
        for sec in BACKUP_SECTIONS:
            self.assertIn(sec, export_res["files"])
        self.assertGreaterEqual(export_res["files"]["products"]["row_count"], 1)
        self.assertGreaterEqual(export_res["files"]["bills"]["row_count"], 1)

        # Backup must be read-only (source DB records remain untouched)
        self.assertEqual(
            self.db.query(GroceryProduct).filter(GroceryProduct.store_id == store.id).count(),
            1,
        )

        # Malformed header check
        with self.assertRaises(HTTPException) as bad_ctx:
            CsvBackupService.restore_csv_files(self.db, store, {"products": "wrong_col\nfoo\n"})
        self.assertEqual(bad_ctx.exception.status_code, 400)

        # Re-importing the exact same CSVs into the same store must deduplicate (0 dup inserts)
        files_payload = {sec: info["csv"] for sec, info in export_res["files"].items()}
        same_restore = grocery_restore_csv_backup(
            payload=CsvRestoreRequest(files=files_payload),
            db=self.db,
            ctx=owner_ctx,
        )
        self.assertGreaterEqual(same_restore["skipped_duplicates"]["products"], 1)
        self.assertEqual(same_restore["restored"].get("products", 0), 0)

        # Restoring those CSVs into a fresh clean Grocery store preserves supplier & customer links
        owner2, store2, _ = self._register_owner("csv_target", "GROCERY")
        owner2_ctx = StoreContext(user=owner2, store=store2, role="OWNER")
        cross_restore = grocery_restore_csv_backup(
            payload=CsvRestoreRequest(files=files_payload),
            db=self.db,
            ctx=owner2_ctx,
        )
        self.assertEqual(cross_restore["restored"]["suppliers"], 1)
        self.assertEqual(cross_restore["restored"]["customers"], 1)
        self.assertEqual(cross_restore["restored"]["products"], 1)
        self.assertEqual(cross_restore["restored"]["bills"], 1)

        restored_prod = (
            self.db.query(GroceryProduct).filter(GroceryProduct.store_id == store2.id).first()
        )
        self.assertIsNotNone(restored_prod.supplier_id)

        # Also test non-grocery store CSV export/restore (CLOTHING bundle models)
        from app.stores.clothing.bundle import CLOTHING_BUNDLE

        c_owner, c_store, _ = self._register_owner("csv_cloth", "CLOTHING")
        c_supp = CLOTHING_BUNDLE.Supplier(
            store_id=c_store.id,
            user_id=c_owner.id,
            supplier_code="CLO_SUP_0001",
            store_name="Surat Tex",
            seller_name="Ramesh",
            phone="9012345678",
        )
        self.db.add(c_supp)
        self.db.flush()
        self.db.add(
            CLOTHING_BUNDLE.Product(
                store_id=c_store.id,
                user_id=c_owner.id,
                product_code="CLO_PRD_0001",
                name="Cotton Kurta",
                product_name="Cotton Kurta",
                selling_price_with_tax=799.0,
                purchase_price_with_tax=500.0,
                available_stock=12.0,
                supplier_id=c_supp.id,
            )
        )
        self.db.commit()

        c_exp = legacy_export_csv_backup(sections="suppliers,products", db=self.db, store=c_store, user=c_owner)
        self.assertEqual(c_exp["files"]["products"]["row_count"], 1)

        c_owner2, c_store2, _ = self._register_owner("csv_cloth2", "CLOTHING")
        c_rest = legacy_restore_csv_backup(
            payload={
                "files": {
                    "suppliers": c_exp["files"]["suppliers"]["csv"],
                    "products": c_exp["files"]["products"]["csv"],
                }
            },
            db=self.db,
            store=c_store2,
            user=c_owner2,
        )
        self.assertEqual(c_rest["restored"]["products"], 1)

    def test_04_employee_auto_generated_credentials_no_plaintext_storage(self):
        owner, store, _ = self._register_owner("emp_autocred", "GROCERY")
        emp_email = f"cashier_{int(time.time() * 1_000_000)}@example.com"
        created = EmployeeManagementService.create_employee(
            self.db,
            store,
            EmployeeCreate(
                name="Meera Shah",
                phone="9876543200",
                email=emp_email,
                role="Cashier",
                salary=14000.0,
                generate_credentials=True,
            ),
        )
        creds = created["credentials"]
        self.assertIsNotNone(creds)
        temp_pw = creds["temporary_password"]
        self.assertGreaterEqual(len(temp_pw), 8)

        # Verify password is stored hashed only, and login succeeds with auto-generated password
        user_row = self.db.query(User).filter(User.email == emp_email).first()
        self.assertNotEqual(user_row.hashed_password, temp_pw)
        self.assertTrue(verify_password(temp_pw, user_row.hashed_password))

        emp_login = AuthController.login(
            self.db, UserLoginRequest(email=emp_email, password=temp_pw)
        )
        self.assertTrue(emp_login.access_token)

        # Reset credentials with password=None generates a new distinct strong password
        reset_creds = EmployeeManagementService.generate_credentials(
            self.db,
            store,
            created["id"],
            GenerateCredentialsRequest(email=emp_email),
        )
        new_pw = reset_creds["temporary_password"]
        self.assertNotEqual(new_pw, temp_pw)
        self.assertTrue(verify_password(new_pw, self.db.query(User).filter(User.id == user_row.id).first().hashed_password))


if __name__ == "__main__":
    unittest.main()
