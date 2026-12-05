from typing import List, Optional
from fastapi import APIRouter, Depends, File, Form, Query, Response, UploadFile
from sqlalchemy.orm import Session

from app.auth.dependencies import StoreContext
from app.auth.permissions import require_owner
from app.stores._base.csv_backup_service import CsvBackupService
from app.stores._platform.store_model import Store
from ..dependencies import get_db, get_current_store
from ..schemas.grocery_backup_schema import (
    CsvExportRequest,
    CsvRestoreRequest,
    GroceryBackupResponse,
    RestoreBackupRequest,
)
from ..services.grocery_backup_service import GroceryBackupService

router = APIRouter(prefix="/backup", tags=["Grocery Store Backup"])


@router.get("/export")
def export_backup(
    db: Session = Depends(get_db),
    store: Store = Depends(get_current_store),
    ctx: StoreContext = Depends(require_owner()),
):
    """Owner-only JSON backup export containing store data."""
    return GroceryBackupService.export_store_backup(db, store)


@router.get("/export-csv")
def export_csv_backup_get(
    sections: Optional[str] = Query(None, description="Comma-separated sections or 'all'"),
    start_date: Optional[str] = Query(None, description="YYYY-MM-DD"),
    end_date: Optional[str] = Query(None, description="YYYY-MM-DD"),
    db: Session = Depends(get_db),
    ctx: StoreContext = Depends(require_owner()),
):
    """Owner-only multi-section CSV backup export filtered by optional date range."""
    sec_list = [s.strip() for s in sections.split(",") if s.strip()] if sections else None
    return CsvBackupService.export_csv_sections(db, ctx.store, sections=sec_list, start_date=start_date, end_date=end_date)


@router.post("/export-csv")
def export_csv_backup_post(
    payload: CsvExportRequest,
    db: Session = Depends(get_db),
    ctx: StoreContext = Depends(require_owner()),
):
    """Owner-only multi-section CSV backup export filtered by optional date range."""
    return CsvBackupService.export_csv_sections(
        db,
        ctx.store,
        sections=payload.sections,
        start_date=payload.start_date,
        end_date=payload.end_date,
    )


@router.get("/download/{section}")
def download_csv_section(
    section: str,
    start_date: Optional[str] = Query(None),
    end_date: Optional[str] = Query(None),
    db: Session = Depends(get_db),
    ctx: StoreContext = Depends(require_owner()),
):
    """Download a single backup section directly as an attachment CSV file."""
    res = CsvBackupService.export_csv_sections(db, ctx.store, sections=[section], start_date=start_date, end_date=end_date)
    file_info = res["files"][section.strip().lower()]
    return Response(
        content=file_info["csv"],
        media_type="text/csv; charset=utf-8",
        headers={"Content-Disposition": f'attachment; filename="{file_info["filename"]}"'},
    )


@router.get("/history", response_model=List[GroceryBackupResponse])
def list_backups(
    db: Session = Depends(get_db),
    ctx: StoreContext = Depends(require_owner()),
):
    """List historical backups generated for this store (owner-only)."""
    return GroceryBackupService.list_backups(db, ctx.store.id)


@router.post("/restore")
def restore_backup(
    payload: RestoreBackupRequest,
    db: Session = Depends(get_db),
    store: Store = Depends(get_current_store),
    ctx: StoreContext = Depends(require_owner()),
):
    """Restore store data from verified JSON backup object (owner-only)."""
    return GroceryBackupService.restore_store_backup(db, store, payload.backup_data)


@router.post("/restore-csv")
def restore_csv_backup(
    payload: CsvRestoreRequest,
    db: Session = Depends(get_db),
    ctx: StoreContext = Depends(require_owner()),
):
    """Owner-only CSV restoration preserving relationships and skipping duplicates."""
    return CsvBackupService.restore_csv_files(db, ctx.store, payload.files)


@router.post("/restore-csv-upload")
async def restore_csv_file_upload(
    section: str = Form(...),
    file: UploadFile = File(...),
    db: Session = Depends(get_db),
    ctx: StoreContext = Depends(require_owner()),
):
    """Owner-only multipart CSV file upload restoration for a selected section."""
    raw = await file.read()
    text = raw.decode("utf-8-sig", errors="replace")
    return CsvBackupService.restore_csv_files(db, ctx.store, {section: text})
