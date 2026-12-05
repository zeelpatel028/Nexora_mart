"""Grocery Store Employee Management Service."""
from typing import List
from fastapi import HTTPException
from sqlalchemy.orm import Session
from ..models.grocery_employee_model import GroceryEmployee
from ..schemas.grocery_employee_schema import GroceryEmployeeCreate
from ..utils.grocery_id_generator import generate_next_id


class GroceryEmployeeService:
    @staticmethod
    def list_employees(db: Session, store_id: int) -> List[dict]:
        rows = (
            db.query(GroceryEmployee)
            .filter(
                GroceryEmployee.store_id == store_id,
                GroceryEmployee.is_deleted == False,
            )
            .order_by(GroceryEmployee.id.desc())
            .all()
        )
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

    @staticmethod
    def create_employee(db: Session, store_id: int, user_id: int, payload: GroceryEmployeeCreate) -> dict:
        code = generate_next_id(db, store_id, "employee")
        emp = GroceryEmployee(
            store_id=store_id,
            user_id=user_id,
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

    @staticmethod
    def delete_employee(db: Session, store_id: int, employee_id: int) -> dict:
        emp = (
            db.query(GroceryEmployee)
            .filter(
                GroceryEmployee.id == employee_id,
                GroceryEmployee.store_id == store_id,
                GroceryEmployee.is_deleted == False,
            )
            .first()
        )
        if not emp:
            raise HTTPException(status_code=404, detail="Employee not found")
        emp.is_deleted = True
        db.commit()
        return {"success": True}
