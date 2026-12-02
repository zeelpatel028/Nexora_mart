"""Shared billing and in-stock product router factory for store-isolated modules."""
from typing import Optional
from fastapi import APIRouter, Depends, Query, Response, status
from sqlalchemy.orm import Session

from ...api.dependencies import get_db, get_current_user, get_current_store, get_current_store_context, StoreContext
from ...dependencies.store_access import require_store_type
from ...models.user import User
from ...models.store import Store
from ...schemas.invoice_schema import InvoiceCreate
from ...services.billing_service import BillingService
from ...services.sale_service import SaleService
from ...services.product_service import ProductService
from ...routes.product_routes import _serialize_product
from ...utils.pdf import generate_invoice_pdf


def create_store_billing_router(store_type: str) -> APIRouter:
    """Build a store-type-isolated billing router reusing BillingService and SaleService."""
    router = APIRouter(
        prefix="/billing",
        tags=[f"{store_type.title()} Billing & Invoices"],
        dependencies=[Depends(require_store_type(store_type))],
    )

    @router.post("/make-bill", status_code=status.HTTP_201_CREATED)
    def make_bill(
        data: InvoiceCreate,
        db: Session = Depends(get_db),
        store: Store = Depends(get_current_store),
        user: User = Depends(get_current_user),
    ):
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
        user: User = Depends(get_current_user),
    ):
        items, total = SaleService.list_sales(
            db=db,
            store_id=store.id,
            customer_id=customer_id,
            payment_status=payment_status,
            search=search,
            page=page,
            limit=limit,
        )
        return {"items": items, "total": total, "page": page, "limit": limit}

    @router.get("/invoices/{invoice_id}")
    def get_invoice_detail(
        invoice_id: int,
        db: Session = Depends(get_db),
        store: Store = Depends(get_current_store),
        user: User = Depends(get_current_user),
    ):
        return BillingService.get_invoice_detail(db, store.id, invoice_id)

    @router.get("/invoices/{invoice_id}/pdf")
    def get_invoice_pdf(
        invoice_id: int,
        db: Session = Depends(get_db),
        store: Store = Depends(get_current_store),
        user: User = Depends(get_current_user),
    ):
        data = BillingService.get_invoice_detail(db, store.id, invoice_id)
        pdf_bytes = generate_invoice_pdf(data)
        return Response(
            content=pdf_bytes,
            media_type="application/pdf",
            headers={"Content-Disposition": f"inline; filename=invoice_{invoice_id}.pdf"},
        )

    return router


def create_store_available_products_router(store_type: str) -> APIRouter:
    """Expose store-type-guarded in-stock product lookup for POS billing."""
    router = APIRouter(
        prefix="/billing",
        tags=[f"{store_type.title()} Billing & Invoices"],
        dependencies=[Depends(require_store_type(store_type))],
    )

    @router.get("/products/available")
    def list_available_products(
        search: Optional[str] = None,
        page: int = Query(1, ge=1),
        limit: int = Query(200, ge=1, le=1000),
        db: Session = Depends(get_db),
        ctx: StoreContext = Depends(get_current_store_context),
    ):
        products, _ = ProductService.list_products(
            db=db,
            ctx=ctx,
            search=search,
            is_active=True,
            stock_filter="in_stock",
            sort_by="product_name",
            sort_order="asc",
            page=page,
            limit=limit,
        )
        return [_serialize_product(p) for p in products if float(p.current_stock or 0.0) > 0]

    return router
