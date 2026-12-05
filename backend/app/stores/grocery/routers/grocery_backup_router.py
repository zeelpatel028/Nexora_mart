from typing import List
from fastapi import APIRouter, Depends
from sqlalchemy.orm import Session
from app.stores._platform.store_model import Store
from ..dependencies import get_db, get_current_store
from ..schemas.grocery_backup_schema import GroceryBackupResponse, RestoreBackupRequest
from ..services.grocery_backup_service import GroceryBackupService

router = APIRouter(prefix="/backup", tags=["Grocery Store Backup"])


@router.get("/export")
def export_backup(
    db: Session = Depends(get_db),
    store: Store = Depends(get_current_store),
):
    """Generate complete JSON backup containing all store data isolated to the authenticated user."""
    return GroceryBackupService.export_store_backup(db, store)


@router.get("/history", response_model=List[GroceryBackupResponse])
def list_backups(
    db: Session = Depends(get_db),
    store: Store = Depends(get_current_store),
):
    """List historical backups generated for this store."""
    return GroceryBackupService.list_backups(db, store.id)


@router.post("/restore")
def restore_backup(
    payload: RestoreBackupRequest,
    db: Session = Depends(get_db),
    store: Store = Depends(get_current_store),
):
    """Restore store data from verified backup JSON object."""
    return GroceryBackupService.restore_store_backup(db, store, payload.backup_data)
