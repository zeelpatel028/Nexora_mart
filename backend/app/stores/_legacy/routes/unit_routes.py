from typing import List
from fastapi import APIRouter, Depends
from sqlalchemy.orm import Session
from sqlalchemy import or_
from app.stores._platform.database import get_db
from app.auth.dependencies import get_current_user
from app.auth.user_model import User
from app.stores._base.unit_model import Unit
from app.stores._legacy.schemas.unit_schema import UnitResponse
from app.stores._platform.store_service import StoreService

router = APIRouter(prefix="/units", tags=["Units"])

@router.get("", response_model=List[UnitResponse], include_in_schema=False)
@router.get("/", response_model=List[UnitResponse])
def get_units(
    db: Session = Depends(get_db),
    current_user: User = Depends(get_current_user)
):
    """
    Returns available measurement units for products (e.g. kg, g, pcs, box, meter, pack).
    Includes system defaults and store-custom units.
    """
    store = StoreService.get_user_store(db, current_user)
    units = db.query(Unit).filter(
        or_(Unit.store_id == None, Unit.store_id == store.id)
    ).all()
    return units

