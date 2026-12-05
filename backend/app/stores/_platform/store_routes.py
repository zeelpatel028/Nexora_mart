from typing import List
from fastapi import APIRouter, Depends, HTTPException, status
from sqlalchemy.orm import Session
from app.stores._platform.database import get_db
from app.auth.dependencies import get_current_user
from app.auth.user_model import User
from app.stores._platform.store_model import (
    Store,
    ShopCategory,
    StoreOwnerDetails,
    StoreAddress,
    StoreBusinessDetails,
    StoreConfiguration,
    DocumentSequence,
    StoreBankDetails,
)
from app.stores._platform.store_schema import (
    StoreResponse,
    StoreUpdate,
    StoreCreate,
)
from app.stores._platform.store_service import StoreService
from app.stores._platform.redis_client import redis_client

router = APIRouter(prefix="/stores", tags=["Stores"])

def _format_store_response(store: Store) -> dict:
    addr = store.addresses[0] if store.addresses else None
    biz = store.business_details
    cfg = store.configuration
    cat = store.shop_category
    st = store.store_type_rel
    store_type_dict = {
        "id": st.id,
        "code": st.code,
        "name": st.name,
        "description": st.description,
        "icon": st.icon,
        "is_active": st.is_active
    } if st else (
        {
            "id": cat.id if cat else 1,
            "code": cat.code.lower() if cat else "grocery",
            "name": cat.name if cat else (store.store_type or "Grocery Store"),
            "description": cat.description if cat else "",
            "icon": cat.icon if cat else "",
            "is_active": True
        } if cat else None
    )
    return {
        "id": store.id,
        "name": store.name,
        "code": store.code,
        "category_id": store.shop_category_id,
        "store_type_id": store.store_type_id,
        "owner_id": store.user_id,
        "phone": store.owner_details.contact_phone if store.owner_details else None,
        "email": store.owner_details.contact_email if store.owner_details else None,
        "address": f"{addr.address_line1}, {addr.city}" if addr else None,
        "city": addr.city if addr else None,
        "tax_number": biz.gstin if biz else None,
        "currency": store.currency,
        "currency_symbol": store.currency_symbol,
        "is_active": store.is_active,
        "store_type": store_type_dict,
        "category": {
            "id": cat.id,
            "name": cat.name,
            "code": cat.code,
            "description": cat.description,
            "icon": cat.icon,
            "is_system": getattr(cat, "is_system", True),
            "is_active": getattr(cat, "is_active", True)
        } if cat else None,
        "configuration": {
            "enable_barcode_scanner": cfg.enable_barcode_scanner if cfg else True,
            "low_stock_threshold": cfg.low_stock_threshold if cfg else 5,
            "tax_rate": cfg.tax_rate if cfg else 0.0,
            "invoice_prefix": cfg.invoice_prefix if cfg else "INV"
        } if cfg else None
    }

@router.get("", response_model=List[StoreResponse], include_in_schema=False)
@router.get("/", response_model=List[StoreResponse])
def list_user_stores(
    db: Session = Depends(get_db),
    current_user: User = Depends(get_current_user)
):
    """List all retail stores managed or owned by authenticated merchant"""
    stores = StoreService.get_user_stores(db, current_user)
    return [_format_store_response(s) for s in stores]

@router.get("/my-store", response_model=StoreResponse)
@router.get("/current", response_model=StoreResponse)
def get_my_store(
    db: Session = Depends(get_db),
    current_user: User = Depends(get_current_user)
):
    """Get active store details for authenticated merchant"""
    cache_key = f"tulsimart:store:my_store:{current_user.id}"
    cached = redis_client.get_json(cache_key)
    if cached is not None:
        return cached
    store = StoreService.get_user_store(db, current_user)
    res = _format_store_response(store)
    redis_client.set_json(cache_key, res, expire=60)
    return res


@router.patch("/current", response_model=StoreResponse)
def update_current_store(
    request: StoreUpdate,
    db: Session = Depends(get_db),
    current_user: User = Depends(get_current_user)
):
    """Update permitted fields for authenticated user's current store"""
    store = StoreService.get_user_store(db, current_user)
    updated = StoreService.update_store(db, store.id, request, current_user)
    redis_client.delete(f"tulsimart:store:my_store:{current_user.id}", f"tulsimart:auth:me:{current_user.id}")
    redis_client.delete_pattern(f"tulsimart:store:fastctx:*:{current_user.id}")
    return _format_store_response(updated)

@router.post("", response_model=StoreResponse, status_code=status.HTTP_201_CREATED, include_in_schema=False)
@router.post("/", response_model=StoreResponse, status_code=status.HTTP_201_CREATED)
def create_new_store(
    request: StoreCreate,
    db: Session = Depends(get_db),
    current_user: User = Depends(get_current_user)
):
    """Create a new retail store under the authenticated merchant account"""
    cat = db.query(ShopCategory).filter(ShopCategory.id == request.category_id).first()
    if not cat:
        raise HTTPException(status_code=400, detail="Invalid shop category.")

    import random
    code_suffix = f"{random.randint(100, 999)}"
    new_store = Store(
        user_id=current_user.id,
        shop_category_id=cat.id,
        name=request.name.strip(),
        code=f"STR-{cat.code[:3].upper()}-{code_suffix}",
        currency=request.currency or "INR",
        currency_symbol="₹" if (request.currency or "INR") == "INR" else "$",
        is_active=True
    )
    db.add(new_store)
    db.commit()
    db.refresh(new_store)

    # Auto-provision owner details
    owner = StoreOwnerDetails(
        store_id=new_store.id,
        owner_name=current_user.full_name,
        contact_phone=request.phone or current_user.phone,
        contact_email=request.email or current_user.email
    )
    db.add(owner)

    # Auto-provision address
    addr = StoreAddress(
        store_id=new_store.id,
        address_line1=request.address or "Commercial Complex",
        city=request.city or "Mumbai",
        state="Maharashtra",
        country="India",
        postal_code="400001",
        is_primary=True
    )
    db.add(addr)

    # Auto-provision business details
    biz = StoreBusinessDetails(
        store_id=new_store.id,
        legal_name=new_store.name,
        business_type=cat.name,
        gstin=request.tax_number,
        tax_type="GST"
    )
    db.add(biz)

    # Auto-provision configuration
    cfg = StoreConfiguration(
        store_id=new_store.id,
        enable_barcode_scanner=True,
        low_stock_threshold=5,
        tax_rate=0.0,
        invoice_prefix="INV",
        allow_negative_stock=False,
        dark_mode_default=False
    )
    db.add(cfg)

    # Auto-provision document sequences
    for doc_type, prefix in [('INVOICE', 'INV'), ('ORDER', 'ORD'), ('PURCHASE', 'PUR'), ('RETURN', 'RET'), ('REFUND', 'REF')]:
        seq = DocumentSequence(
            store_id=new_store.id,
            document_type=doc_type,
            prefix=prefix,
            next_number=1001,
            padding=4
        )
        db.add(seq)

    db.commit()
    db.refresh(new_store)
    return _format_store_response(new_store)

@router.post("/switch/{store_id}", response_model=StoreResponse)
def switch_active_store(
    store_id: int,
    db: Session = Depends(get_db),
    current_user: User = Depends(get_current_user)
):
    """Switch active merchant store"""
    store = db.query(Store).filter(
        Store.id == store_id,
        Store.user_id == current_user.id,
        Store.is_active == True
    ).first()
    if not store:
        raise HTTPException(
            status_code=status.HTTP_404_NOT_FOUND,
            detail="Store not found or you do not have permission to access it."
        )
    return _format_store_response(store)

@router.put("/my-store", response_model=StoreResponse)
def update_my_store(
    request: StoreUpdate,
    db: Session = Depends(get_db),
    current_user: User = Depends(get_current_user)
):
    """Update active store profile, name, category, or address"""
    store = StoreService.get_user_store(db, current_user)
    if request.name is not None and request.name.strip():
        store.name = request.name.strip()
    if request.category_id is not None:
        cat = db.query(ShopCategory).filter(ShopCategory.id == request.category_id).first()
        if cat:
            store.shop_category_id = cat.id
            db_user = db.query(User).filter(User.id == current_user.id).first()
            if db_user:
                db_user.store_type = cat.name
    if request.currency is not None:
        store.currency = request.currency.upper()
        store.currency_symbol = "₹" if store.currency == "INR" else "$"

    if request.phone is not None and store.owner_details:
        store.owner_details.contact_phone = request.phone
    if request.email is not None and store.owner_details:
        store.owner_details.contact_email = request.email

    if request.address is not None or request.city is not None:
        if store.addresses:
            if request.address:
                store.addresses[0].address_line1 = request.address
            if request.city:
                store.addresses[0].city = request.city
        else:
            addr = StoreAddress(
                store_id=store.id,
                address_line1=request.address or "Main Road",
                city=request.city or "City",
                country="India",
                is_primary=True
            )
            db.add(addr)

    if request.tax_number is not None:
        if store.business_details:
            store.business_details.gstin = request.tax_number
        else:
            biz = StoreBusinessDetails(
                store_id=store.id,
                gstin=request.tax_number,
                tax_type="GST"
            )
            db.add(biz)

    db.commit()
    db.refresh(store)
    redis_client.delete(f"tulsimart:store:my_store:{current_user.id}", f"tulsimart:auth:me:{current_user.id}")
    redis_client.delete_pattern(f"tulsimart:store:fastctx:*:{current_user.id}")
    return _format_store_response(store)

def _safe_rel(obj, attr: str, default=None):
    try:
        return getattr(obj, attr)
    except Exception:
        return default


def _build_store_info_payload(store: Store, current_user: User) -> dict:
    addrs = _safe_rel(store, "addresses") or []
    addr = addrs[0] if addrs else None
    biz = _safe_rel(store, "business_details")
    cfg = _safe_rel(store, "configuration")
    owner = _safe_rel(store, "owner_details")
    bank = _safe_rel(store, "bank_details")
    cat = _safe_rel(store, "shop_category")

    reg_date = store.registration_date or (store.created_at.strftime("%d-%m-%Y") if store.created_at else "")
    sequences = _safe_rel(store, "sequences") or []
    seqs = {s.document_type: s.prefix for s in sequences} if sequences else {}

    return {
        "basic_store_info": {
            "store_id": getattr(store, "store_code", None) or f"STR{store.id:03d}",
            "store_name": store.name or "",
            "store_code": store.code or "",
            "store_type": getattr(store, "store_type", None) or (cat.name if cat else ""),
            "store_category": getattr(store, "store_category", None) or "",
            "store_description": getattr(store, "description", None) or "",
            "store_logo": store.logo_url or "",
            "store_image": getattr(store, "image_url", None) or "",
            "store_status": getattr(store, "store_status", None) or ("Active" if store.is_active else "Inactive"),
            "registration_date": reg_date,
        },
        "store_owner_details": {
            "owner_id": getattr(owner, "owner_id", None) or "",
            "owner_name": (owner.owner_name or "") if owner else "",
            "owner_email": (owner.contact_email or "") if owner else "",
            "owner_phone": (owner.contact_phone or "") if owner else "",
            "alternate_phone": (owner.alternate_phone or "") if owner else "",
            "owner_address": (owner.owner_address or "") if owner else "",
            "owner_profile_image": (owner.owner_profile_image or "") if owner else "",
        },
        "store_address_details": {
            "address_line1": (addr.address_line1 or "") if addr else "",
            "address_line2": (addr.address_line2 or "") if addr else "",
            "landmark": (addr.landmark or "") if addr else "",
            "city": (addr.city or "") if addr else "",
            "state": (addr.state or "") if addr else "",
            "district": (addr.district or "") if addr else "",
            "country": (addr.country or "") if addr else "",
            "pincode": (addr.postal_code or "") if addr else "",
        },
        "bank_details": {
            "account_holder_name": (bank.account_holder_name or "") if bank else "",
            "bank_name": (bank.bank_name or "") if bank else "",
            "account_number": (bank.account_number or "") if bank else "",
            "ifsc_code": (bank.ifsc_code or "") if bank else "",
            "branch_name": (bank.branch_name or "") if bank else "",
            "upi_id": (bank.upi_id or "") if bank else "",
        },
        "business_details": {
            "legal_name": (biz.legal_name or "") if biz else "",
            "gst_number": (biz.gstin or "") if biz else "",
            "pan_number": (biz.pan_number or "") if biz else ((owner.pan_number or "") if owner else ""),
            "tax_type": (biz.tax_type or "") if biz else "",
            "business_registration_number": (biz.trade_license_no or "") if biz else "",
            "business_email": (biz.business_email or "") if biz else "",
            "business_phone": (biz.business_phone or "") if biz else "",
            "default_tax_rate": (
                str(cfg.default_tax_rate)
                if cfg and cfg.default_tax_rate is not None and cfg.default_tax_rate > 0
                else ""
            ),
        },
        "store_configuration": {
            "store_opening_time": (cfg.store_opening_time or "") if cfg else "",
            "store_closing_time": (cfg.store_closing_time or "") if cfg else "",
            "working_days": (cfg.working_days or "") if cfg else "",
            "currency": (cfg.currency or "") if cfg else "",
            "default_tax_rate": getattr(cfg, "tax_rate", 0.0) or 0.0,
            "invoice_prefix": seqs.get("INVOICE", getattr(cfg, "invoice_prefix", "INV")),
            "invoice_starting_number": getattr(cfg, "invoice_starting_number", 1) or 1,
            "low_stock_alert": getattr(cfg, "low_stock_threshold", 5) or 5,
            "return_period": (cfg.return_period or "") if cfg else "",
            "store_language": (cfg.store_language or "") if cfg else "",
        },
        "system_information": {
            "created_at": store.created_at.strftime("%d-%m-%Y %H:%M:%S") if store.created_at else "",
            "updated_at": store.updated_at.strftime("%d-%m-%Y %H:%M:%S") if store.updated_at else "",
            "created_by": getattr(store, "created_by", None) or "",
            "updated_by": getattr(store, "updated_by", None) or "",
            "last_login": current_user.last_login.strftime("%d-%m-%Y %H:%M:%S") if getattr(current_user, "last_login", None) else "",
            "account_status": "Active & Verified" if current_user.is_active else "Inactive",
        },
        "store_prefixes": {
            "invoice": seqs.get("INVOICE", "INV"),
            "debit_customer": seqs.get("DEBIT_CUSTOMER", "DBC"),
            "walkin_customer": seqs.get("WALKIN_CUSTOMER", "WIC"),
            "supplier": seqs.get("SUPPLIER", "SUP"),
            "order": seqs.get("ORDER", "ORD"),
            "multi_store_code": f"STR{store.id:03d}",
            "multi_store_example": f"INV-STR{store.id:03d}-000001",
        },
    }


def _apply_store_info_update(db: Session, store: Store, current_user: User, payload: dict):
    basic = payload.get("basic_store_info") or payload.get("store_details") or {}
    owner_info = payload.get("store_owner_details") or payload.get("owner_details") or {}
    address_info = payload.get("store_address_details") or payload.get("address") or {}
    bank_info = payload.get("bank_details") or {}
    biz_info = payload.get("business_details") or payload.get("gst_tax") or {}
    config_info = payload.get("store_configuration") or {}
    prefix_info = payload.get("store_prefixes") or {}

    if isinstance(basic, dict) and basic:
        if "store_name" in basic and basic["store_name"] is not None:
            store.name = str(basic["store_name"]).strip()
        if "store_code" in basic and basic["store_code"] is not None:
            store.code = str(basic["store_code"]).strip()
            store.store_code = store.code
        if "store_type" in basic and basic["store_type"] is not None:
            store.store_type = str(basic["store_type"]).strip()
        if "store_category" in basic and basic["store_category"] is not None:
            store.store_category = str(basic["store_category"]).strip()
        if "store_description" in basic and basic["store_description"] is not None:
            store.description = str(basic["store_description"]).strip()
        if "phone" in basic and basic["phone"] is not None:
            store.phone = str(basic["phone"]).strip()
        if "store_status" in basic and basic["store_status"]:
            store.store_status = str(basic["store_status"]).strip()

    # Owner Details (create row if missing; never overwrite with empty unless key was sent intentionally)
    if isinstance(owner_info, dict) and owner_info:
        owner = store.owner_details
        if not owner:
            owner = StoreOwnerDetails(
                store_id=store.id,
                owner_id=f"OWN{current_user.id:03d}",
                owner_name=str(owner_info.get("owner_name") or "").strip(),
            )
            db.add(owner)
            db.flush()
        if "owner_name" in owner_info and owner_info["owner_name"] is not None:
            owner.owner_name = str(owner_info["owner_name"]).strip()
        if "owner_phone" in owner_info or "contact_phone" in owner_info:
            val = owner_info.get("owner_phone", owner_info.get("contact_phone"))
            if val is not None:
                owner.contact_phone = str(val).strip()
        if "alternate_phone" in owner_info and owner_info["alternate_phone"] is not None:
            owner.alternate_phone = str(owner_info["alternate_phone"]).strip()
        if "owner_email" in owner_info or "contact_email" in owner_info:
            val = owner_info.get("owner_email", owner_info.get("contact_email"))
            if val is not None:
                owner.contact_email = str(val).strip()
        if "owner_address" in owner_info and owner_info["owner_address"] is not None:
            owner.owner_address = str(owner_info["owner_address"]).strip()

    # Address Details (create row if missing)
    if isinstance(address_info, dict) and address_info:
        addr = store.addresses[0] if store.addresses else None
        if not addr:
            addr = StoreAddress(
                store_id=store.id,
                address_line1=str(address_info.get("address_line1") or "").strip(),
                city=str(address_info.get("city") or "").strip(),
                is_primary=True,
            )
            db.add(addr)
            db.flush()
        for src_k, dest_k in [
            ("address_line1", "address_line1"),
            ("address_line2", "address_line2"),
            ("landmark", "landmark"),
            ("city", "city"),
            ("state", "state"),
            ("district", "district"),
            ("country", "country"),
            ("pincode", "postal_code"),
            ("postal_code", "postal_code"),
        ]:
            if src_k in address_info and address_info[src_k] is not None:
                setattr(addr, dest_k, str(address_info[src_k]).strip())

    # Bank Details (create row if missing)
    if isinstance(bank_info, dict) and bank_info:
        bank = store.bank_details
        if not bank:
            bank = StoreBankDetails(store_id=store.id)
            db.add(bank)
            db.flush()
        for k in ["account_holder_name", "bank_name", "account_number", "ifsc_code", "branch_name", "upi_id"]:
            if k in bank_info and bank_info[k] is not None:
                val = str(bank_info[k]).strip()
                if k == "ifsc_code":
                    val = val.upper()
                setattr(bank, k, val)

    # GST & Tax / Business Details (create row if missing)
    if isinstance(biz_info, dict) and biz_info:
        biz = store.business_details
        if not biz:
            biz = StoreBusinessDetails(store_id=store.id, tax_type="GST")
            db.add(biz)
            db.flush()
        if "legal_name" in biz_info and biz_info["legal_name"] is not None:
            biz.legal_name = str(biz_info["legal_name"]).strip()
        if "gst_number" in biz_info or "gstin" in biz_info:
            val = biz_info.get("gst_number", biz_info.get("gstin"))
            if val is not None:
                biz.gstin = str(val).strip().upper()
                store.gst_number = biz.gstin
        if "pan_number" in biz_info and biz_info["pan_number"] is not None:
            biz.pan_number = str(biz_info["pan_number"]).strip().upper()
        if "tax_type" in biz_info and biz_info["tax_type"] is not None:
            biz.tax_type = str(biz_info["tax_type"]).strip() or "GST"
        if "business_registration_number" in biz_info and biz_info["business_registration_number"] is not None:
            biz.trade_license_no = str(biz_info["business_registration_number"]).strip()
        if "business_email" in biz_info and biz_info["business_email"] is not None:
            biz.business_email = str(biz_info["business_email"]).strip()
        if "business_phone" in biz_info and biz_info["business_phone"] is not None:
            biz.business_phone = str(biz_info["business_phone"]).strip()
        if "default_tax_rate" in biz_info and str(biz_info["default_tax_rate"]).strip() != "":
            try:
                rate_val = float(biz_info["default_tax_rate"])
                if store.configuration:
                    store.configuration.default_tax_rate = rate_val
                    store.configuration.tax_rate = rate_val
            except (ValueError, TypeError):
                pass

    # Config
    if isinstance(config_info, dict) and config_info and store.configuration:
        cfg = store.configuration
        if config_info.get("store_opening_time"):
            cfg.store_opening_time = config_info["store_opening_time"]
        if config_info.get("store_closing_time"):
            cfg.store_closing_time = config_info["store_closing_time"]
        if config_info.get("working_days"):
            cfg.working_days = config_info["working_days"]
        if config_info.get("default_tax_rate") is not None and str(config_info["default_tax_rate"]).strip() != "":
            cfg.tax_rate = float(config_info["default_tax_rate"])
            cfg.default_tax_rate = cfg.tax_rate
        if config_info.get("invoice_prefix"):
            cfg.invoice_prefix = config_info["invoice_prefix"]
        if config_info.get("invoice_starting_number"):
            cfg.invoice_starting_number = int(config_info["invoice_starting_number"])
        if config_info.get("low_stock_alert"):
            cfg.low_stock_threshold = int(config_info["low_stock_alert"])
        if config_info.get("return_period"):
            cfg.return_period = config_info["return_period"]
        if config_info.get("store_language"):
            cfg.store_language = config_info["store_language"]

    # Prefixes
    if isinstance(prefix_info, dict) and prefix_info:
        for doc_type, pfx in [
            ("INVOICE", prefix_info.get("invoice")),
            ("DEBIT_CUSTOMER", prefix_info.get("debit_customer")),
            ("WALKIN_CUSTOMER", prefix_info.get("walkin_customer")),
            ("SUPPLIER", prefix_info.get("supplier")),
            ("ORDER", prefix_info.get("order")),
        ]:
            if pfx:
                seq = db.query(DocumentSequence).filter(
                    DocumentSequence.store_id == store.id,
                    DocumentSequence.document_type == doc_type
                ).first()
                if seq:
                    seq.prefix = pfx
                else:
                    db.add(DocumentSequence(
                        store_id=store.id,
                        document_type=doc_type,
                        prefix=pfx,
                        next_number=1,
                        padding=6,
                        multi_store_code=f"STR{store.id:03d}",
                        sample_example=f"{pfx}-STR{store.id:03d}-000001",
                    ))

    db.commit()
    db.refresh(store)


@router.get("/account-details")
def get_store_account_details(
    db: Session = Depends(get_db),
    current_user: User = Depends(get_current_user)
):
    """Retrieve saved store information strictly scoped to the authenticated user (no fake defaults)."""
    store = StoreService.get_user_store(db, current_user)
    return _build_store_info_payload(store, current_user)


@router.put("/account-details")
def update_store_account_details(
    payload: dict,
    db: Session = Depends(get_db),
    current_user: User = Depends(get_current_user)
):
    """Save & update store information sections cleanly without overwriting existing saved fields."""
    store = StoreService.get_user_store(db, current_user)
    _apply_store_info_update(db, store, current_user, payload or {})
    return {
        "success": True,
        "message": "Store information saved successfully.",
        **_build_store_info_payload(store, current_user),
    }


@router.get("/info")
def get_store_info(
    db: Session = Depends(get_db),
    current_user: User = Depends(get_current_user)
):
    """Get 5-card Store Information for the authenticated user's store."""
    store = StoreService.get_user_store(db, current_user)
    return _build_store_info_payload(store, current_user)


@router.put("/info")
def update_store_info(
    payload: dict,
    db: Session = Depends(get_db),
    current_user: User = Depends(get_current_user)
):
    """Save any of the 5 Store Information sections for the authenticated user's store."""
    store = StoreService.get_user_store(db, current_user)
    _apply_store_info_update(db, store, current_user, payload or {})
    return {
        "success": True,
        "message": "Store information saved successfully.",
        **_build_store_info_payload(store, current_user),
    }
