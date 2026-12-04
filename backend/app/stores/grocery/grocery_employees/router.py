from typing import Optional
from fastapi import APIRouter, Depends, HTTPException, status
from pydantic import BaseModel, Field
from sqlalchemy.orm import Session
from app.database.session import get_db
from app.auth.dependencies import get_current_store
from app.common.permissions import require_owner
from ....models.store import Store
from app.common.id_generator import generate_next_id
from .models import GroceryEmployee


class GroceryEmployeeCreate(BaseModel):
    name: str = Field(..., min_length=1, max_length=255)
    phone: Optional[str] = None
    role: str = "Cashier"
    salary: float = Field(0.0, ge=0)


router = APIRouter(prefix="/employees", tags=["Grocery Employees"], dependencies=[Depends(require_owner())])


@router.get("")
def list_employees(db: Session = Depends(get_db), store: Store = Depends(get_current_store)):
    rows = db.query(GroceryEmployee).filter(
        GroceryEmployee.store_id == store.id,
        GroceryEmployee.is_deleted == False,
    ).order_by(GroceryEmployee.id.desc()).all()
    return [
        {
            "id": r.id,
            "store_id": r.store_id,
            "employee_code": r.employee_code,
            "name": r.name,
            "phone": r.phone,
            "role": r.role,
            "salary": r.salary,
            "is_active": r.is_active,
        }
        for r in rows
    ]


@router.post("", status_code=status.HTTP_201_CREATED)
def create_employee(payload: GroceryEmployeeCreate, db: Session = Depends(get_db), store: Store = Depends(get_current_store)):
    code = generate_next_id(db, store.id, "employee")
    emp = GroceryEmployee(
        store_id=store.id,
        user_id=store.user_id,
        employee_code=code,
        name=payload.name.strip(),
        phone=payload.phone.strip() if payload.phone else None,
        role=payload.role.strip(),
        salary=float(payload.salary),
    )
    db.add(emp)
    db.commit()
    db.refresh(emp)
    return {
        "id": emp.id,
        "store_id": emp.store_id,
        "employee_code": emp.employee_code,
        "name": emp.name,
        "phone": emp.phone,
        "role": emp.role,
        "salary": emp.salary,
        "is_active": emp.is_active,
    }


@router.delete("/{employee_id}")
def delete_employee(employee_id: int, db: Session = Depends(get_db), store: Store = Depends(get_current_store)):
    emp = db.query(GroceryEmployee).filter(
        GroceryEmployee.id == employee_id,
        GroceryEmployee.store_id == store.id,
        GroceryEmployee.is_deleted == False,
    ).first()
    if not emp:
        raise HTTPException(status_code=404, detail="Employee not found")
    emp.is_deleted = True
    db.commit()
    return {"success": True}
