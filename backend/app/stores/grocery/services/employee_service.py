"""Employee Management System and Employee Self-Service Portal business logic."""
import datetime
from typing import Any, Dict, Optional
from fastapi import HTTPException, status
from sqlalchemy.orm import Session

from app.auth.dependencies import load_employee_permissions_map
from app.auth.permissions import PERMISSION_MODULES
from app.auth.security import get_password_hash
from app.auth.store_user_model import StoreUser
from app.auth.user_model import User
from app.stores._platform.store_model import Store
from ..models.employee_model import (
    Employee,
    EmployeeLeave,
    EmployeePermission,
    EmployeeSalary,
)
from ..repositories.employee_repository import EmployeeRepository
from ..schemas.employee_schema import (
    EmployeeCreate,
    EmployeeUpdate,
    GenerateCredentialsRequest,
    LeaveCreateRequest,
    LeaveReviewRequest,
    ModulePermissionPayload,
    SalaryCreateRequest,
    SalaryPayRequest,
)
from ..utils.employee_utils import (
    generate_secure_password,
    invalidate_employee_caches,
    parse_employee_date,
    serialize_employee,
    serialize_leave,
    serialize_permissions,
    serialize_salary,
)


class EmployeeManagementService:
    @staticmethod
    def _next_employee_code(db: Session, store_id: int) -> str:
        seq = EmployeeRepository.count_store_employees(db, store_id) + 1
        return f"EMP-{seq:03d}"

    @staticmethod
    def _upsert_permissions(
        db: Session,
        emp: Employee,
        perm_payload: Optional[Dict[str, ModulePermissionPayload]],
    ) -> None:
        existing = {
            (p.module or "").lower(): p
            for p in EmployeeRepository.get_permissions_by_employee(db, emp.id)
        }
        for mod in PERMISSION_MODULES:
            item = (perm_payload or {}).get(mod)
            view_v = bool(item.view) if item else False
            add_v = bool(item.add) if item else False
            upd_v = bool(item.update) if item else False
            del_v = bool(item.delete) if item else False
            if mod in existing:
                row = existing[mod]
                row.can_view = view_v
                row.can_add = add_v
                row.can_update = upd_v
                row.can_delete = del_v
            else:
                db.add(
                    EmployeePermission(
                        employee_id=emp.id,
                        store_id=emp.store_id,
                        module=mod,
                        can_view=view_v,
                        can_add=add_v,
                        can_update=upd_v,
                        can_delete=del_v,
                    )
                )

    @staticmethod
    def get_employee_or_404(db: Session, store_id: int, employee_id: int) -> Employee:
        emp = EmployeeRepository.get_by_id(db, store_id, employee_id)
        if not emp:
            raise HTTPException(status_code=404, detail="Employee not found.")
        return emp

    @staticmethod
    def list_employees(
        db: Session,
        store_id: int,
        search: Optional[str] = None,
        status_filter: str = "all",
        role_filter: Optional[str] = None,
        page: int = 1,
        limit: int = 50,
    ) -> Dict[str, Any]:
        cur_month = datetime.date.today().strftime("%Y-%m")
        summary = EmployeeRepository.get_store_summary_stats(db, store_id, cur_month)
        rows, total = EmployeeRepository.list_filtered(
            db,
            store_id,
            search=search,
            status_filter=status_filter,
            role_filter=role_filter,
            page=page,
            limit=limit,
        )

        emp_ids = [e.id for e in rows]
        sal_map = EmployeeRepository.get_salary_map_for_month(db, store_id, emp_ids, cur_month)
        leave_count_map = EmployeeRepository.get_pending_leave_counts(db, store_id, emp_ids)

        return {
            "items": [
                serialize_employee(
                    e,
                    latest_salary=sal_map.get(e.id),
                    pending_leaves_count=leave_count_map.get(e.id, 0),
                )
                for e in rows
            ],
            "total": total,
            "page": page,
            "limit": limit,
            "summary": summary,
        }

    @staticmethod
    def create_employee(db: Session, store: Store, payload: EmployeeCreate) -> Dict[str, Any]:
        jdate = parse_employee_date(payload.joining_date) or datetime.date.today()
        emp_code = EmployeeManagementService._next_employee_code(db, store.id)

        emp = Employee(
            store_id=store.id,
            employee_code=emp_code,
            name=payload.name.strip(),
            phone=payload.phone.strip(),
            email=payload.email,
            address=payload.address.strip() if payload.address else None,
            role=payload.role.strip() or "Staff",
            salary=float(payload.salary or 0.0),
            joining_date=jdate,
            hire_date=datetime.datetime.combine(jdate, datetime.time.min),
            notes=payload.notes.strip() if payload.notes else None,
            is_active=payload.is_active,
            is_deleted=False,
        )
        db.add(emp)
        db.flush()

        EmployeeManagementService._upsert_permissions(db, emp, payload.permissions)

        credentials_info = None
        if payload.generate_credentials:
            if not emp.email:
                db.rollback()
                raise HTTPException(
                    status_code=status.HTTP_400_BAD_REQUEST,
                    detail="Employee email is required to generate login credentials.",
                )
            credentials_info = EmployeeManagementService._assign_credentials(
                db,
                store,
                emp,
                email=emp.email,
                plain_password=payload.password,
            )

        db.commit()
        db.refresh(emp)
        res = serialize_employee(emp)
        if credentials_info:
            res["credentials"] = credentials_info
        return res

    @staticmethod
    def get_employee_detail(db: Session, store_id: int, employee_id: int) -> Dict[str, Any]:
        emp = EmployeeManagementService.get_employee_or_404(db, store_id, employee_id)
        cur_month = datetime.date.today().strftime("%Y-%m")
        latest_sal = EmployeeRepository.get_salary_for_month(db, emp.id, cur_month)
        recent_salaries = EmployeeRepository.list_recent_salaries_for_employee(db, emp.id, limit=12)
        recent_leaves = EmployeeRepository.list_recent_leaves_for_employee(db, emp.id, limit=20)
        pending_cnt = sum(1 for lv in recent_leaves if lv.status == "pending")
        data = serialize_employee(emp, latest_salary=latest_sal, pending_leaves_count=pending_cnt)
        data["salary_history"] = [serialize_salary(s, emp) for s in recent_salaries]
        data["leave_history"] = [serialize_leave(l, emp) for l in recent_leaves]
        return data

    @staticmethod
    def update_employee(
        db: Session,
        store_id: int,
        employee_id: int,
        payload: EmployeeUpdate,
    ) -> Dict[str, Any]:
        emp = EmployeeManagementService.get_employee_or_404(db, store_id, employee_id)

        if payload.name is not None:
            emp.name = payload.name.strip()
        if payload.phone is not None:
            emp.phone = payload.phone.strip()
        if payload.email is not None:
            emp.email = payload.email
        if payload.address is not None:
            emp.address = payload.address.strip() if payload.address else None
        if payload.role is not None:
            emp.role = payload.role.strip()
        if payload.salary is not None:
            emp.salary = float(payload.salary)
        if payload.joining_date is not None:
            jdate = parse_employee_date(payload.joining_date)
            if jdate:
                emp.joining_date = jdate
                emp.hire_date = datetime.datetime.combine(jdate, datetime.time.min)
        if payload.notes is not None:
            emp.notes = payload.notes.strip() if payload.notes else None
        if payload.is_active is not None:
            emp.is_active = payload.is_active
            EmployeeRepository.sync_linked_user_status(db, emp, payload.is_active)

        if emp.user_id:
            linked_user = EmployeeRepository.find_user_by_id(db, emp.user_id)
            if linked_user:
                parts = emp.name.strip().split(maxsplit=1)
                linked_user.first_name = parts[0]
                linked_user.surname = parts[1] if len(parts) > 1 else ""
                linked_user.phone = emp.phone

        invalidate_employee_caches(db, emp, revoke_tokens=(payload.is_active is False))
        db.commit()
        db.refresh(emp)
        return serialize_employee(emp)

    @staticmethod
    def toggle_status(db: Session, store_id: int, employee_id: int, is_active: bool) -> Dict[str, Any]:
        emp = EmployeeManagementService.get_employee_or_404(db, store_id, employee_id)
        emp.is_active = is_active
        EmployeeRepository.sync_linked_user_status(db, emp, is_active)
        invalidate_employee_caches(db, emp, revoke_tokens=(not is_active))
        db.commit()
        db.refresh(emp)
        return serialize_employee(emp)

    @staticmethod
    def delete_employee(db: Session, store_id: int, employee_id: int) -> Dict[str, Any]:
        emp = EmployeeManagementService.get_employee_or_404(db, store_id, employee_id)
        emp.is_deleted = True
        emp.is_active = False
        EmployeeRepository.sync_linked_user_status(db, emp, False)
        invalidate_employee_caches(db, emp, revoke_tokens=True)
        db.commit()
        return {"success": True, "message": "Employee deleted successfully."}

    @staticmethod
    def _assign_credentials(
        db: Session,
        store: Store,
        emp: Employee,
        email: str,
        plain_password: Optional[str] = None,
    ) -> Dict[str, Any]:
        norm_email = email.strip().lower()
        temp_password = plain_password.strip() if plain_password else generate_secure_password(10)
        if len(temp_password) < 6:
            raise HTTPException(
                status_code=status.HTTP_400_BAD_REQUEST,
                detail="Password must be at least 6 characters long.",
            )

        existing_user = EmployeeRepository.find_user_by_email(db, norm_email)
        if existing_user and existing_user.id != emp.user_id:
            owns_store = EmployeeRepository.find_owned_store(db, existing_user.id)
            other_emp = EmployeeRepository.find_other_active_employee(db, existing_user.id, emp.id)
            if owns_store or other_emp:
                raise HTTPException(
                    status_code=status.HTTP_409_CONFLICT,
                    detail="This email is already in use by another account. Please choose a different login email.",
                )

        parts = emp.name.strip().split(maxsplit=1)
        first_name = parts[0]
        surname = parts[1] if len(parts) > 1 else ""
        pw_hash = get_password_hash(temp_password)
        st_name = store.store_type or "Retail Store"

        if emp.user_id:
            user = EmployeeRepository.find_user_by_id(db, emp.user_id)
            if user:
                user.email = norm_email
                user.hashed_password = pw_hash
                user.first_name = first_name
                user.surname = surname
                user.phone = emp.phone
                user.role = "employee"
                user.is_active = emp.is_active
            else:
                emp.user_id = None

        if not emp.user_id:
            if existing_user:
                user = existing_user
                user.hashed_password = pw_hash
                user.first_name = first_name
                user.surname = surname
                user.phone = emp.phone
                user.role = "employee"
                user.is_active = emp.is_active
            else:
                user = User(
                    first_name=first_name,
                    surname=surname,
                    email=norm_email,
                    phone=emp.phone,
                    store_type=st_name,
                    shop_category=st_name,
                    shop_category_id=store.shop_category_id,
                    hashed_password=pw_hash,
                    role="employee",
                    is_active=emp.is_active,
                )
                db.add(user)
                db.flush()
            emp.user_id = user.id

        su = EmployeeRepository.find_store_user(db, store.id, emp.user_id)
        if su:
            su.role = "STAFF"
            su.is_active = emp.is_active
        else:
            db.add(
                StoreUser(
                    store_id=store.id,
                    user_id=emp.user_id,
                    role="STAFF",
                    is_active=emp.is_active,
                )
            )

        emp.email = norm_email
        emp.login_email = norm_email
        emp.has_login = True
        emp.last_credential_generated_at = datetime.datetime.now(datetime.timezone.utc)
        invalidate_employee_caches(db, emp, revoke_tokens=True)

        return {
            "employee_id": emp.id,
            "employee_code": emp.employee_code or f"EMP-{emp.id:03d}",
            "login_email": norm_email,
            "temporary_password": temp_password,
            "has_login": True,
        }

    @staticmethod
    def generate_credentials(
        db: Session,
        store: Store,
        employee_id: int,
        payload: GenerateCredentialsRequest,
    ) -> Dict[str, Any]:
        emp = EmployeeManagementService.get_employee_or_404(db, store.id, employee_id)
        target_email = payload.email or emp.login_email or emp.email
        if not target_email:
            raise HTTPException(
                status_code=status.HTTP_400_BAD_REQUEST,
                detail="Please provide a valid email address to generate login credentials.",
            )
        creds = EmployeeManagementService._assign_credentials(
            db, store, emp, email=target_email, plain_password=payload.password
        )
        db.commit()
        return creds

    @staticmethod
    def update_permissions(
        db: Session,
        store_id: int,
        employee_id: int,
        perm_payload: Dict[str, ModulePermissionPayload],
    ) -> Dict[str, Any]:
        emp = EmployeeManagementService.get_employee_or_404(db, store_id, employee_id)
        EmployeeManagementService._upsert_permissions(db, emp, perm_payload)
        invalidate_employee_caches(db, emp, revoke_tokens=False)
        db.commit()
        db.refresh(emp)
        return {
            "employee_id": emp.id,
            "permissions": load_employee_permissions_map(db, emp.id),
        }

    # --- Salary Management ---

    @staticmethod
    def record_or_update_salary(
        db: Session,
        store_id: int,
        owner_user_id: int,
        employee_id: int,
        payload: SalaryCreateRequest,
    ) -> Dict[str, Any]:
        emp = EmployeeManagementService.get_employee_or_404(db, store_id, employee_id)
        base = float(payload.base_salary if payload.base_salary is not None else (emp.salary or 0.0))
        bonus = float(payload.bonus or 0.0)
        deductions = float(payload.deductions or 0.0)
        net = round(max(0.0, base + bonus - deductions), 2)
        st = (payload.status or "unpaid").strip().lower()
        if st not in ("paid", "unpaid"):
            raise HTTPException(status_code=400, detail="Salary status must be 'paid' or 'unpaid'.")

        pdate = parse_employee_date(payload.payment_date)
        if st == "paid" and not pdate:
            pdate = datetime.date.today()
        if st == "unpaid":
            pdate = None

        existing = EmployeeRepository.get_salary_for_month(db, emp.id, payload.salary_month)
        if existing:
            existing.base_salary = base
            existing.bonus = bonus
            existing.deductions = deductions
            existing.net_salary = net
            existing.status = st
            existing.payment_date = pdate
            existing.payment_method = payload.payment_method
            existing.notes = payload.notes
            if st == "paid":
                existing.paid_by_user_id = owner_user_id
            sal = existing
        else:
            sal = EmployeeSalary(
                employee_id=emp.id,
                store_id=store_id,
                salary_month=payload.salary_month,
                base_salary=base,
                bonus=bonus,
                deductions=deductions,
                net_salary=net,
                status=st,
                payment_date=pdate,
                payment_method=payload.payment_method,
                notes=payload.notes,
                paid_by_user_id=owner_user_id if st == "paid" else None,
            )
            db.add(sal)

        db.commit()
        db.refresh(sal)
        return serialize_salary(sal, emp)

    @staticmethod
    def pay_salary(
        db: Session,
        store_id: int,
        owner_user_id: int,
        salary_id: int,
        payload: SalaryPayRequest,
    ) -> Dict[str, Any]:
        sal = EmployeeRepository.get_salary_by_id(db, store_id, salary_id)
        if not sal:
            raise HTTPException(status_code=404, detail="Salary record not found.")

        st = (payload.status or "paid").strip().lower()
        if st not in ("paid", "unpaid"):
            raise HTTPException(status_code=400, detail="Status must be 'paid' or 'unpaid'.")

        if payload.bonus is not None:
            sal.bonus = float(payload.bonus)
        if payload.deductions is not None:
            sal.deductions = float(payload.deductions)
        sal.net_salary = round(
            max(0.0, float(sal.base_salary or 0.0) + float(sal.bonus or 0.0) - float(sal.deductions or 0.0)),
            2,
        )

        sal.status = st
        if st == "paid":
            sal.payment_date = parse_employee_date(payload.payment_date) or datetime.date.today()
            sal.payment_method = payload.payment_method or sal.payment_method or "CASH"
            sal.paid_by_user_id = owner_user_id
        else:
            sal.payment_date = None
            sal.paid_by_user_id = None

        if payload.notes is not None:
            sal.notes = payload.notes

        db.commit()
        db.refresh(sal)
        emp = EmployeeRepository.get_simple_by_id(db, sal.employee_id)
        return serialize_salary(sal, emp)

    @staticmethod
    def list_salaries(
        db: Session,
        store_id: int,
        month: Optional[str] = None,
        status_filter: str = "all",
        employee_id: Optional[int] = None,
        page: int = 1,
        limit: int = 50,
    ) -> Dict[str, Any]:
        rows, total, summary = EmployeeRepository.list_salaries(
            db,
            store_id,
            month=month,
            status_filter=status_filter,
            employee_id=employee_id,
            page=page,
            limit=limit,
        )
        return {
            "items": [serialize_salary(r) for r in rows],
            "total": total,
            "page": page,
            "limit": limit,
            "summary": summary,
        }

    # --- Leave Management (Owner) ---

    @staticmethod
    def list_leaves(
        db: Session,
        store_id: int,
        status_filter: str = "all",
        employee_id: Optional[int] = None,
        page: int = 1,
        limit: int = 50,
    ) -> Dict[str, Any]:
        rows, total, cmap = EmployeeRepository.list_leaves(
            db,
            store_id,
            status_filter=status_filter,
            employee_id=employee_id,
            page=page,
            limit=limit,
        )
        return {
            "items": [serialize_leave(r) for r in rows],
            "total": total,
            "page": page,
            "limit": limit,
            "summary": {
                "pending": cmap.get("pending", 0),
                "approved": cmap.get("approved", 0),
                "rejected": cmap.get("rejected", 0),
            },
        }

    @staticmethod
    def review_leave(
        db: Session,
        store_id: int,
        owner_user_id: int,
        leave_id: int,
        payload: LeaveReviewRequest,
    ) -> Dict[str, Any]:
        lv = EmployeeRepository.get_leave_by_id(db, store_id, leave_id)
        if not lv:
            raise HTTPException(status_code=404, detail="Leave request not found.")
        lv.status = payload.status
        lv.owner_remark = payload.owner_remark.strip() if payload.owner_remark else None
        lv.reviewed_by_user_id = owner_user_id
        lv.reviewed_at = datetime.datetime.now(datetime.timezone.utc)
        db.commit()
        db.refresh(lv)
        return serialize_leave(lv)


class EmployeePortalService:
    @staticmethod
    def get_current_employee(db: Session, store_id: int, user_id: int) -> Employee:
        emp = EmployeeRepository.get_by_user_id(db, store_id, user_id)
        if not emp:
            raise HTTPException(
                status_code=status.HTTP_403_FORBIDDEN,
                detail="Employee profile not found for this account.",
            )
        if not emp.is_active:
            raise HTTPException(
                status_code=status.HTTP_403_FORBIDDEN,
                detail="Your employee account has been deactivated. Please contact the store owner.",
            )
        return emp

    @staticmethod
    def get_dashboard(db: Session, store: Store, user: User) -> Dict[str, Any]:
        emp = EmployeePortalService.get_current_employee(db, store.id, user.id)
        perms = serialize_permissions(emp)
        permitted_modules = [
            mod for mod, actions in perms.items() if any(actions.values())
        ]

        recent_salaries = EmployeeRepository.list_recent_salaries_for_employee(db, emp.id, limit=6)
        recent_leaves = EmployeeRepository.list_recent_leaves_for_employee(db, emp.id, limit=10)
        paid_total = EmployeeRepository.get_employee_paid_salary_total(db, emp.id)
        leave_counts = EmployeeRepository.get_employee_leave_counts(db, emp.id)

        latest_sal = recent_salaries[0] if recent_salaries else None
        return {
            "employee": serialize_employee(
                emp,
                latest_salary=latest_sal,
                pending_leaves_count=leave_counts.get("pending", 0),
            ),
            "store": {
                "id": store.id,
                "name": store.name or "Tulsi Mart Store",
                "code": store.code or store.store_code,
                "store_type": store.store_type or "Retail Store",
                "currency_symbol": store.currency_symbol or "₹",
            },
            "permissions": perms,
            "permitted_modules": permitted_modules,
            "salary_summary": {
                "monthly_salary": float(emp.salary or 0.0),
                "total_paid_received": paid_total,
                "latest_record": serialize_salary(latest_sal, emp) if latest_sal else None,
            },
            "recent_salaries": [serialize_salary(s, emp) for s in recent_salaries],
            "leave_summary": {
                "pending": leave_counts.get("pending", 0),
                "approved": leave_counts.get("approved", 0),
                "rejected": leave_counts.get("rejected", 0),
            },
            "recent_leaves": [serialize_leave(l, emp) for l in recent_leaves],
        }

    @staticmethod
    def list_my_salaries(
        db: Session, store_id: int, user_id: int, page: int = 1, limit: int = 24
    ) -> Dict[str, Any]:
        emp = EmployeePortalService.get_current_employee(db, store_id, user_id)
        rows, total = EmployeeRepository.list_employee_salaries_paginated(
            db, emp.id, page=page, limit=limit
        )
        return {
            "items": [serialize_salary(s, emp) for s in rows],
            "total": total,
            "page": page,
            "limit": limit,
        }

    @staticmethod
    def list_my_leaves(
        db: Session, store_id: int, user_id: int, page: int = 1, limit: int = 30
    ) -> Dict[str, Any]:
        emp = EmployeePortalService.get_current_employee(db, store_id, user_id)
        rows, total = EmployeeRepository.list_employee_leaves_paginated(
            db, emp.id, page=page, limit=limit
        )
        return {
            "items": [serialize_leave(l, emp) for l in rows],
            "total": total,
            "page": page,
            "limit": limit,
        }

    @staticmethod
    def request_leave(
        db: Session, store_id: int, user_id: int, payload: LeaveCreateRequest
    ) -> Dict[str, Any]:
        emp = EmployeePortalService.get_current_employee(db, store_id, user_id)
        sdate = parse_employee_date(payload.start_date)
        edate = parse_employee_date(payload.end_date)
        if not sdate or not edate:
            raise HTTPException(status_code=400, detail="Valid start_date and end_date are required.")
        if edate < sdate:
            raise HTTPException(status_code=400, detail="End date cannot be earlier than start date.")
        days_count = (edate - sdate).days + 1
        lv = EmployeeLeave(
            employee_id=emp.id,
            store_id=store_id,
            leave_type=payload.leave_type.strip().lower() or "casual",
            start_date=sdate,
            end_date=edate,
            days_count=days_count,
            reason=payload.reason.strip(),
            status="pending",
        )
        db.add(lv)
        db.commit()
        db.refresh(lv)
        return serialize_leave(lv, emp)
