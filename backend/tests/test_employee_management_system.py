import datetime
import sys
import time
import unittest
from pathlib import Path
from types import SimpleNamespace

from fastapi import HTTPException
from fastapi.security import HTTPAuthorizationCredentials
from starlette.routing import Match

backend_dir = Path(__file__).resolve().parent.parent
if str(backend_dir) not in sys.path:
    sys.path.insert(0, str(backend_dir))

from app.auth.dependencies import (
    enforce_route_rbac,
    get_current_store_context,
    get_current_user,
    get_fast_store_context,
)
from app.auth.schemas import (
    RefreshTokenRequest,
    UpdateProfileRequest,
    UserLoginRequest,
    UserRegisterRequest,
)
from app.auth.service import AuthController
from app.auth.permissions import PERMISSION_MODULES
from app.stores._platform.database import Base, SessionLocal, engine
from app.stores._platform.migrations import ensure_employee_schema
from app.stores.grocery.utils.grocery_migrations import ensure_grocery_schema
from app.stores.grocery.routers.employee_management_router import (
    create_employee,
    delete_employee,
    generate_employee_credentials,
    get_employee_dashboard,
    get_employee_detail,
    get_my_leaves,
    get_my_salaries,
    list_all_leaves,
    list_all_salaries,
    list_employees,
    mark_salary_payment,
    record_employee_salary,
    submit_leave_request,
    review_leave_request,
    toggle_employee_status,
    update_employee,
    update_employee_permissions,
)
from app.stores.grocery.schemas.employee_schema import (
    EmployeeCreate,
    EmployeePermissionsUpdate,
    EmployeeStatusUpdate,
    EmployeeUpdate,
    GenerateCredentialsRequest,
    LeaveCreateRequest,
    LeaveReviewRequest,
    ModulePermissionPayload,
    SalaryCreateRequest,
    SalaryPayRequest,
)
from app.main import app
from app.stores._platform.store_type_model import StoreType
from app.stores.grocery.schemas.grocery_product_schema import GroceryProductCreate
from app.stores.grocery.services.grocery_product_service import GroceryProductService


def _match_route(method: str, path: str):
    def _walk(routes, current_path: str):
        scope = {
            "type": "http",
            "method": method.upper(),
            "path": current_path,
            "root_path": "",
            "scheme": "http",
            "headers": [],
        }
        for route in routes:
            if hasattr(route, "original_router") and hasattr(route, "include_context"):
                prefix = route.include_context.prefix or ""
                if prefix and not current_path.startswith(prefix):
                    continue
                sub_path = current_path[len(prefix):] if prefix else current_path
                if not sub_path.startswith("/"):
                    sub_path = "/" + sub_path
                found = _walk(route.original_router.routes, sub_path)
                if found[0] is not None or found[1] is not None:
                    return found
                continue
            match, _ = route.matches(scope)
            if match == Match.FULL:
                return getattr(route, "name", None), getattr(route, "endpoint", None)
        return None, None

    return _walk(app.router.routes, path)


def _fake_request(method: str, path: str):
    return SimpleNamespace(method=method.upper(), url=SimpleNamespace(path=path))


class TestEmployeeManagementSystem(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        Base.metadata.create_all(bind=engine)
        ensure_grocery_schema(engine)
        ensure_employee_schema(engine)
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

    def _register_owner(self, prefix: str, store_type_code: str = "grocery"):
        ts = int(datetime.datetime.now().timestamp() * 1000000)
        email = f"{prefix}_{ts}@example.com"
        res = AuthController.register(
            self.db,
            UserRegisterRequest(
                name=f"Owner {prefix}",
                email=email,
                phone="9876543210",
                store_type_code=store_type_code,
                store_name=f"{prefix} Store",
                password="Owner@Password123",
            ),
        )
        user = get_current_user(
            credentials=HTTPAuthorizationCredentials(scheme="Bearer", credentials=res.access_token),
            db=self.db,
        )
        ctx = get_current_store_context(db=self.db, current_user=user)
        return res.access_token, user, ctx

    def test_01_route_registration(self):
        for method, path in [
            ("GET", "/api/employees/"),
            ("POST", "/api/employees/"),
            ("GET", "/api/employees/salaries/all"),
            ("GET", "/api/employees/leaves/all"),
            ("GET", "/api/employees/1"),
            ("PUT", "/api/employees/1"),
            ("PATCH", "/api/employees/1/status"),
            ("DELETE", "/api/employees/1"),
            ("POST", "/api/employees/1/credentials"),
            ("PUT", "/api/employees/1/permissions"),
            ("GET", "/api/employee-portal/dashboard"),
            ("GET", "/api/employee-portal/salaries"),
            ("GET", "/api/employee-portal/leaves"),
            ("POST", "/api/employee-portal/leaves"),
        ]:
            name, ep = _match_route(method, path)
            self.assertIsNotNone(ep, f"Missing route: {method} {path}")

    def test_02_full_employee_crud_credentials_permissions_salary_leave_and_isolation(self):
        # 1. Two isolated store owners
        owner1_tok, owner1, owner1_ctx = self._register_owner("emp_owner1", "grocery")
        owner2_tok, owner2, owner2_ctx = self._register_owner("emp_owner2", "grocery")

        # Verify zero demo employees on brand-new store
        empty_list = list_employees(search=None, status_filter="all", role=None, page=1, limit=50, db=self.db, ctx=owner1_ctx)
        self.assertEqual(empty_list["total"], 0)
        self.assertEqual(empty_list["items"], [])
        self.assertEqual(empty_list["summary"]["monthly_payroll"], 0.0)

        # 2. Owner creates a Cashier employee with credentials
        emp_email = f"cashier_{owner1_ctx.store_id}_{int(time.time() * 1000)}@example.com"
        emp = create_employee(
            payload=EmployeeCreate(
                name="Ramesh Kumar",
                phone="9898112233",
                email=emp_email,
                address="MG Road, Ahmedabad",
                role="Cashier",
                salary=14500.0,
                joining_date="2026-12-01",
                generate_credentials=True,
            ),
            db=self.db,
            ctx=owner1_ctx,
        )
        emp_id = emp["id"]
        self.assertEqual(emp["name"], "Ramesh Kumar")
        self.assertEqual(emp["role"], "Cashier")
        self.assertEqual(emp["salary"], 14500.0)
        self.assertTrue(emp["has_login"])
        temp_pw = emp["credentials"]["temporary_password"]
        self.assertGreaterEqual(len(temp_pw), 8)

        # 3. Cross-store isolation: Store2 owner cannot read Store1 employee
        with self.assertRaises(HTTPException) as cm_cross:
            get_employee_detail(employee_id=emp_id, db=self.db, ctx=owner2_ctx)
        self.assertEqual(cm_cross.exception.status_code, 404)

        # 4. Update employee details
        updated = update_employee(
            employee_id=emp_id,
            payload=EmployeeUpdate(salary=16000.0, address="CG Road, Ahmedabad"),
            db=self.db,
            ctx=owner1_ctx,
        )
        self.assertEqual(updated["salary"], 16000.0)
        self.assertEqual(updated["address"], "CG Road, Ahmedabad")

        # 5. Configure Cashier permissions: Billing (view+add), Products (view ONLY), all else OFF
        perms_dict = {
            mod: ModulePermissionPayload(
                view=(mod in ("billing", "products")),
                add=(mod == "billing"),
                update=False,
                delete=False,
            )
            for mod in PERMISSION_MODULES
        }
        perm_res = update_employee_permissions(
            employee_id=emp_id,
            payload=EmployeePermissionsUpdate(permissions=perms_dict),
            db=self.db,
            ctx=owner1_ctx,
        )
        self.assertTrue(perm_res["permissions"]["billing"]["add"])
        self.assertTrue(perm_res["permissions"]["products"]["view"])
        self.assertFalse(perm_res["permissions"]["products"]["add"])

        # Add a product in store 1
        GroceryProductService.create_product(
            self.db,
            owner1_ctx.store_id,
            GroceryProductCreate(
                name="Basmati Rice 1kg",
                purchase_price_with_tax=90.0,
                selling_price_with_tax=120.0,
                selling_gst_rate=5.0,
                available_stock=50.0,
            ),
        )

        # 6. Employee logs in using generated credentials
        login_res = AuthController.login(
            self.db, UserLoginRequest(email=emp_email, password=temp_pw)
        )
        emp_tok = login_res.access_token
        emp_refresh = login_res.refresh_token
        self.assertEqual(login_res.user.account_type, "employee")
        self.assertEqual(login_res.user.role, "employee")
        self.assertEqual(login_res.user.job_role, "Cashier")
        self.assertEqual(login_res.user.employee_id, emp_id)
        self.assertTrue(login_res.user.permissions["products"]["view"])
        self.assertFalse(login_res.user.permissions["products"]["delete"])

        # Test employee update_profile (verifies StoreService import fix in auth/service.py)
        emp_creds = HTTPAuthorizationCredentials(scheme="Bearer", credentials=emp_tok)
        emp_user = get_current_user(credentials=emp_creds, db=self.db)
        prof_upd = AuthController.update_profile(
            self.db, emp_user, UpdateProfileRequest(phone="9898112244")
        )
        self.assertEqual(prof_upd.phone, "9898112244")
        self.assertEqual(prof_upd.account_type, "employee")

        # Refresh token works for employee
        ref_res = AuthController.refresh(self.db, RefreshTokenRequest(refresh_token=emp_refresh))
        self.assertEqual(ref_res.user.account_type, "employee")
        emp_tok = ref_res.access_token
        emp_creds = HTTPAuthorizationCredentials(scheme="Bearer", credentials=emp_tok)
        emp_user = get_current_user(credentials=emp_creds, db=self.db)
        emp_ctx = get_fast_store_context(db=self.db, current_user=emp_user)

        # 7. Backend RBAC Enforcement via enforce_route_rbac
        # Permitted:
        enforce_route_rbac(_fake_request("GET", "/api/grocery/products"), emp_creds, self.db)
        enforce_route_rbac(_fake_request("POST", "/api/grocery/billing/make-bill"), emp_creds, self.db)
        enforce_route_rbac(_fake_request("GET", "/api/v1/clothing/product"), emp_creds, self.db)

        # Restricted:
        for method, path in [
            ("POST", "/api/grocery/products"),
            ("PUT", "/api/grocery/products/1"),
            ("DELETE", "/api/grocery/products/1"),
            ("POST", "/api/grocery/products/1/stock"),
            ("GET", "/api/grocery/customers"),
            ("GET", "/api/reports/inventory-valuation"),
            ("GET", "/api/expenses"),
            ("PUT", "/api/stores/info"),
            ("GET", "/api/grocery/backup/export"),
        ]:
            with self.assertRaises(HTTPException, msg=f"Expected 403 for {method} {path}") as cm:
                enforce_route_rbac(_fake_request(method, path), emp_creds, self.db)
            self.assertEqual(cm.exception.status_code, 403)

        # 8. Salary management
        sal = record_employee_salary(
            employee_id=emp_id,
            payload=SalaryCreateRequest(
                salary_month="2026-12",
                base_salary=16000.0,
                bonus=1000.0,
                deductions=500.0,
                status="unpaid",
            ),
            db=self.db,
            ctx=owner1_ctx,
        )
        self.assertEqual(sal["net_salary"], 16500.0)
        self.assertEqual(sal["status"], "unpaid")

        paid_sal = mark_salary_payment(
            salary_id=sal["id"],
            payload=SalaryPayRequest(status="paid", payment_method="UPI", payment_date="2026-12-05"),
            db=self.db,
            ctx=owner1_ctx,
        )
        self.assertEqual(paid_sal["status"], "paid")
        self.assertEqual(paid_sal["payment_date"], "2026-12-05")

        all_sals = list_all_salaries(
            month="2026-12", status_filter="paid", employee_id=None, page=1, limit=50, db=self.db, ctx=owner1_ctx
        )
        self.assertEqual(all_sals["total"], 1)
        self.assertEqual(all_sals["summary"]["paid_total"], 16500.0)

        # 9. Leave management
        lv = submit_leave_request(
            payload=LeaveCreateRequest(
                leave_type="casual",
                start_date="2026-12-10",
                end_date="2026-12-11",
                reason="Family function",
            ),
            db=self.db,
            ctx=emp_ctx,
        )
        self.assertEqual(lv["days_count"], 2)
        self.assertEqual(lv["status"], "pending")

        all_lvs = list_all_leaves(
            status_filter="pending", employee_id=None, page=1, limit=50, db=self.db, ctx=owner1_ctx
        )
        self.assertEqual(all_lvs["total"], 1)

        lv_rev = review_leave_request(
            leave_id=lv["id"],
            payload=LeaveReviewRequest(status="approved", owner_remark="Approved"),
            db=self.db,
            ctx=owner1_ctx,
        )
        self.assertEqual(lv_rev["status"], "approved")

        # 10. Employee portal dashboard + own salaries/leaves + performance check
        t0 = time.perf_counter()
        portal = get_employee_dashboard(db=self.db, ctx=emp_ctx)
        elapsed_ms = (time.perf_counter() - t0) * 1000
        self.assertEqual(portal["employee"]["id"], emp_id)
        self.assertEqual(portal["salary_summary"]["total_paid_received"], 16500.0)
        self.assertEqual(portal["leave_summary"]["approved"], 1)
        self.assertLess(elapsed_ms, 500.0)

        my_sals = get_my_salaries(page=1, limit=24, db=self.db, ctx=emp_ctx)
        self.assertEqual(my_sals["total"], 1)
        my_lvs = get_my_leaves(page=1, limit=30, db=self.db, ctx=emp_ctx)
        self.assertEqual(my_lvs["total"], 1)

        # 11. Deactivate employee -> blocks API & login immediately
        deact = toggle_employee_status(
            employee_id=emp_id,
            payload=EmployeeStatusUpdate(is_active=False),
            db=self.db,
            ctx=owner1_ctx,
        )
        self.assertFalse(deact["is_active"])

        with self.assertRaises(HTTPException) as cm_blk:
            enforce_route_rbac(_fake_request("GET", "/api/grocery/products"), emp_creds, self.db)
        self.assertIn(cm_blk.exception.status_code, (401, 403))

        with self.assertRaises(HTTPException) as cm_lgn:
            AuthController.login(self.db, UserLoginRequest(email=emp_email, password=temp_pw))
        self.assertEqual(cm_lgn.exception.status_code, 403)

        # Reactivate + reset credentials
        toggle_employee_status(
            employee_id=emp_id, payload=EmployeeStatusUpdate(is_active=True), db=self.db, ctx=owner1_ctx
        )
        new_creds = generate_employee_credentials(
            employee_id=emp_id, payload=GenerateCredentialsRequest(), db=self.db, ctx=owner1_ctx
        )
        self.assertNotEqual(new_creds["temporary_password"], temp_pw)

        relogin = AuthController.login(
            self.db, UserLoginRequest(email=emp_email, password=new_creds["temporary_password"])
        )
        self.assertEqual(relogin.user.employee_id, emp_id)

        # 12. Delete employee -> removes from list and blocks login
        del_res = delete_employee(employee_id=emp_id, db=self.db, ctx=owner1_ctx)
        self.assertTrue(del_res["success"])

        after_del = list_employees(search=None, status_filter="all", role=None, page=1, limit=50, db=self.db, ctx=owner1_ctx)
        self.assertEqual(after_del["total"], 0)

        with self.assertRaises(HTTPException) as cm_del_lgn:
            AuthController.login(
                self.db, UserLoginRequest(email=emp_email, password=new_creds["temporary_password"])
            )
        self.assertEqual(cm_del_lgn.exception.status_code, 403)


if __name__ == "__main__":
    unittest.main()
