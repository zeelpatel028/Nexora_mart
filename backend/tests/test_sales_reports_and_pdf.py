import datetime
import io
import re
import sys
import time
import unittest
import zlib
from pathlib import Path

backend_dir = Path(__file__).resolve().parent.parent
if str(backend_dir) not in sys.path:
    sys.path.insert(0, str(backend_dir))

from app.auth.permissions import _resolve_route_permission
from app.auth.schemas import UserRegisterRequest
from app.auth.service import AuthService
from app.auth.user_model import User
from app.stores._base.comprehensive_report_service import ComprehensiveReportService
from app.stores._base.report_pdf import generate_comprehensive_report_pdf
from app.stores._platform.database import Base, SessionLocal, engine
from app.stores._platform.migrations import ensure_employee_schema, ensure_invoice_pref_schema
from app.stores._platform.store_model import Store
from app.stores._platform.store_type_model import StoreType
from app.stores.clothing.bundle import CLOTHING_BUNDLE
from app.stores.grocery.models.employee_model import Employee, EmployeeSalary
from app.stores.grocery.models.grocery_finance_model import GroceryExpense
from app.stores.grocery.models.grocery_purchase_order_model import GroceryPurchaseOrder
from app.stores.grocery.routers.grocery_dashboard_router import (
    download_grocery_comprehensive_pdf,
    get_grocery_comprehensive_report,
)
from app.stores.grocery.schemas.grocery_bill_schema import BillItemInput, MakeBillRequest
from app.stores.grocery.schemas.grocery_customer_schema import GroceryCustomerCreate
from app.stores.grocery.schemas.grocery_product_schema import GroceryProductCreate
from app.stores.grocery.schemas.grocery_purchase_order_schema import PurchaseOrderCreate
from app.stores.grocery.schemas.grocery_supplier_schema import GrocerySupplierCreate
from app.stores.grocery.services.grocery_billing_service import GroceryBillingService
from app.stores.grocery.services.grocery_customer_service import GroceryKhataCustomerService
from app.stores.grocery.services.grocery_product_service import GroceryProductService
from app.stores.grocery.services.grocery_purchase_order_service import GroceryPurchaseOrderService
from app.stores.grocery.services.grocery_supplier_service import GrocerySupplierService
from app.stores.grocery.utils.grocery_migrations import ensure_grocery_schema


def _extract_pdf_text(pdf_bytes: bytes):
    chunks = []
    for match in re.finditer(rb"stream\r?\n(.*?)\r?\nendstream", pdf_bytes, flags=re.S):
        raw = match.group(1)
        try:
            chunks.append(zlib.decompress(raw).decode("latin-1", errors="ignore"))
        except Exception:
            chunks.append(raw.decode("latin-1", errors="ignore"))
    page_cnt = len(re.findall(rb"/Type\s*/Page\b", pdf_bytes))
    return "\n".join(chunks), page_cnt


class TestSalesReportsAndPdf(unittest.TestCase):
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

    def _register_store(self, prefix: str, code: str = "GROCERY"):
        ts = int(time.time() * 1_000_000)
        email = f"{prefix}_{ts}@example.com"
        AuthService.register_user(
            self.db,
            UserRegisterRequest(
                name="Report Tester",
                email=email,
                store_type_code=code,
                password="ReportPass@123",
            ),
        )
        u = self.db.query(User).filter(User.email == email).first()
        st = self.db.query(Store).filter(Store.user_id == u.id).first()
        return u, st

    def test_01_comprehensive_report_accuracy_date_filters_and_low_stock(self):
        user, store = self._register_store("rpt_acc", "GROCERY")
        today = datetime.date.today()
        today_str = today.isoformat()
        old_dt = datetime.datetime.combine(today - datetime.timedelta(days=20), datetime.time(12, 0))

        # 1. Supplier + Products (1 healthy stock, 1 low stock)
        supp = GrocerySupplierService.create_supplier(
            self.db,
            store.id,
            GrocerySupplierCreate(
                store_name="Kisan Traders",
                seller_name="Mahesh",
                phone="9825009988",
            ),
        )
        prod_normal = GroceryProductService.create_product(
            self.db,
            store.id,
            GroceryProductCreate(
                name="Basmati Rice",
                purchase_price_with_tax=60.0,
                selling_price_with_tax=90.0,
                available_stock=20.0,
                low_stock_enabled=True,
                low_stock_qty=5.0,
                supplier_id=supp.id,
            ),
        )
        prod_low = GroceryProductService.create_product(
            self.db,
            store.id,
            GroceryProductCreate(
                name="A2 Ghee",
                purchase_price_with_tax=400.0,
                selling_price_with_tax=500.0,
                available_stock=3.0,
                low_stock_enabled=True,
                low_stock_qty=10.0,
                supplier_id=supp.id,
            ),
        )

        # 2. Customer + Two Today Bills (1 multi-item paid, 1 partial khata) + 1 Old Bill (excluded from Day)
        cust = GroceryKhataCustomerService.create_customer(
            self.db,
            store.id,
            GroceryCustomerCreate(name="Neha Joshi", phone="9898112233"),
        )
        # Bill 1 (multi-item walk-in paid): 2 * 90 + 1 * 500 = 680; COGS = 2*60 + 1*400 = 520
        GroceryBillingService.make_bill(
            self.db,
            store,
            user.id,
            MakeBillRequest(
                customer_type="walk_in",
                walk_in_name="Amit Walkin",
                payment_method="UPI",
                paid_amount=680.0,
                items=[
                    BillItemInput(
                        product_id=prod_normal.id,
                        product_name=prod_normal.name,
                        price_with_tax=90.0,
                        gst_rate=0.0,
                        unit="kg",
                        qty=2.0,
                    ),
                    BillItemInput(
                        product_id=prod_low.id,
                        product_name=prod_low.name,
                        price_with_tax=500.0,
                        gst_rate=0.0,
                        unit="jar",
                        qty=1.0,
                    ),
                ],
            ),
        )
        # Bill 2 (khata partial payment): 1 * 90 = 90, paid 40 -> pending 50; COGS = 60
        GroceryBillingService.make_bill(
            self.db,
            store,
            user.id,
            MakeBillRequest(
                customer_type="khata",
                customer_id=cust.id,
                payment_method="CASH",
                paid_amount=40.0,
                items=[
                    BillItemInput(
                        product_id=prod_normal.id,
                        product_name=prod_normal.name,
                        price_with_tax=90.0,
                        gst_rate=0.0,
                        unit="kg",
                        qty=1.0,
                    ),
                ],
            ),
        )
        # Bill 3 backdated 20 days -> excluded from single-day report, included in month/year if same month
        old_bill_res = GroceryBillingService.make_bill(
            self.db,
            store,
            user.id,
            MakeBillRequest(
                customer_type="walk_in",
                walk_in_name="Old Buyer",
                payment_method="CASH",
                paid_amount=90.0,
                items=[
                    BillItemInput(
                        product_id=prod_normal.id,
                        product_name=prod_normal.name,
                        price_with_tax=90.0,
                        gst_rate=0.0,
                        unit="kg",
                        qty=1.0,
                    ),
                ],
            ),
        )
        from app.stores.grocery.models.grocery_bill_model import GroceryBill

        old_bill_obj = self.db.query(GroceryBill).filter(GroceryBill.id == old_bill_res["id"]).first()
        old_bill_obj.created_at = old_dt

        # 3. Incoming Purchase Order (placed, open = 1500 incoming stock value, pending 1000)
        po = GroceryPurchaseOrderService.place_order(
            self.db,
            store.id,
            PurchaseOrderCreate(
                supplier_id=supp.id,
                product_id=prod_low.id,
                qty=5.0,
                purchase_price=300.0,
            ),
        )
        po_obj = self.db.query(GroceryPurchaseOrder).filter(GroceryPurchaseOrder.id == po["id"]).first()
        po_obj.paid_amount = 500.0

        # 4. Store Expense today (120) + Old expense 20 days ago (999)
        self.db.add_all(
            [
                GroceryExpense(
                    store_id=store.id,
                    user_id=user.id,
                    expense_code="EXP-TODAY",
                    category="Electricity",
                    amount=120.0,
                    payment_method="UPI",
                    expense_date=datetime.datetime.combine(today, datetime.time(10, 0)),
                    description="Shop power bill",
                ),
                GroceryExpense(
                    store_id=store.id,
                    user_id=user.id,
                    expense_code="EXP-OLD",
                    category="Rent",
                    amount=999.0,
                    payment_method="BANK",
                    expense_date=old_dt,
                ),
            ]
        )

        # 5. Employee + Salaries (1 paid today = 300, 1 unpaid current month = 200)
        emp1 = Employee(store_id=store.id, employee_code="EMP-01", name="Raju", phone="9000011111", role="Cashier", salary=300.0)
        emp2 = Employee(store_id=store.id, employee_code="EMP-02", name="Sita", phone="9000022222", role="Helper", salary=200.0)
        self.db.add_all([emp1, emp2])
        self.db.flush()
        ym = today.strftime("%Y-%m")
        self.db.add_all(
            [
                EmployeeSalary(
                    employee_id=emp1.id,
                    store_id=store.id,
                    salary_month=ym,
                    base_salary=300.0,
                    net_salary=300.0,
                    status="paid",
                    payment_date=today,
                    payment_method="CASH",
                ),
                EmployeeSalary(
                    employee_id=emp2.id,
                    store_id=store.id,
                    salary_month=ym,
                    base_salary=200.0,
                    net_salary=200.0,
                    status="unpaid",
                ),
            ]
        )
        self.db.commit()

        # Fetch Single-Day Report via Grocery Endpoint
        day_rpt = get_grocery_comprehensive_report(
            period="day",
            start_date=today_str,
            end_date=today_str,
            db=self.db,
            store=store,
        )
        cards = day_rpt["summary_cards"]
        secs = day_rpt["sections"]

        # Bills today: Bill1 (680) + Bill2 (90) = 770 (Old Bill3 excluded!)
        self.assertEqual(cards["total_bills"], 2)
        self.assertAlmostEqual(cards["total_sales_revenue"], 770.0, places=2)
        # COGS = 520 + 60 = 580 -> Gross Profit = 190 -> Net Profit = 190 - 120 (exp) - 300 (sal) = -230
        self.assertAlmostEqual(cards["gross_profit"], 190.0, places=2)
        self.assertAlmostEqual(cards["total_store_expenses"], 120.0, places=2)
        self.assertAlmostEqual(cards["total_employee_salary_paid"], 300.0, places=2)
        self.assertAlmostEqual(cards["total_profit"], -230.0, places=2)

        # Stock after bills: Basmati Rice = 20-2-1-1 = 16 @ 60 (960), A2 Ghee = 3-1 = 2 @ 400 (800) => 1760
        self.assertAlmostEqual(cards["total_stock_valuation"], 1760.0, places=2)
        self.assertAlmostEqual(cards["total_incoming_stock_value"], 1500.0, places=2)

        # Sections accuracy & deduplication
        self.assertEqual(secs["bills"]["bill_count"], 2)
        self.assertAlmostEqual(secs["bills"]["paid_amount"], 720.0, places=2)
        self.assertAlmostEqual(secs["bills"]["pending_amount"], 50.0, places=2)

        self.assertEqual(secs["customers"]["total_customers"], 1)
        self.assertEqual(secs["customers"]["active_buyers_count"], 1)
        self.assertAlmostEqual(secs["customers"]["pending_payments"], 50.0, places=2)

        self.assertEqual(secs["suppliers"]["total_suppliers"], 1)
        self.assertAlmostEqual(secs["suppliers"]["total_purchases"], 1500.0, places=2)
        self.assertAlmostEqual(secs["suppliers"]["payments_made"], 500.0, places=2)
        self.assertAlmostEqual(secs["suppliers"]["pending_payments"], 1000.0, places=2)

        self.assertEqual(secs["expenses"]["expense_count"], 1)
        self.assertAlmostEqual(secs["expenses"]["total_expenses"], 120.0, places=2)

        self.assertEqual(secs["employees"]["total_employees"], 2)
        self.assertAlmostEqual(secs["employees"]["salaries_paid"], 300.0, places=2)
        self.assertAlmostEqual(secs["employees"]["pending_salaries"], 200.0, places=2)

        # Low stock check: only A2 Ghee (stock 2 <= threshold 10)
        low_items = secs["inventory"]["low_stock_products"]
        self.assertEqual(len(low_items), 1)
        self.assertEqual(low_items[0]["name"], "A2 Ghee")
        self.assertAlmostEqual(low_items[0]["available_stock"], 2.0, places=2)
        self.assertAlmostEqual(low_items[0]["low_stock_qty"], 10.0, places=2)

        # Custom wide range (30 days) includes Bill3 (90) and EXP-OLD (999)
        wide_rpt = ComprehensiveReportService.build_report(
            self.db,
            store,
            period="custom",
            start_date=(today - datetime.timedelta(days=25)).isoformat(),
            end_date=today_str,
        )
        self.assertEqual(wide_rpt["summary_cards"]["total_bills"], 3)
        self.assertAlmostEqual(wide_rpt["summary_cards"]["total_sales_revenue"], 860.0, places=2)
        self.assertAlmostEqual(wide_rpt["summary_cards"]["total_store_expenses"], 1119.0, places=2)

    def test_02_selective_pdf_sections_formatting_and_clothing_isolation(self):
        user, store = self._register_store("rpt_pdf_clo", "CLOTHING")
        other_user, other_store = self._register_store("rpt_other", "GROCERY")

        # Seed clothing store records
        c_supp = CLOTHING_BUNDLE.Supplier(
            store_id=store.id,
            user_id=user.id,
            supplier_code="CLO_S_1",
            store_name="Surat Mills",
            seller_name="Anil",
            phone="9876543210",
        )
        c_cust = CLOTHING_BUNDLE.Customer(
            store_id=store.id,
            user_id=user.id,
            customer_code="CLO_C_1",
            name="Priya Mehta",
            phone="9898000011",
        )
        self.db.add_all([c_supp, c_cust])
        self.db.flush()

        c_prod = CLOTHING_BUNDLE.Product(
            store_id=store.id,
            user_id=user.id,
            product_code="CLO_P_1",
            name="Silk Saree",
            product_name="Silk Saree",
            supplier_id=c_supp.id,
            purchase_price_with_tax=1000.0,
            selling_price_with_tax=1800.0,
            available_stock=2.0,
            low_stock_enabled=True,
            low_stock_qty=5.0,
        )
        self.db.add(c_prod)
        self.db.flush()

        c_bill = CLOTHING_BUNDLE.Bill(
            store_id=store.id,
            user_id=user.id,
            invoice_code="CLO_B_001",
            customer_type="khata",
            customer_id=c_cust.id,
            subtotal=1800.0,
            total_tax=0.0,
            discount_amount=0.0,
            grand_total=1800.0,
            paid_amount=1000.0,
            payment_method="CARD",
            payment_status="unpaid",
        )
        self.db.add(c_bill)
        self.db.commit()

        # Other store must see 0 bills / 0 customers from clothing store
        other_rpt = ComprehensiveReportService.build_report(self.db, other_store, period="week")
        self.assertEqual(other_rpt["summary_cards"]["total_bills"], 0)
        self.assertEqual(other_rpt["summary_cards"]["total_customers"], 0)

        # Download PDF with only bills & low_stock selected
        clo_rpt = ComprehensiveReportService.build_report(self.db, store, period="day")
        partial_pdf = generate_comprehensive_report_pdf(clo_rpt, selected_sections=["bills", "low_stock"])
        self.assertTrue(partial_pdf.startswith(b"%PDF"))
        text_partial, page_cnt = _extract_pdf_text(partial_pdf)
        self.assertGreaterEqual(page_cnt, 1)
        self.assertIn("Page 1 of", text_partial)
        self.assertIn("Bills & Payment Details", text_partial)
        self.assertIn("Silk Saree", text_partial)
        self.assertNotIn("Store Expenses", text_partial)
        self.assertNotIn("Employee Salary Details", text_partial)

        # Full PDF via Grocery router endpoint works and includes selected all sections
        full_resp = download_grocery_comprehensive_pdf(
            period="day",
            start_date=None,
            end_date=None,
            sections="summary,bills,customers,suppliers,expenses,employees,low_stock",
            db=self.db,
            store=store,
        )
        self.assertEqual(full_resp.media_type, "application/pdf")
        full_text, _ = _extract_pdf_text(full_resp.body)
        self.assertIn("Report Summary", full_text)
        self.assertIn("Employee Salary Details", full_text)

        # RBAC check for all new endpoints
        self.assertEqual(_resolve_route_permission("GET", "/api/reports/comprehensive"), ("reports", "view"))
        self.assertEqual(_resolve_route_permission("GET", "/api/reports/download-pdf"), ("reports", "view"))
        self.assertEqual(_resolve_route_permission("GET", "/api/grocery/dashboard/reports/comprehensive"), ("reports", "view"))
        self.assertEqual(_resolve_route_permission("GET", "/api/clothing/report/download-pdf"), ("reports", "view"))


if __name__ == "__main__":
    unittest.main()
