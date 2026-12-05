from fastapi import APIRouter, Depends, status
from sqlalchemy.orm import Session
from app.stores._platform.store_model import Store
from ..dependencies import get_db, get_current_store, require_grocery_owner
from ..schemas.grocery_employee_schema import GroceryEmployeeCreate
from ..services.grocery_employee_service import GroceryEmployeeService

router = APIRouter(
    prefix="/employees",
    tags=["Grocery Employees"],
    dependencies=[Depends(require_grocery_owner())],
)


@router.get("")
def list_employees(db: Session = Depends(get_db), store: Store = Depends(get_current_store)):
    return GroceryEmployeeService.list_employees(db, store.id)


@router.post("", status_code=status.HTTP_201_CREATED)
def create_employee(
    payload: GroceryEmployeeCreate,
    db: Session = Depends(get_db),
    store: Store = Depends(get_current_store),
):
    return GroceryEmployeeService.create_employee(db, store.id, store.user_id, payload)


@router.delete("/{employee_id}")
def delete_employee(
    employee_id: int,
    db: Session = Depends(get_db),
    store: Store = Depends(get_current_store),
):
    return GroceryEmployeeService.delete_employee(db, store.id, employee_id)
