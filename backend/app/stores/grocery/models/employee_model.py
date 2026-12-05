"""Employee Management System SQLAlchemy models (employees, permissions, salaries, leaves)."""
import datetime
from sqlalchemy import (
    Boolean,
    Column,
    Date,
    DateTime,
    Float,
    ForeignKey,
    Index,
    Integer,
    String,
    Text,
    UniqueConstraint,
)
from sqlalchemy.orm import relationship
from app.stores._platform.database import Base


class Employee(Base):
    __tablename__ = "employees"
    __table_args__ = (
        Index("ix_employees_store_active_deleted", "store_id", "is_active", "is_deleted"),
        Index("ix_employees_store_user", "store_id", "user_id"),
    )

    id = Column(Integer, primary_key=True, index=True, autoincrement=True)
    store_id = Column(Integer, ForeignKey("stores.id", ondelete="CASCADE"), nullable=False, index=True)
    user_id = Column(Integer, ForeignKey("users.id", ondelete="SET NULL"), nullable=True, index=True)
    employee_code = Column(String(50), nullable=True, index=True)
    name = Column(String(150), nullable=False, index=True)
    email = Column(String(255), nullable=True, index=True)
    phone = Column(String(50), nullable=False, index=True)
    address = Column(String(500), nullable=True)
    role = Column(String(50), default="staff", nullable=False, index=True)  # e.g. Cashier, Manager, Staff, Accountant
    salary = Column(Float, default=0.0, nullable=False)
    hire_date = Column(DateTime, nullable=True)
    joining_date = Column(Date, nullable=True)
    notes = Column(Text, nullable=True)
    has_login = Column(Boolean, default=False, nullable=False)
    login_email = Column(String(255), nullable=True, index=True)
    last_credential_generated_at = Column(DateTime, nullable=True)
    is_active = Column(Boolean, default=True, nullable=False, index=True)
    is_deleted = Column(Boolean, default=False, nullable=False, index=True)
    created_at = Column(DateTime, default=lambda: datetime.datetime.now(datetime.timezone.utc))
    updated_at = Column(
        DateTime,
        default=lambda: datetime.datetime.now(datetime.timezone.utc),
        onupdate=lambda: datetime.datetime.now(datetime.timezone.utc),
    )

    store = relationship("Store", back_populates="employees")
    user = relationship("User", back_populates="employees")
    permissions = relationship(
        "EmployeePermission",
        back_populates="employee",
        cascade="all, delete-orphan",
        lazy="selectin",
    )
    salaries = relationship(
        "EmployeeSalary",
        back_populates="employee",
        cascade="all, delete-orphan",
        lazy="select",
    )
    leaves = relationship(
        "EmployeeLeave",
        back_populates="employee",
        cascade="all, delete-orphan",
        lazy="select",
    )


class EmployeePermission(Base):
    __tablename__ = "employee_permissions"
    __table_args__ = (
        UniqueConstraint("employee_id", "module", name="uq_emp_perm_module"),
        Index("ix_emp_perm_store_emp", "store_id", "employee_id"),
    )

    id = Column(Integer, primary_key=True, index=True, autoincrement=True)
    employee_id = Column(Integer, ForeignKey("employees.id", ondelete="CASCADE"), nullable=False, index=True)
    store_id = Column(Integer, ForeignKey("stores.id", ondelete="CASCADE"), nullable=False, index=True)
    module = Column(String(50), nullable=False)  # dashboard, billing, products, customers, suppliers, reports, expenses, settings
    can_view = Column(Boolean, default=False, nullable=False)
    can_add = Column(Boolean, default=False, nullable=False)
    can_update = Column(Boolean, default=False, nullable=False)
    can_delete = Column(Boolean, default=False, nullable=False)
    updated_at = Column(
        DateTime,
        default=lambda: datetime.datetime.now(datetime.timezone.utc),
        onupdate=lambda: datetime.datetime.now(datetime.timezone.utc),
    )

    employee = relationship("Employee", back_populates="permissions")


class EmployeeSalary(Base):
    __tablename__ = "employee_salaries"
    __table_args__ = (
        UniqueConstraint("employee_id", "salary_month", name="uq_emp_salary_month"),
        Index("ix_emp_salary_store_month", "store_id", "salary_month", "status"),
    )

    id = Column(Integer, primary_key=True, index=True, autoincrement=True)
    employee_id = Column(Integer, ForeignKey("employees.id", ondelete="CASCADE"), nullable=False, index=True)
    store_id = Column(Integer, ForeignKey("stores.id", ondelete="CASCADE"), nullable=False, index=True)
    salary_month = Column(String(7), nullable=False, index=True)  # YYYY-MM
    base_salary = Column(Float, default=0.0, nullable=False)
    bonus = Column(Float, default=0.0, nullable=False)
    deductions = Column(Float, default=0.0, nullable=False)
    net_salary = Column(Float, default=0.0, nullable=False)
    status = Column(String(20), default="unpaid", nullable=False, index=True)  # paid | unpaid
    payment_date = Column(Date, nullable=True)
    payment_method = Column(String(50), nullable=True)
    notes = Column(String(500), nullable=True)
    paid_by_user_id = Column(Integer, ForeignKey("users.id", ondelete="SET NULL"), nullable=True)
    created_at = Column(DateTime, default=lambda: datetime.datetime.now(datetime.timezone.utc))
    updated_at = Column(
        DateTime,
        default=lambda: datetime.datetime.now(datetime.timezone.utc),
        onupdate=lambda: datetime.datetime.now(datetime.timezone.utc),
    )

    employee = relationship("Employee", back_populates="salaries")


class EmployeeLeave(Base):
    __tablename__ = "employee_leaves"
    __table_args__ = (
        Index("ix_emp_leave_store_status", "store_id", "status", "created_at"),
        Index("ix_emp_leave_emp_status", "employee_id", "status"),
    )

    id = Column(Integer, primary_key=True, index=True, autoincrement=True)
    employee_id = Column(Integer, ForeignKey("employees.id", ondelete="CASCADE"), nullable=False, index=True)
    store_id = Column(Integer, ForeignKey("stores.id", ondelete="CASCADE"), nullable=False, index=True)
    leave_type = Column(String(40), default="casual", nullable=False)  # casual | sick | paid | unpaid | other
    start_date = Column(Date, nullable=False, index=True)
    end_date = Column(Date, nullable=False)
    days_count = Column(Integer, default=1, nullable=False)
    reason = Column(Text, nullable=False)
    status = Column(String(20), default="pending", nullable=False, index=True)  # pending | approved | rejected
    owner_remark = Column(String(500), nullable=True)
    reviewed_by_user_id = Column(Integer, ForeignKey("users.id", ondelete="SET NULL"), nullable=True)
    reviewed_at = Column(DateTime, nullable=True)
    created_at = Column(DateTime, default=lambda: datetime.datetime.now(datetime.timezone.utc))
    updated_at = Column(
        DateTime,
        default=lambda: datetime.datetime.now(datetime.timezone.utc),
        onupdate=lambda: datetime.datetime.now(datetime.timezone.utc),
    )

    employee = relationship("Employee", back_populates="leaves")
