import datetime
import secrets
import string
from typing import Any, Dict, List, Optional, Tuple
from fastapi import HTTPException, status
from sqlalchemy import func, or_
from sqlalchemy.orm import Session, selectinload

from app.auth.dependencies import load_employee_permissions_map
from app.common.cache import CacheService
from app.common.permissions import PERMISSION_MODULES, empty_permissions_map
from app.common.redis_client import redis_client
from app.common.security import get_password_hash
from app.models.employee import (
    Employee,
    EmployeeLeave,
    EmployeePermission,
    EmployeeSalary,
)
from app.models.refresh_token import RefreshToken
from app.models.store import Store
from app.models.store_user import StoreUser
from app.models.user import User
from .schemas import (
    EmployeeCreate,
    EmployeeUpdate,
    GenerateCredentialsRequest,
    LeaveCreateRequest,
    LeaveReviewRequest,
    ModulePermissionPayload,
    SalaryCreateRequest,
    SalaryPayRequest,
)


def _parse_date(raw: Optional[str]) -> Optional[datetime.date]:
    if not raw:
        return None
    s = str(raw).strip()[:10]
    try:
        return datetime.date.fromisoformat(s)
    except ValueError:
        raise HTTPException(
            status_code=status.HTTP_400_BAD_REQUEST,
            detail=f"Invalid date format '{raw}'. Expected YYYY-MM-DD.",
        )


def _generate_secure_password(length: int = 10) -> str:
    upper = "ABCDEFGHJKLMNPQRSTUVWXYZ"
    lower = "abcdefghijkmnopqrstuvwxyz"
    digits = "23456789"
    special = "@#$!%&*"
    all_chars = upper + lower + digits + special
    chars = [
        secrets.choice(upper),
        secrets.choice(lower),
        secrets.choice(digits),
        secrets.choice(special),
    ] + [secrets.choice(all_chars) for _ in range(max(4, length - 4))]
    secrets.SystemRandom().shuffle(chars)
    return "".join(chars)


def _invalidate_employee_caches(db: Session, emp: Employee, revoke_tokens: bool = False) -> None:
    if not emp.user_id:
        return
    try:
        CacheService.invalidate_user(emp.user_id, emp.email or emp.login_email)
        redis_client.delete(
            f"tulsimart:auth:me:{emp.user_id}",
            f"tulsimart:store:my_store:{emp.user_id}",
        )
        redis_client.delete_pattern(f"tulsimart:store:fastctx:*:{emp.user_id}")
    except Exception:
        pass
    if revoke_tokens:
        now = datetime.datetime.now(datetime.timezone.utc)
        db.query(RefreshToken).filter(
            RefreshToken.user_id == emp.user_id,
            RefreshToken.revoked_at.is_(None),
        ).update({"revoked_at": now})


def _serialize_permissions(emp: Employee) -> Dict[str, Dict[str, bool]]:
    perms = empty_permissions_map()
    for p in getattr(emp, "permissions", []) or []:
        mod = (p.module or "").strip().lower()
        if mod in perms:
            perms[mod] = {
                "view": bool(p.can_view),
                "add": bool(p.can_add),
                "update": bool(p.can_update),
                "delete": bool(p.can_delete),
            }
    return perms


def _serialize_employee(
    emp: Employee,
    latest_salary: Optional[EmployeeSalary] = None,
    pending_leaves_count: int = 0,
) -> Dict[str, Any]:
    jdate = emp.joining_date or (emp.hire_date.date() if emp.hire_date else None)
    return {
        "id": emp.id,
        "store_id": emp.store_id,
        "user_id": emp.user_id,
        "employee_code": emp.employee_code or f"EMP-{emp.id:03d}",
        "name": emp.name,
        "email": emp.email,
        "login_email": emp.login_email,
        "phone": emp.phone,
        "address": emp.address,
        "role": emp.role,
        "salary": float(emp.salary or 0.0),
        "joining_date": jdate.isoformat() if jdate else None,
        "notes": emp.notes,
        "has_login": bool(emp.has_login and emp.user_id),
        "last_credential_generated_at": (
            emp.last_credential_generated_at.isoformat()
            if emp.last_credential_generated_at
            else None
        ),
        "is_active": bool(emp.is_active),
        "permissions": _serialize_permissions(emp),
        "current_month_salary_status": latest_salary.status if latest_salary else "unpaid",
        "current_month_payment_date": (
            latest_salary.payment_date.isoformat()
            if latest_salary and latest_salary.payment_date
            else None
        ),
        "pending_leaves_count": pending_leaves_count,
        "created_at": emp.created_at.isoformat() if emp.created_at else None,
        "updated_at": emp.updated_at.isoformat() if emp.updated_at else None,
    }


def _serialize_salary(sal: EmployeeSalary, emp: Optional[Employee] = None) -> Dict[str, Any]:
    e = emp or getattr(sal, "employee", None)
    return {
        "id": sal.id,
        "employee_id": sal.employee_id,
        "store_id": sal.store_id,
        "employee_name": e.name if e else None,
        "employee_code": (e.employee_code or f"EMP-{e.id:03d}") if e else None,
        "employee_role": e.role if e else None,
        "salary_month": sal.salary_month,
        "base_salary": float(sal.base_salary or 0.0),
        "bonus": float(sal.bonus or 0.0),
        "deductions": float(sal.deductions or 0.0),
        "net_salary": float(sal.net_salary or 0.0),
        "status": sal.status,
        "payment_date": sal.payment_date.isoformat() if sal.payment_date else None,
        "payment_method": sal.payment_method,
        "notes": sal.notes,
        "created_at": sal.created_at.isoformat() if sal.created_at else None,
        "updated_at": sal.updated_at.isoformat() if sal.updated_at else None,
    }


def _serialize_leave(lv: EmployeeLeave, emp: Optional[Employee] = None) -> Dict[str, Any]:
    e = emp or getattr(lv, "employee", None)
    return {
        "id": lv.id,
        "employee_id": lv.employee_id,
        "store_id": lv.store_id,
        "employee_name": e.name if e else None,
        "employee_code": (e.employee_code or f"EMP-{e.id:03d}") if e else None,
        "employee_role": e.role if e else None,
        "leave_type": lv.leave_type,
        "start_date": lv.start_date.isoformat() if lv.start_date else None,
        "end_date": lv.end_date.isoformat() if lv.end_date else None,
        "days_count": int(lv.days_count or 1),
        "reason": lv.reason,
        "status": lv.status,
        "owner_remark": lv.owner_remark,
        "reviewed_at": lv.reviewed_at.isoformat() if lv.reviewed_at else None,
        "created_at": lv.created_at.isoformat() if lv.created_at else None,
    }


class EmployeeManagementService:
    @staticmethod
    def _next_employee_code(db: Session, store_id: int) -> str:
        count = db.query(func.count(Employee.id)).filter(Employee.store_id == store_id).scalar() or 0
        seq = int(count) + 1
        return f"EMP-{seq:03d}"

    @staticmethod
    def _upsert_permissions(
        db: Session,
        emp: Employee,
        perm_payload: Optional[Dict[str, ModulePermissionPayload]],
    ) -> None:
        existing = {
            (p.module or "").lower(): p
            for p in db.query(EmployeePermission)
            .filter(EmployeePermission.employee_id == emp.id)
            .all()
        }
        for mod in PERMISSION_MODULES:
            item = (perm_payload or {}).get(mod)
            view_v = bool(item.view) if item else False
            add_v = bool(item.add) if item else False
            upd_v = bool(item.update) if item else False
            del_v = bool(item.delete) if item else False
            # If any write action is enabled, implicitly allow view if not explicitly off?
            # Keep exact switch values as set by owner so owner has full granular control.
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
        emp = (
            db.query(Employee)
            .options(selectinload(Employee.permissions))
            .filter(
                Employee.id == employee_id,
                Employee.store_id == store_id,
                Employee.is_deleted == False,
            )
            .first()
        )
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
        base_q = db.query(Employee).filter(
            Employee.store_id == store_id,
            Employee.is_deleted == False,
        )

        # Summary aggregates (single pass)
        all_rows = base_q.with_entities(
            Employee.id, Employee.is_active, Employee.salary
        ).all()
        total_count = len(all_rows)
        active_count = sum(1 for _, act, _ in all_rows if act)
        inactive_count = total_count - active_count
        monthly_payroll = round(sum(float(sal or 0.0) for _, act, sal in all_rows if act), 2)

        pending_leaves = (
            db.query(func.count(EmployeeLeave.id))
            .filter(
                EmployeeLeave.store_id == store_id,
                EmployeeLeave.status == "pending",
            )
            .scalar()
            or 0
        )

        cur_month = datetime.date.today().strftime("%Y-%m")
        paid_emp_ids = {
            row[0]
            for row in db.query(EmployeeSalary.employee_id)
            .filter(
                EmployeeSalary.store_id == store_id,
                EmployeeSalary.salary_month == cur_month,
                EmployeeSalary.status == "paid",
            )
            .all()
        }
        unpaid_salaries_month = max(0, active_count - len(paid_emp_ids))

        # Filtered query
        q = base_q.options(selectinload(Employee.permissions))
        sf = (status_filter or "all").strip().lower()
        if sf == "active":
            q = q.filter(Employee.is_active == True)
        elif sf == "inactive":
            q = q.filter(Employee.is_active == False)

        if role_filter and role_filter.strip().lower() != "all":
            q = q.filter(func.lower(Employee.role) == role_filter.strip().lower())

        if search and search.strip():
            pat = f"%{search.strip()}%"
            q = q.filter(
                or_(
                    Employee.name.ilike(pat),
                    Employee.phone.ilike(pat),
                    Employee.email.ilike(pat),
                    Employee.role.ilike(pat),
                    Employee.employee_code.ilike(pat),
                )
            )

        total = q.count()
        rows = (
            q.order_by(Employee.id.desc())
            .offset((page - 1) * limit)
            .limit(limit)
            .all()
        )

        emp_ids = [e.id for e in rows]
        sal_map: Dict[int, EmployeeSalary] = {}
        leave_count_map: Dict[int, int] = {}
        if emp_ids:
            sals = (
                db.query(EmployeeSalary)
                .filter(
                    EmployeeSalary.store_id == store_id,
                    EmployeeSalary.employee_id.in_(emp_ids),
                    EmployeeSalary.salary_month == cur_month,
                )
                .all()
            )
            sal_map = {s.employee_id: s for s in sals}

            lcounts = (
                db.query(EmployeeLeave.employee_id, func.count(EmployeeLeave.id))
                .filter(
                    EmployeeLeave.store_id == store_id,
                    EmployeeLeave.employee_id.in_(emp_ids),
                    EmployeeLeave.status == "pending",
                )
                .group_by(EmployeeLeave.employee_id)
                .all()
            )
            leave_count_map = {eid: int(cnt) for eid, cnt in lcounts}

        return {
            "items": [
                _serialize_employee(
                    e,
                    latest_salary=sal_map.get(e.id),
                    pending_leaves_count=leave_count_map.get(e.id, 0),
                )
                for e in rows
            ],
            "total": total,
            "page": page,
            "limit": limit,
            "summary": {
                "total_count": total_count,
                "active_count": active_count,
                "inactive_count": inactive_count,
                "monthly_payroll": monthly_payroll,
                "pending_leaves": int(pending_leaves),
                "unpaid_salaries_month": unpaid_salaries_month,
                "current_month": cur_month,
            },
        }

    @staticmethod
    def create_employee(db: Session, store: Store, payload: EmployeeCreate) -> Dict[str, Any]:
        jdate = _parse_date(payload.joining_date) or datetime.date.today()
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
        res = _serialize_employee(emp)
        if credentials_info:
            res["credentials"] = credentials_info
        return res

    @staticmethod
    def get_employee_detail(db: Session, store_id: int, employee_id: int) -> Dict[str, Any]:
        emp = EmployeeManagementService.get_employee_or_404(db, store_id, employee_id)
        cur_month = datetime.date.today().strftime("%Y-%m")
        latest_sal = (
            db.query(EmployeeSalary)
            .filter(
                EmployeeSalary.employee_id == emp.id,
                EmployeeSalary.salary_month == cur_month,
            )
            .first()
        )
        recent_salaries = (
            db.query(EmployeeSalary)
            .filter(EmployeeSalary.employee_id == emp.id)
            .order_by(EmployeeSalary.salary_month.desc(), EmployeeSalary.id.desc())
            .limit(12)
            .all()
        )
        recent_leaves = (
            db.query(EmployeeLeave)
            .filter(EmployeeLeave.employee_id == emp.id)
            .order_by(EmployeeLeave.id.desc())
            .limit(20)
            .all()
        )
        pending_cnt = sum(1 for lv in recent_leaves if lv.status == "pending")
        data = _serialize_employee(emp, latest_salary=latest_sal, pending_leaves_count=pending_cnt)
        data["salary_history"] = [_serialize_salary(s, emp) for s in recent_salaries]
        data["leave_history"] = [_serialize_leave(l, emp) for l in recent_leaves]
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
            jdate = _parse_date(payload.joining_date)
            if jdate:
                emp.joining_date = jdate
                emp.hire_date = datetime.datetime.combine(jdate, datetime.time.min)
        if payload.notes is not None:
            emp.notes = payload.notes.strip() if payload.notes else None
        if payload.is_active is not None:
            emp.is_active = payload.is_active
            EmployeeManagementService._sync_linked_user_status(db, emp, payload.is_active)

        # Keep user's display name/phone synced if linked
        if emp.user_id:
            linked_user = db.query(User).filter(User.id == emp.user_id).first()
            if linked_user:
                parts = emp.name.strip().split(maxsplit=1)
                linked_user.first_name = parts[0]
                linked_user.surname = parts[1] if len(parts) > 1 else ""
                linked_user.phone = emp.phone

        _invalidate_employee_caches(db, emp, revoke_tokens=(payload.is_active is False))
        db.commit()
        db.refresh(emp)
        return _serialize_employee(emp)

    @staticmethod
    def _sync_linked_user_status(db: Session, emp: Employee, is_active: bool) -> None:
        if emp.user_id:
            db.query(StoreUser).filter(
                StoreUser.store_id == emp.store_id,
                StoreUser.user_id == emp.user_id,
            ).update({"is_active": is_active})
            db.query(User).filter(User.id == emp.user_id).update({"is_active": is_active})

    @staticmethod
    def toggle_status(db: Session, store_id: int, employee_id: int, is_active: bool) -> Dict[str, Any]:
        emp = EmployeeManagementService.get_employee_or_404(db, store_id, employee_id)
        emp.is_active = is_active
        EmployeeManagementService._sync_linked_user_status(db, emp, is_active)
        _invalidate_employee_caches(db, emp, revoke_tokens=(not is_active))
        db.commit()
        db.refresh(emp)
        return _serialize_employee(emp)

    @staticmethod
    def delete_employee(db: Session, store_id: int, employee_id: int) -> Dict[str, Any]:
        emp = EmployeeManagementService.get_employee_or_404(db, store_id, employee_id)
        emp.is_deleted = True
        emp.is_active = False
        EmployeeManagementService._sync_linked_user_status(db, emp, False)
        _invalidate_employee_caches(db, emp, revoke_tokens=True)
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
        temp_password = plain_password.strip() if plain_password else _generate_secure_password(10)
        if len(temp_password) < 6:
            raise HTTPException(
                status_code=status.HTTP_400_BAD_REQUEST,
                detail="Password must be at least 6 characters long.",
            )

        existing_user = db.query(User).filter(func.lower(User.email) == norm_email).first()
        if existing_user and existing_user.id != emp.user_id:
            # Check if existing_user is already an owner or belongs to another employee
            owns_store = db.query(Store).filter(Store.user_id == existing_user.id).first()
            other_emp = (
                db.query(Employee)
                .filter(
                    Employee.user_id == existing_user.id,
                    Employee.id != emp.id,
                    Employee.is_deleted == False,
                )
                .first()
            )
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
            user = db.query(User).filter(User.id == emp.user_id).first()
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

        su = (
            db.query(StoreUser)
            .filter(StoreUser.store_id == store.id, StoreUser.user_id == emp.user_id)
            .first()
        )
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
        _invalidate_employee_caches(db, emp, revoke_tokens=True)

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
        _invalidate_employee_caches(db, emp, revoke_tokens=False)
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

        pdate = _parse_date(payload.payment_date)
        if st == "paid" and not pdate:
            pdate = datetime.date.today()
        if st == "unpaid":
            pdate = None

        existing = (
            db.query(EmployeeSalary)
            .filter(
                EmployeeSalary.employee_id == emp.id,
                EmployeeSalary.salary_month == payload.salary_month,
            )
            .first()
        )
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
        return _serialize_salary(sal, emp)

    @staticmethod
    def pay_salary(
        db: Session,
        store_id: int,
        owner_user_id: int,
        salary_id: int,
        payload: SalaryPayRequest,
    ) -> Dict[str, Any]:
        sal = (
            db.query(EmployeeSalary)
            .filter(EmployeeSalary.id == salary_id, EmployeeSalary.store_id == store_id)
            .first()
        )
        if not sal:
            raise HTTPException(status_code=404, detail="Salary record not found.")

        st = (payload.status or "paid").strip().lower()
        if st not in ("paid", "unpaid"):
            raise HTTPException(status_code=400, detail="Status must be 'paid' or 'unpaid'.")

        if payload.bonus is not None:
            sal.bonus = float(payload.bonus)
        if payload.deductions is not None:
            sal.deductions = float(payload.deductions)
        sal.net_salary = round(max(0.0, float(sal.base_salary or 0.0) + float(sal.bonus or 0.0) - float(sal.deductions or 0.0)), 2)

        sal.status = st
        if st == "paid":
            sal.payment_date = _parse_date(payload.payment_date) or datetime.date.today()
            sal.payment_method = payload.payment_method or sal.payment_method or "CASH"
            sal.paid_by_user_id = owner_user_id
        else:
            sal.payment_date = None
            sal.paid_by_user_id = None

        if payload.notes is not None:
            sal.notes = payload.notes

        db.commit()
        db.refresh(sal)
        emp = db.query(Employee).filter(Employee.id == sal.employee_id).first()
        return _serialize_salary(sal, emp)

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
        q = (
            db.query(EmployeeSalary)
            .join(Employee, EmployeeSalary.employee_id == Employee.id)
            .options(selectinload(EmployeeSalary.employee))
            .filter(
                EmployeeSalary.store_id == store_id,
                Employee.is_deleted == False,
            )
        )
        if month:
            q = q.filter(EmployeeSalary.salary_month == month.strip())
        if employee_id:
            q = q.filter(EmployeeSalary.employee_id == employee_id)
        sf = (status_filter or "all").strip().lower()
        if sf in ("paid", "unpaid"):
            q = q.filter(EmployeeSalary.status == sf)

        total = q.count()
        rows = (
            q.order_by(EmployeeSalary.salary_month.desc(), EmployeeSalary.id.desc())
            .offset((page - 1) * limit)
            .limit(limit)
            .all()
        )

        # Summary for the selected month/store
        sum_q = (
            db.query(EmployeeSalary)
            .join(Employee, EmployeeSalary.employee_id == Employee.id)
            .filter(EmployeeSalary.store_id == store_id, Employee.is_deleted == False)
        )
        if month:
            sum_q = sum_q.filter(EmployeeSalary.salary_month == month.strip())
        if employee_id:
            sum_q = sum_q.filter(EmployeeSalary.employee_id == employee_id)
        sum_rows = sum_q.with_entities(EmployeeSalary.net_salary, EmployeeSalary.status).all()
        paid_total = round(sum(float(n or 0.0) for n, s in sum_rows if s == "paid"), 2)
        unpaid_total = round(sum(float(n or 0.0) for n, s in sum_rows if s != "paid"), 2)
        paid_count = sum(1 for _, s in sum_rows if s == "paid")
        unpaid_count = sum(1 for _, s in sum_rows if s != "paid")

        return {
            "items": [_serialize_salary(r) for r in rows],
            "total": total,
            "page": page,
            "limit": limit,
            "summary": {
                "total_amount": round(paid_total + unpaid_total, 2),
                "paid_total": paid_total,
                "unpaid_total": unpaid_total,
                "paid_count": paid_count,
                "unpaid_count": unpaid_count,
            },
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
        q = (
            db.query(EmployeeLeave)
            .join(Employee, EmployeeLeave.employee_id == Employee.id)
            .options(selectinload(EmployeeLeave.employee))
            .filter(EmployeeLeave.store_id == store_id, Employee.is_deleted == False)
        )
        if employee_id:
            q = q.filter(EmployeeLeave.employee_id == employee_id)
        sf = (status_filter or "all").strip().lower()
        if sf in ("pending", "approved", "rejected"):
            q = q.filter(EmployeeLeave.status == sf)

        total = q.count()
        rows = q.order_by(EmployeeLeave.id.desc()).offset((page - 1) * limit).limit(limit).all()

        counts = (
            db.query(EmployeeLeave.status, func.count(EmployeeLeave.id))
            .filter(EmployeeLeave.store_id == store_id)
            .group_by(EmployeeLeave.status)
            .all()
        )
        cmap = {st: int(c) for st, c in counts}

        return {
            "items": [_serialize_leave(r) for r in rows],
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
        lv = (
            db.query(EmployeeLeave)
            .options(selectinload(EmployeeLeave.employee))
            .filter(EmployeeLeave.id == leave_id, EmployeeLeave.store_id == store_id)
            .first()
        )
        if not lv:
            raise HTTPException(status_code=404, detail="Leave request not found.")
        lv.status = payload.status
        lv.owner_remark = payload.owner_remark.strip() if payload.owner_remark else None
        lv.reviewed_by_user_id = owner_user_id
        lv.reviewed_at = datetime.datetime.now(datetime.timezone.utc)
        db.commit()
        db.refresh(lv)
        return _serialize_leave(lv)


class EmployeePortalService:
    @staticmethod
    def get_current_employee(db: Session, store_id: int, user_id: int) -> Employee:
        emp = (
            db.query(Employee)
            .options(selectinload(Employee.permissions))
            .filter(
                Employee.store_id == store_id,
                Employee.user_id == user_id,
                Employee.is_deleted == False,
            )
            .first()
        )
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
        perms = _serialize_permissions(emp)

        permitted_modules = [
            mod for mod, actions in perms.items() if any(actions.values())
        ]

        recent_salaries = (
            db.query(EmployeeSalary)
            .filter(EmployeeSalary.employee_id == emp.id)
            .order_by(EmployeeSalary.salary_month.desc(), EmployeeSalary.id.desc())
            .limit(6)
            .all()
        )
        recent_leaves = (
            db.query(EmployeeLeave)
            .filter(EmployeeLeave.employee_id == emp.id)
            .order_by(EmployeeLeave.id.desc())
            .limit(10)
            .all()
        )

        paid_total = round(
            float(
                db.query(func.coalesce(func.sum(EmployeeSalary.net_salary), 0.0))
                .filter(
                    EmployeeSalary.employee_id == emp.id,
                    EmployeeSalary.status == "paid",
                )
                .scalar()
                or 0.0
            ),
            2,
        )
        leave_counts_raw = (
            db.query(EmployeeLeave.status, func.count(EmployeeLeave.id))
            .filter(EmployeeLeave.employee_id == emp.id)
            .group_by(EmployeeLeave.status)
            .all()
        )
        leave_counts = {st: int(c) for st, c in leave_counts_raw}

        latest_sal = recent_salaries[0] if recent_salaries else None
        return {
            "employee": _serialize_employee(emp, latest_salary=latest_sal, pending_leaves_count=leave_counts.get("pending", 0)),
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
                "latest_record": _serialize_salary(latest_sal, emp) if latest_sal else None,
            },
            "recent_salaries": [_serialize_salary(s, emp) for s in recent_salaries],
            "leave_summary": {
                "pending": leave_counts.get("pending", 0),
                "approved": leave_counts.get("approved", 0),
                "rejected": leave_counts.get("rejected", 0),
            },
            "recent_leaves": [_serialize_leave(l, emp) for l in recent_leaves],
        }

    @staticmethod
    def list_my_salaries(
        db: Session, store_id: int, user_id: int, page: int = 1, limit: int = 24
    ) -> Dict[str, Any]:
        emp = EmployeePortalService.get_current_employee(db, store_id, user_id)
        q = db.query(EmployeeSalary).filter(EmployeeSalary.employee_id == emp.id)
        total = q.count()
        rows = (
            q.order_by(EmployeeSalary.salary_month.desc(), EmployeeSalary.id.desc())
            .offset((page - 1) * limit)
            .limit(limit)
            .all()
        )
        return {
            "items": [_serialize_salary(s, emp) for s in rows],
            "total": total,
            "page": page,
            "limit": limit,
        }

    @staticmethod
    def list_my_leaves(
        db: Session, store_id: int, user_id: int, page: int = 1, limit: int = 30
    ) -> Dict[str, Any]:
        emp = EmployeePortalService.get_current_employee(db, store_id, user_id)
        q = db.query(EmployeeLeave).filter(EmployeeLeave.employee_id == emp.id)
        total = q.count()
        rows = (
            q.order_by(EmployeeLeave.id.desc())
            .offset((page - 1) * limit)
            .limit(limit)
            .all()
        )
        return {
            "items": [_serialize_leave(l, emp) for l in rows],
            "total": total,
            "page": page,
            "limit": limit,
        }

    @staticmethod
    def request_leave(
        db: Session, store_id: int, user_id: int, payload: LeaveCreateRequest
    ) -> Dict[str, Any]:
        emp = EmployeePortalService.get_current_employee(db, store_id, user_id)
        sdate = _parse_date(payload.start_date)
        edate = _parse_date(payload.end_date)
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
        return _serialize_leave(lv, emp)
