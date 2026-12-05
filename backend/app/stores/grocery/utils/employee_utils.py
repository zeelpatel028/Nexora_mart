"""Employee Management System helper utilities (serialization, password generation, cache invalidation)."""
import datetime
import secrets
from typing import Any, Dict, Optional
from fastapi import HTTPException, status
from sqlalchemy.orm import Session

from app.auth.permissions import empty_permissions_map
from app.auth.refresh_token_model import RefreshToken
from app.stores._platform.cache import CacheService
from app.stores._platform.redis_client import redis_client
from ..models.employee_model import Employee, EmployeeLeave, EmployeeSalary


def parse_employee_date(raw: Optional[str]) -> Optional[datetime.date]:
    """Parse an ISO YYYY-MM-DD date string or raise HTTP 400."""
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


def generate_secure_password(length: int = 10) -> str:
    """Generate a random password meeting complexity requirements."""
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


def invalidate_employee_caches(
    db: Session,
    emp: Employee,
    revoke_tokens: bool = False,
) -> None:
    """Clear auth/store Redis caches for a linked employee user and optionally revoke refresh tokens."""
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


def serialize_permissions(emp: Employee) -> Dict[str, Dict[str, bool]]:
    """Build normalized module -> CRUD action flags map for an Employee."""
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


def serialize_employee(
    emp: Employee,
    latest_salary: Optional[EmployeeSalary] = None,
    pending_leaves_count: int = 0,
) -> Dict[str, Any]:
    """Serialize an Employee ORM row for API responses."""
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
        "permissions": serialize_permissions(emp),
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


def serialize_salary(sal: EmployeeSalary, emp: Optional[Employee] = None) -> Dict[str, Any]:
    """Serialize an EmployeeSalary ORM row for API responses."""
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


def serialize_leave(lv: EmployeeLeave, emp: Optional[Employee] = None) -> Dict[str, Any]:
    """Serialize an EmployeeLeave ORM row for API responses."""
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
