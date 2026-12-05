"""Employee Management System Pydantic request and response schemas."""
from typing import Dict, Optional
from pydantic import BaseModel, Field, field_validator


class ModulePermissionPayload(BaseModel):
    view: bool = False
    add: bool = False
    update: bool = False
    delete: bool = False


class EmployeePermissionsUpdate(BaseModel):
    permissions: Dict[str, ModulePermissionPayload]


class EmployeeCreate(BaseModel):
    name: str = Field(..., min_length=1, max_length=150)
    phone: str = Field(..., min_length=5, max_length=50)
    email: Optional[str] = Field(None, max_length=255)
    address: Optional[str] = Field(None, max_length=500)
    role: str = Field("Staff", min_length=1, max_length=50)
    salary: float = Field(0.0, ge=0)
    joining_date: Optional[str] = None
    notes: Optional[str] = None
    is_active: bool = True
    generate_credentials: bool = False
    password: Optional[str] = Field(None, min_length=6, max_length=72)
    permissions: Optional[Dict[str, ModulePermissionPayload]] = None

    @field_validator("email", mode="before")
    @classmethod
    def clean_email(cls, v):
        if isinstance(v, str):
            v = v.strip().lower()
            return v or None
        return v


class EmployeeUpdate(BaseModel):
    name: Optional[str] = Field(None, min_length=1, max_length=150)
    phone: Optional[str] = Field(None, min_length=5, max_length=50)
    email: Optional[str] = Field(None, max_length=255)
    address: Optional[str] = Field(None, max_length=500)
    role: Optional[str] = Field(None, min_length=1, max_length=50)
    salary: Optional[float] = Field(None, ge=0)
    joining_date: Optional[str] = None
    notes: Optional[str] = None
    is_active: Optional[bool] = None

    @field_validator("email", mode="before")
    @classmethod
    def clean_email(cls, v):
        if isinstance(v, str):
            v = v.strip().lower()
            return v or None
        return v


class EmployeeStatusUpdate(BaseModel):
    is_active: bool


class GenerateCredentialsRequest(BaseModel):
    email: Optional[str] = Field(None, max_length=255)
    password: Optional[str] = Field(None, min_length=6, max_length=72)

    @field_validator("email", mode="before")
    @classmethod
    def clean_email(cls, v):
        if isinstance(v, str):
            v = v.strip().lower()
            return v or None
        return v


class SalaryCreateRequest(BaseModel):
    salary_month: str = Field(..., pattern=r"^\d{4}-\d{2}$", description="YYYY-MM")
    base_salary: Optional[float] = Field(None, ge=0)
    bonus: float = Field(0.0, ge=0)
    deductions: float = Field(0.0, ge=0)
    status: str = Field("unpaid")
    payment_date: Optional[str] = None
    payment_method: Optional[str] = Field(None, max_length=50)
    notes: Optional[str] = Field(None, max_length=500)


class SalaryPayRequest(BaseModel):
    status: str = Field("paid")
    payment_date: Optional[str] = None
    payment_method: Optional[str] = Field("CASH", max_length=50)
    bonus: Optional[float] = Field(None, ge=0)
    deductions: Optional[float] = Field(None, ge=0)
    notes: Optional[str] = Field(None, max_length=500)


class LeaveCreateRequest(BaseModel):
    leave_type: str = Field("casual", max_length=40)
    start_date: str = Field(..., description="YYYY-MM-DD")
    end_date: str = Field(..., description="YYYY-MM-DD")
    reason: str = Field(..., min_length=2, max_length=1000)


class LeaveReviewRequest(BaseModel):
    status: str = Field(..., pattern=r"^(approved|rejected)$")
    owner_remark: Optional[str] = Field(None, max_length=500)
