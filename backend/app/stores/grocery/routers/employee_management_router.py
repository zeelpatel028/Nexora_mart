"""Employee Management System and Employee Self-Service Portal FastAPI routers."""
from typing import Optional
from fastapi import APIRouter, Depends, HTTPException, Query, status
from sqlalchemy.orm import Session

from app.auth.dependencies import StoreContext, get_fast_store_context
from app.auth.permissions import require_owner
from app.stores._platform.database import get_db
from ..schemas.employee_schema import (
    EmployeeCreate,
    EmployeePermissionsUpdate,
    EmployeeStatusUpdate,
    EmployeeUpdate,
    GenerateCredentialsRequest,
    LeaveCreateRequest,
    LeaveReviewRequest,
    SalaryCreateRequest,
    SalaryPayRequest,
)
from ..services.employee_service import EmployeeManagementService, EmployeePortalService

router = APIRouter(prefix="/employees", tags=["Employees Management"])
portal_router = APIRouter(prefix="/employee-portal", tags=["Employee Portal"])


# ==========================================
# OWNER ENDPOINTS (/employees)
# ==========================================

@router.get("", include_in_schema=False)
@router.get("/")
def list_employees(
    search: Optional[str] = None,
    status_filter: str = Query("all", alias="status"),
    role: Optional[str] = None,
    page: int = Query(1, ge=1),
    limit: int = Query(50, ge=1, le=200),
    db: Session = Depends(get_db),
    ctx: StoreContext = Depends(require_owner()),
):
    return EmployeeManagementService.list_employees(
        db,
        ctx.store_id,
        search=search,
        status_filter=status_filter,
        role_filter=role,
        page=page,
        limit=limit,
    )


@router.post("", status_code=status.HTTP_201_CREATED, include_in_schema=False)
@router.post("/", status_code=status.HTTP_201_CREATED)
def create_employee(
    payload: EmployeeCreate,
    db: Session = Depends(get_db),
    ctx: StoreContext = Depends(require_owner()),
):
    return EmployeeManagementService.create_employee(db, ctx.store, payload)


@router.get("/salaries/all")
def list_all_salaries(
    month: Optional[str] = None,
    status_filter: str = Query("all", alias="status"),
    employee_id: Optional[int] = None,
    page: int = Query(1, ge=1),
    limit: int = Query(50, ge=1, le=200),
    db: Session = Depends(get_db),
    ctx: StoreContext = Depends(require_owner()),
):
    return EmployeeManagementService.list_salaries(
        db,
        ctx.store_id,
        month=month,
        status_filter=status_filter,
        employee_id=employee_id,
        page=page,
        limit=limit,
    )


@router.patch("/salaries/{salary_id}/pay")
def mark_salary_payment(
    salary_id: int,
    payload: SalaryPayRequest,
    db: Session = Depends(get_db),
    ctx: StoreContext = Depends(require_owner()),
):
    return EmployeeManagementService.pay_salary(
        db, ctx.store_id, ctx.user_id, salary_id, payload
    )


@router.get("/leaves/all")
def list_all_leaves(
    status_filter: str = Query("all", alias="status"),
    employee_id: Optional[int] = None,
    page: int = Query(1, ge=1),
    limit: int = Query(50, ge=1, le=200),
    db: Session = Depends(get_db),
    ctx: StoreContext = Depends(require_owner()),
):
    return EmployeeManagementService.list_leaves(
        db,
        ctx.store_id,
        status_filter=status_filter,
        employee_id=employee_id,
        page=page,
        limit=limit,
    )


@router.patch("/leaves/{leave_id}")
def review_leave_request(
    leave_id: int,
    payload: LeaveReviewRequest,
    db: Session = Depends(get_db),
    ctx: StoreContext = Depends(require_owner()),
):
    return EmployeeManagementService.review_leave(
        db, ctx.store_id, ctx.user_id, leave_id, payload
    )


@router.get("/{employee_id}")
def get_employee_detail(
    employee_id: int,
    db: Session = Depends(get_db),
    ctx: StoreContext = Depends(require_owner()),
):
    return EmployeeManagementService.get_employee_detail(db, ctx.store_id, employee_id)


@router.put("/{employee_id}")
def update_employee(
    employee_id: int,
    payload: EmployeeUpdate,
    db: Session = Depends(get_db),
    ctx: StoreContext = Depends(require_owner()),
):
    return EmployeeManagementService.update_employee(db, ctx.store_id, employee_id, payload)


@router.patch("/{employee_id}/status")
def toggle_employee_status(
    employee_id: int,
    payload: EmployeeStatusUpdate,
    db: Session = Depends(get_db),
    ctx: StoreContext = Depends(require_owner()),
):
    return EmployeeManagementService.toggle_status(
        db, ctx.store_id, employee_id, payload.is_active
    )


@router.delete("/{employee_id}")
def delete_employee(
    employee_id: int,
    db: Session = Depends(get_db),
    ctx: StoreContext = Depends(require_owner()),
):
    return EmployeeManagementService.delete_employee(db, ctx.store_id, employee_id)


@router.post("/{employee_id}/credentials")
def generate_employee_credentials(
    employee_id: int,
    payload: GenerateCredentialsRequest,
    db: Session = Depends(get_db),
    ctx: StoreContext = Depends(require_owner()),
):
    return EmployeeManagementService.generate_credentials(
        db, ctx.store, employee_id, payload
    )


@router.get("/{employee_id}/permissions")
def get_employee_permissions(
    employee_id: int,
    db: Session = Depends(get_db),
    ctx: StoreContext = Depends(require_owner()),
):
    detail = EmployeeManagementService.get_employee_detail(db, ctx.store_id, employee_id)
    return {"employee_id": employee_id, "permissions": detail["permissions"]}


@router.put("/{employee_id}/permissions")
def update_employee_permissions(
    employee_id: int,
    payload: EmployeePermissionsUpdate,
    db: Session = Depends(get_db),
    ctx: StoreContext = Depends(require_owner()),
):
    return EmployeeManagementService.update_permissions(
        db, ctx.store_id, employee_id, payload.permissions
    )


@router.get("/{employee_id}/salaries")
def list_employee_salaries(
    employee_id: int,
    page: int = Query(1, ge=1),
    limit: int = Query(24, ge=1, le=100),
    db: Session = Depends(get_db),
    ctx: StoreContext = Depends(require_owner()),
):
    return EmployeeManagementService.list_salaries(
        db, ctx.store_id, employee_id=employee_id, page=page, limit=limit
    )


@router.post("/{employee_id}/salaries", status_code=status.HTTP_201_CREATED)
def record_employee_salary(
    employee_id: int,
    payload: SalaryCreateRequest,
    db: Session = Depends(get_db),
    ctx: StoreContext = Depends(require_owner()),
):
    return EmployeeManagementService.record_or_update_salary(
        db, ctx.store_id, ctx.user_id, employee_id, payload
    )


@router.get("/{employee_id}/leaves")
def list_employee_leaves(
    employee_id: int,
    page: int = Query(1, ge=1),
    limit: int = Query(30, ge=1, le=100),
    db: Session = Depends(get_db),
    ctx: StoreContext = Depends(require_owner()),
):
    return EmployeeManagementService.list_leaves(
        db, ctx.store_id, employee_id=employee_id, page=page, limit=limit
    )


# ==========================================
# EMPLOYEE SELF-SERVICE PORTAL (/employee-portal)
# ==========================================

def _require_employee_ctx(ctx: StoreContext = Depends(get_fast_store_context)) -> StoreContext:
    if ctx.is_owner:
        raise HTTPException(
            status_code=status.HTTP_403_FORBIDDEN,
            detail="Employee portal is reserved for employee accounts.",
        )
    return ctx


@portal_router.get("/dashboard")
def get_employee_dashboard(
    db: Session = Depends(get_db),
    ctx: StoreContext = Depends(_require_employee_ctx),
):
    return EmployeePortalService.get_dashboard(db, ctx.store, ctx.user)


@portal_router.get("/salaries")
def get_my_salaries(
    page: int = Query(1, ge=1),
    limit: int = Query(24, ge=1, le=100),
    db: Session = Depends(get_db),
    ctx: StoreContext = Depends(_require_employee_ctx),
):
    return EmployeePortalService.list_my_salaries(
        db, ctx.store_id, ctx.user_id, page=page, limit=limit
    )


@portal_router.get("/leaves")
def get_my_leaves(
    page: int = Query(1, ge=1),
    limit: int = Query(30, ge=1, le=100),
    db: Session = Depends(get_db),
    ctx: StoreContext = Depends(_require_employee_ctx),
):
    return EmployeePortalService.list_my_leaves(
        db, ctx.store_id, ctx.user_id, page=page, limit=limit
    )


@portal_router.post("/leaves", status_code=status.HTTP_201_CREATED)
def submit_leave_request(
    payload: LeaveCreateRequest,
    db: Session = Depends(get_db),
    ctx: StoreContext = Depends(_require_employee_ctx),
):
    return EmployeePortalService.request_leave(db, ctx.store_id, ctx.user_id, payload)
