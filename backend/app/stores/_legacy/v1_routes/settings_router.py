from typing import Dict, Any
from fastapi import APIRouter, Depends, Body, status
from sqlalchemy.orm import Session
from app.auth.dependencies import (
    get_db,
    get_current_user,
    get_current_store,
)
from app.auth.user_model import User
from app.stores._platform.store_model import Store, StoreInvoicePreference
from app.stores._legacy.services.backup_service import BackupService

router = APIRouter(prefix="/settings", tags=["Shop Settings & Backup"])

VALID_INVOICE_TEMPLATES = (
    "modern_orange",
    "classic_clean",
    "thermal_compact",
    "minimal_gst",
    "executive_striped",
    "royal_boxed",
)

TEMPLATE_DEFAULT_COLORS = {
    "modern_orange": "#F57C00",
    "classic_clean": "#1E293B",
    "thermal_compact": "#334155",
    "minimal_gst": "#0F766E",
    "executive_striped": "#2563EB",
    "royal_boxed": "#7C3AED",
}


def _normalize_hex_color(raw: Any, fallback: str = "#F57C00") -> str:
    if isinstance(raw, str):
        val = raw.strip().upper()
        if len(val) == 7 and val.startswith("#") and all(c in "0123456789ABCDEF" for c in val[1:]):
            return val
    return fallback


def _get_or_create_invoice_pref(db: Session, store_id: int) -> StoreInvoicePreference:
    from app.stores._platform.migrations import ensure_invoice_pref_schema
    ensure_invoice_pref_schema(db.get_bind())
    pref = db.query(StoreInvoicePreference).filter(StoreInvoicePreference.store_id == store_id).first()
    if not pref:
        pref = StoreInvoicePreference(store_id=store_id, template_id="modern_orange", accent_color="#F57C00")
        db.add(pref)
        db.commit()
        db.refresh(pref)
    return pref


def _serialize_invoice_pref(pref: StoreInvoicePreference) -> Dict[str, Any]:
    tpl = pref.template_id or "modern_orange"
    return {
        "template_id": tpl,
        "accent_color": getattr(pref, "accent_color", None) or TEMPLATE_DEFAULT_COLORS.get(tpl, "#F57C00"),
        "show_store_address": bool(pref.show_store_address),
        "show_owner_contact": bool(pref.show_owner_contact),
        "show_gst": bool(pref.show_gst),
        "show_bank_details": bool(pref.show_bank_details),
        "show_khata_balance": bool(pref.show_khata_balance),
        "footer_note": pref.footer_note or "",
    }


@router.get("/shop")
def get_shop_settings(
    db: Session = Depends(get_db),
    store: Store = Depends(get_current_store),
    user: User = Depends(get_current_user)
):
    """Fetch shop configuration including currency, invoice template, sound settings, and preferences."""
    setting = store.store_settings
    pref = _get_or_create_invoice_pref(db, store.id)
    return {
        "store_id": store.id,
        "store_name": store.name,
        "currency": store.currency or "INR",
        "currency_symbol": store.currency_symbol or "₹",
        "theme": setting.theme_mode if setting and hasattr(setting, "theme_mode") else "system",
        "language": "en",
        "bill_sound_enabled": True,
        "invoice_template": pref.template_id or "modern_orange",
        "bill_template_id": pref.template_id or "modern_orange",
        "invoice_preferences": _serialize_invoice_pref(pref),
        "low_stock_notification": True,
    }


@router.put("/shop")
def update_shop_settings(
    data: Dict[str, Any] = Body(...),
    db: Session = Depends(get_db),
    store: Store = Depends(get_current_store),
    user: User = Depends(get_current_user)
):
    """Update shop appearance, currency, and invoice template preferences."""
    if "currency" in data or "currency_code" in data:
        curr = data.get("currency") or data.get("currency_code")
        store.currency = curr
        if curr == "USD":
            store.currency_symbol = "$"
        elif curr == "EUR":
            store.currency_symbol = "€"
        else:
            store.currency_symbol = "₹"

    pref = _get_or_create_invoice_pref(db, store.id)
    tpl = data.get("invoice_template") or data.get("bill_template_id") or data.get("template_id")
    if tpl and str(tpl).strip() in VALID_INVOICE_TEMPLATES:
        pref.template_id = str(tpl).strip()
    if "accent_color" in data and data["accent_color"] is not None:
        pref.accent_color = _normalize_hex_color(
            data["accent_color"],
            TEMPLATE_DEFAULT_COLORS.get(pref.template_id, "#F57C00"),
        )
    for flag in ("show_store_address", "show_owner_contact", "show_gst", "show_bank_details", "show_khata_balance"):
        if flag in data and data[flag] is not None:
            setattr(pref, flag, bool(data[flag]))
    if "footer_note" in data and data["footer_note"] is not None:
        pref.footer_note = str(data["footer_note"]).strip()

    db.commit()
    db.refresh(store)
    db.refresh(pref)
    return {
        "success": True,
        "message": "Shop settings updated successfully.",
        "currency": store.currency,
        "currency_symbol": store.currency_symbol,
        "invoice_template": pref.template_id,
        "bill_template_id": pref.template_id,
        "invoice_preferences": _serialize_invoice_pref(pref),
    }


@router.get("/invoice-template")
def get_invoice_template_preference(
    db: Session = Depends(get_db),
    store: Store = Depends(get_current_store),
):
    pref = _get_or_create_invoice_pref(db, store.id)
    return _serialize_invoice_pref(pref)


@router.put("/invoice-template")
def update_invoice_template_preference(
    data: Dict[str, Any] = Body(...),
    db: Session = Depends(get_db),
    store: Store = Depends(get_current_store),
):
    pref = _get_or_create_invoice_pref(db, store.id)
    tpl = data.get("template_id") or data.get("invoice_template") or data.get("bill_template_id")
    if tpl and str(tpl).strip() in VALID_INVOICE_TEMPLATES:
        pref.template_id = str(tpl).strip()
    if "accent_color" in data and data["accent_color"] is not None:
        pref.accent_color = _normalize_hex_color(
            data["accent_color"],
            TEMPLATE_DEFAULT_COLORS.get(pref.template_id, "#F57C00"),
        )
    for flag in ("show_store_address", "show_owner_contact", "show_gst", "show_bank_details", "show_khata_balance"):
        if flag in data and data[flag] is not None:
            setattr(pref, flag, bool(data[flag]))
    if "footer_note" in data and data["footer_note"] is not None:
        pref.footer_note = str(data["footer_note"]).strip()

    # Keep grocery_settings synced when present
    try:
        from ...stores.grocery.models.grocery_setting_model import GrocerySetting
        from ...stores.grocery.core.grocery_cache import invalidate_setting_cache
        gs = db.query(GrocerySetting).filter(GrocerySetting.store_id == store.id).first()
        if gs:
            gs.bill_template_id = pref.template_id
            invalidate_setting_cache(store.id)
    except Exception:
        pass

    db.commit()
    db.refresh(pref)
    return {"success": True, **_serialize_invoice_pref(pref)}

@router.get("/backup/export-csv")
def export_store_csv_backup(
    sections: str = None,
    start_date: str = None,
    end_date: str = None,
    db: Session = Depends(get_db),
    store: Store = Depends(get_current_store),
    user: User = Depends(get_current_user),
):
    """Owner-only CSV backup export supporting all 8 store types and date filtering."""
    from fastapi import HTTPException
    if store.user_id != user.id:
        raise HTTPException(status_code=403, detail="Only the store owner can export CSV backups.")
    from app.stores._base.csv_backup_service import CsvBackupService
    sec_list = [s.strip() for s in sections.split(",") if s.strip()] if sections else None
    return CsvBackupService.export_csv_sections(db, store, sections=sec_list, start_date=start_date, end_date=end_date)


@router.post("/backup/restore-csv")
def restore_store_csv_backup(
    payload: Dict[str, Any] = Body(...),
    db: Session = Depends(get_db),
    store: Store = Depends(get_current_store),
    user: User = Depends(get_current_user),
):
    """Owner-only CSV backup restoration supporting all 8 store types."""
    from fastapi import HTTPException
    if store.user_id != user.id:
        raise HTTPException(status_code=403, detail="Only the store owner can restore CSV backups.")
    from app.stores._base.csv_backup_service import CsvBackupService
    files_map = payload.get("files") if isinstance(payload.get("files"), dict) else payload
    return CsvBackupService.restore_csv_files(db, store, files_map)


@router.get("/backup")
def export_backup(
    db: Session = Depends(get_db),
    store: Store = Depends(get_current_store),
    user: User = Depends(get_current_user)
):
    """Generate complete JSON backup containing all store data isolated to the authenticated user."""
    return BackupService.export_store_backup(db, store)

@router.post("/restore")
def restore_backup(
    payload: Dict[str, Any] = Body(...),
    db: Session = Depends(get_db),
    store: Store = Depends(get_current_store),
    user: User = Depends(get_current_user)
):
    """Restore store data from verified backup JSON object."""
    return BackupService.restore_store_backup(db, store, payload)
