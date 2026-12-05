"""SQLAlchemy data-access repository for Employee Management System."""
from typing import Dict, List, Optional, Tuple
from sqlalchemy import func, or_
from sqlalchemy.orm import Session, selectinload

from app.auth.store_user_model import StoreUser
from app.auth.user_model import User
from app.stores._platform.store_model import Store
from ..models.employee_model import (
    Employee,
    EmployeeLeave,
    EmployeePermission,
    EmployeeSalary,
)


class EmployeeRepository:
    """Encapsulates all database queries for employees, permissions, salaries, and leaves."""

    @staticmethod
    def count_store_employees(db: Session, store_id: int) -> int:
        return int(
            db.query(func.count(Employee.id))
            .filter(Employee.store_id == store_id)
            .scalar()
            or 0
        )

    @staticmethod
    def get_permissions_by_employee(db: Session, employee_id: int) -> List[EmployeePermission]:
        return (
            db.query(EmployeePermission)
            .filter(EmployeePermission.employee_id == employee_id)
            .all()
        )

    @staticmethod
    def get_by_id(db: Session, store_id: int, employee_id: int) -> Optional[Employee]:
        return (
            db.query(Employee)
            .options(selectinload(Employee.permissions))
            .filter(
                Employee.id == employee_id,
                Employee.store_id == store_id,
                Employee.is_deleted == False,
            )
            .first()
        )

    @staticmethod
    def get_simple_by_id(db: Session, employee_id: int) -> Optional[Employee]:
        return db.query(Employee).filter(Employee.id == employee_id).first()

    @staticmethod
    def get_by_user_id(db: Session, store_id: int, user_id: int) -> Optional[Employee]:
        return (
            db.query(Employee)
            .options(selectinload(Employee.permissions))
            .filter(
                Employee.store_id == store_id,
                Employee.user_id == user_id,
                Employee.is_deleted == False,
            )
            .first()
        )

    @staticmethod
    def get_store_summary_stats(
        db: Session,
        store_id: int,
        cur_month: str,
    ) -> Dict[str, object]:
        base_q = db.query(Employee).filter(
            Employee.store_id == store_id,
            Employee.is_deleted == False,
        )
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
        return {
            "total_count": total_count,
            "active_count": active_count,
            "inactive_count": inactive_count,
            "monthly_payroll": monthly_payroll,
            "pending_leaves": int(pending_leaves),
            "unpaid_salaries_month": unpaid_salaries_month,
            "current_month": cur_month,
        }

    @staticmethod
    def list_filtered(
        db: Session,
        store_id: int,
        search: Optional[str] = None,
        status_filter: str = "all",
        role_filter: Optional[str] = None,
        page: int = 1,
        limit: int = 50,
    ) -> Tuple[List[Employee], int]:
        q = (
            db.query(Employee)
            .options(selectinload(Employee.permissions))
            .filter(Employee.store_id == store_id, Employee.is_deleted == False)
        )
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
        return rows, total

    @staticmethod
    def get_salary_map_for_month(
        db: Session,
        store_id: int,
        emp_ids: List[int],
        cur_month: str,
    ) -> Dict[int, EmployeeSalary]:
        if not emp_ids:
            return {}
        sals = (
            db.query(EmployeeSalary)
            .filter(
                EmployeeSalary.store_id == store_id,
                EmployeeSalary.employee_id.in_(emp_ids),
                EmployeeSalary.salary_month == cur_month,
            )
            .all()
        )
        return {s.employee_id: s for s in sals}

    @staticmethod
    def get_pending_leave_counts(
        db: Session,
        store_id: int,
        emp_ids: List[int],
    ) -> Dict[int, int]:
        if not emp_ids:
            return {}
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
        return {eid: int(cnt) for eid, cnt in lcounts}

    @staticmethod
    def get_salary_for_month(
        db: Session,
        employee_id: int,
        salary_month: str,
    ) -> Optional[EmployeeSalary]:
        return (
            db.query(EmployeeSalary)
            .filter(
                EmployeeSalary.employee_id == employee_id,
                EmployeeSalary.salary_month == salary_month,
            )
            .first()
        )

    @staticmethod
    def get_salary_by_id(
        db: Session,
        store_id: int,
        salary_id: int,
    ) -> Optional[EmployeeSalary]:
        return (
            db.query(EmployeeSalary)
            .filter(EmployeeSalary.id == salary_id, EmployeeSalary.store_id == store_id)
            .first()
        )

    @staticmethod
    def list_recent_salaries_for_employee(
        db: Session,
        employee_id: int,
        limit: int = 12,
    ) -> List[EmployeeSalary]:
        return (
            db.query(EmployeeSalary)
            .filter(EmployeeSalary.employee_id == employee_id)
            .order_by(EmployeeSalary.salary_month.desc(), EmployeeSalary.id.desc())
            .limit(limit)
            .all()
        )

    @staticmethod
    def list_recent_leaves_for_employee(
        db: Session,
        employee_id: int,
        limit: int = 20,
    ) -> List[EmployeeLeave]:
        return (
            db.query(EmployeeLeave)
            .filter(EmployeeLeave.employee_id == employee_id)
            .order_by(EmployeeLeave.id.desc())
            .limit(limit)
            .all()
        )

    @staticmethod
    def list_salaries(
        db: Session,
        store_id: int,
        month: Optional[str] = None,
        status_filter: str = "all",
        employee_id: Optional[int] = None,
        page: int = 1,
        limit: int = 50,
    ) -> Tuple[List[EmployeeSalary], int, Dict[str, object]]:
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

        summary = {
            "total_amount": round(paid_total + unpaid_total, 2),
            "paid_total": paid_total,
            "unpaid_total": unpaid_total,
            "paid_count": paid_count,
            "unpaid_count": unpaid_count,
        }
        return rows, total, summary

    @staticmethod
    def list_leaves(
        db: Session,
        store_id: int,
        status_filter: str = "all",
        employee_id: Optional[int] = None,
        page: int = 1,
        limit: int = 50,
    ) -> Tuple[List[EmployeeLeave], int, Dict[str, int]]:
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
        return rows, total, cmap

    @staticmethod
    def get_leave_by_id(
        db: Session,
        store_id: int,
        leave_id: int,
    ) -> Optional[EmployeeLeave]:
        return (
            db.query(EmployeeLeave)
            .options(selectinload(EmployeeLeave.employee))
            .filter(EmployeeLeave.id == leave_id, EmployeeLeave.store_id == store_id)
            .first()
        )

    @staticmethod
    def list_employee_salaries_paginated(
        db: Session,
        employee_id: int,
        page: int = 1,
        limit: int = 24,
    ) -> Tuple[List[EmployeeSalary], int]:
        q = db.query(EmployeeSalary).filter(EmployeeSalary.employee_id == employee_id)
        total = q.count()
        rows = (
            q.order_by(EmployeeSalary.salary_month.desc(), EmployeeSalary.id.desc())
            .offset((page - 1) * limit)
            .limit(limit)
            .all()
        )
        return rows, total

    @staticmethod
    def list_employee_leaves_paginated(
        db: Session,
        employee_id: int,
        page: int = 1,
        limit: int = 30,
    ) -> Tuple[List[EmployeeLeave], int]:
        q = db.query(EmployeeLeave).filter(EmployeeLeave.employee_id == employee_id)
        total = q.count()
        rows = (
            q.order_by(EmployeeLeave.id.desc())
            .offset((page - 1) * limit)
            .limit(limit)
            .all()
        )
        return rows, total

    @staticmethod
    def get_employee_paid_salary_total(db: Session, employee_id: int) -> float:
        return round(
            float(
                db.query(func.coalesce(func.sum(EmployeeSalary.net_salary), 0.0))
                .filter(
                    EmployeeSalary.employee_id == employee_id,
                    EmployeeSalary.status == "paid",
                )
                .scalar()
                or 0.0
            ),
            2,
        )

    @staticmethod
    def get_employee_leave_counts(db: Session, employee_id: int) -> Dict[str, int]:
        raw = (
            db.query(EmployeeLeave.status, func.count(EmployeeLeave.id))
            .filter(EmployeeLeave.employee_id == employee_id)
            .group_by(EmployeeLeave.status)
            .all()
        )
        return {st: int(c) for st, c in raw}

    @staticmethod
    def find_user_by_email(db: Session, email: str) -> Optional[User]:
        return db.query(User).filter(func.lower(User.email) == email).first()

    @staticmethod
    def find_user_by_id(db: Session, user_id: int) -> Optional[User]:
        return db.query(User).filter(User.id == user_id).first()

    @staticmethod
    def find_owned_store(db: Session, user_id: int) -> Optional[Store]:
        return db.query(Store).filter(Store.user_id == user_id).first()

    @staticmethod
    def find_other_active_employee(
        db: Session,
        user_id: int,
        exclude_employee_id: int,
    ) -> Optional[Employee]:
        return (
            db.query(Employee)
            .filter(
                Employee.user_id == user_id,
                Employee.id != exclude_employee_id,
                Employee.is_deleted == False,
            )
            .first()
        )

    @staticmethod
    def find_store_user(db: Session, store_id: int, user_id: int) -> Optional[StoreUser]:
        return (
            db.query(StoreUser)
            .filter(StoreUser.store_id == store_id, StoreUser.user_id == user_id)
            .first()
        )

    @staticmethod
    def sync_linked_user_status(db: Session, emp: Employee, is_active: bool) -> None:
        if emp.user_id:
            db.query(StoreUser).filter(
                StoreUser.store_id == emp.store_id,
                StoreUser.user_id == emp.user_id,
            ).update({"is_active": is_active})
            db.query(User).filter(User.id == emp.user_id).update({"is_active": is_active})
