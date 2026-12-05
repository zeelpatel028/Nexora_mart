from typing import Optional
from fastapi import APIRouter, Depends, Query, Response, status
from sqlalchemy.orm import Session
from app.auth.dependencies import (
    get_db,
    get_current_user,
    get_current_store,
)
from app.auth.user_model import User
from app.stores._platform.store_model import Store
from app.stores._legacy.schemas.invoice_schema import InvoiceCreate, InvoiceResponse
from app.stores._legacy.services.billing_service import BillingService
from app.stores._legacy.services.sale_service import SaleService
from app.stores._base.pdf import generate_invoice_pdf

router = APIRouter(prefix="/billing", tags=["Billing & Invoices"])

@router.post("/make-bill", status_code=status.HTTP_201_CREATED)
def make_bill(
    data: InvoiceCreate,
    db: Session = Depends(get_db),
    store: Store = Depends(get_current_store),
    user: User = Depends(get_current_user)
):
    """
    Generate customer bill (Walk-in or Khata customer).
    Calculates tax separately for each line item using standard GST formula:
    Taxable = Selling Price / (1 + GST / 100), GST Amount = Selling Price - Taxable.
    Atomically updates stock, logs stock movement, and updates Khata ledger.
    """
    return BillingService.make_bill(db, store, user, data)

@router.get("/invoices")
def list_invoices(
    customer_id: Optional[int] = None,
    payment_status: Optional[str] = None,
    search: Optional[str] = None,
    page: int = Query(1, ge=1),
    limit: int = Query(50, ge=1, le=100),
    db: Session = Depends(get_db),
    store: Store = Depends(get_current_store),
    user: User = Depends(get_current_user)
):
    """List store sales invoices with pagination and search."""
    items, total = SaleService.list_sales(
        db=db,
        store_id=store.id,
        customer_id=customer_id,
        payment_status=payment_status,
        search=search,
        page=page,
        limit=limit
    )
    return {
        "items": items,
        "total": total,
        "page": page,
        "limit": limit
    }

@router.get("/invoices/{invoice_id}")
def get_invoice_detail(
    invoice_id: int,
    db: Session = Depends(get_db),
    store: Store = Depends(get_current_store),
    user: User = Depends(get_current_user)
):
    """Fetch complete invoice data formatted for printable templates, sharing, and PDF generation."""
    return BillingService.get_invoice_detail(db, store.id, invoice_id)


@router.get("/invoices/{invoice_id}/pdf")
def get_invoice_pdf(
    invoice_id: int,
    db: Session = Depends(get_db),
    store: Store = Depends(get_current_store),
    user: User = Depends(get_current_user)
):
    """Generate and download invoice PDF rendered with the bill's saved template."""
    data = BillingService.get_invoice_detail(db, store.id, invoice_id)
    pdf_bytes = generate_invoice_pdf(data)
    return Response(
        content=pdf_bytes,
        media_type="application/pdf",
        headers={"Content-Disposition": f"inline; filename=invoice_{invoice_id}.pdf"},
    )
