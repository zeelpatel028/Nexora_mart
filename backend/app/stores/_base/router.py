"""
FastAPI Router Builders for the 7 Store Modules:
home, customer, supplier, product, bill, setting, report.
All routes enforce store ownership and store_type isolation via `require_store_type`.
"""
from typing import Optional
from fastapi import APIRouter, Depends, Query, Response, status
from sqlalchemy.orm import Session

from app.auth.permissions import require_store_type
from app.stores._platform.database import get_db
from app.stores._platform.store_model import Store
from .models_factory import StoreModelsBundle
from .schemas import (
    StoreCustomerCreate,
    StoreCustomerPaymentPayload,
    StoreCustomerUpdate,
    StoreMakeBillRequest,
    StorePrefixesUpdate,
    StoreProductCreate,
    StoreProductUpdate,
    StorePurchaseOrderCreate,
    StorePurchaseOrderPayment,
    StorePurchaseOrderReceive,
    StoreSettingUpdate,
    StoreStockAdjustPayload,
    StoreSupplierCreate,
    StoreSupplierUpdate,
)
from .service import StoreModuleService
from .queries import StoreQueries
from .comprehensive_report_service import ComprehensiveReportService
from .report_pdf import generate_comprehensive_report_pdf


def build_home_router(M: StoreModelsBundle, service_cls=StoreModuleService) -> APIRouter:
    router = APIRouter(prefix="/home", tags=[f"{M.store_key.capitalize()} Home"])
    store_dep = require_store_type(M.store_key)

    @router.get("/overview")
    def get_overview(db: Session = Depends(get_db), store: Store = Depends(store_dep)):
        return service_cls.get_home_overview(db, M, store)

    return router


def build_customer_router(M: StoreModelsBundle, service_cls=StoreModuleService) -> APIRouter:
    router = APIRouter(prefix="/customer", tags=[f"{M.store_key.capitalize()} Customer"])
    store_dep = require_store_type(M.store_key)

    @router.get("/preview-id")
    def preview_id(db: Session = Depends(get_db), store: Store = Depends(store_dep)):
        return {"next_id": service_cls.preview_next_id(db, M, store.id, "debit_customer")}

    @router.get("/dashboard")
    def dashboard_metrics(db: Session = Depends(get_db), store: Store = Depends(store_dep)):
        return StoreQueries.get_customer_dashboard(db, M, store.id)

    @router.get("")
    def list_customers(
        search: Optional[str] = None,
        sort_by: str = Query("id"),
        sort_order: str = Query("desc"),
        page: int = Query(1, ge=1),
        limit: int = Query(50, ge=1, le=200),
        db: Session = Depends(get_db),
        store: Store = Depends(store_dep),
    ):
        items, total = service_cls.list_customers(
            db, M, store.id, search=search, sort_by=sort_by, sort_order=sort_order, page=page, limit=limit
        )
        return {"items": items, "total": total, "page": page, "limit": limit}

    @router.post("", status_code=status.HTTP_201_CREATED)
    def create_customer(
        payload: StoreCustomerCreate,
        db: Session = Depends(get_db),
        store: Store = Depends(store_dep),
    ):
        return service_cls.create_customer(db, M, store, payload)

    @router.get("/{customer_id}")
    def get_customer_detail(
        customer_id: int,
        db: Session = Depends(get_db),
        store: Store = Depends(store_dep),
    ):
        return service_cls.get_customer_detail(db, M, store.id, customer_id)

    @router.put("/{customer_id}")
    def update_customer(
        customer_id: int,
        payload: StoreCustomerUpdate,
        db: Session = Depends(get_db),
        store: Store = Depends(store_dep),
    ):
        return service_cls.update_customer(db, M, store.id, customer_id, payload)

    @router.delete("/{customer_id}")
    def delete_customer(
        customer_id: int,
        db: Session = Depends(get_db),
        store: Store = Depends(store_dep),
    ):
        return service_cls.delete_customer(db, M, store.id, customer_id)

    @router.post("/{customer_id}/payment")
    def record_payment(
        customer_id: int,
        payload: StoreCustomerPaymentPayload,
        db: Session = Depends(get_db),
        store: Store = Depends(store_dep),
    ):
        return service_cls.record_customer_payment(db, M, store.id, customer_id, payload)

    @router.get("/{customer_id}/statement/pdf")
    def statement_pdf(
        customer_id: int,
        db: Session = Depends(get_db),
        store: Store = Depends(store_dep),
    ):
        pdf_bytes = service_cls.generate_customer_statement_pdf(db, M, store.id, customer_id)
        return Response(
            content=pdf_bytes,
            media_type="application/pdf",
            headers={"Content-Disposition": f"attachment; filename={M.store_key}_customer_{customer_id}.pdf"},
        )

    return router


def build_supplier_router(M: StoreModelsBundle, service_cls=StoreModuleService) -> APIRouter:
    router = APIRouter(prefix="/supplier", tags=[f"{M.store_key.capitalize()} Supplier"])
    store_dep = require_store_type(M.store_key)

    @router.get("/preview-id")
    def preview_id(db: Session = Depends(get_db), store: Store = Depends(store_dep)):
        return {"next_id": service_cls.preview_next_id(db, M, store.id, "supplier")}

    @router.get("/dashboard")
    def dashboard_metrics(db: Session = Depends(get_db), store: Store = Depends(store_dep)):
        return StoreQueries.get_supplier_dashboard(db, M, store.id)

    @router.get("/orders")
    def list_orders(
        supplier_id: Optional[int] = None,
        status_filter: Optional[str] = None,
        page: int = Query(1, ge=1),
        limit: int = Query(50, ge=1, le=200),
        db: Session = Depends(get_db),
        store: Store = Depends(store_dep),
    ):
        orders, total = StoreQueries.list_purchase_orders(
            db, M, store.id, supplier_id=supplier_id, status_filter=status_filter, page=page, limit=limit
        )
        return {
            "items": [
                {
                    "id": o.id,
                    "order_code": o.order_code,
                    "supplier_id": o.supplier_id,
                    "product_id": o.product_id,
                    "qty": o.qty,
                    "unit": o.unit,
                    "purchase_price": o.purchase_price,
                    "total_amount": o.total_amount,
                    "paid_amount": o.paid_amount,
                    "status": o.status,
                    "payment_status": o.payment_status,
                    "created_at": o.created_at.isoformat() if o.created_at else None,
                }
                for o in orders
            ],
            "total": total,
            "page": page,
            "limit": limit,
        }

    @router.post("/orders", status_code=status.HTTP_201_CREATED)
    def place_order(
        payload: StorePurchaseOrderCreate,
        db: Session = Depends(get_db),
        store: Store = Depends(store_dep),
    ):
        return service_cls.place_purchase_order(db, M, store, payload)

    @router.post("/orders/{order_id}/receive")
    def receive_order(
        order_id: int,
        payload: StorePurchaseOrderReceive,
        db: Session = Depends(get_db),
        store: Store = Depends(store_dep),
    ):
        return service_cls.receive_purchase_order(db, M, store, order_id, payload)

    @router.post("/orders/{order_id}/pay")
    def pay_order(
        order_id: int,
        payload: StorePurchaseOrderPayment,
        db: Session = Depends(get_db),
        store: Store = Depends(store_dep),
    ):
        return service_cls.pay_purchase_order(db, M, store, order_id, payload)

    @router.get("")
    def list_suppliers(
        search: Optional[str] = None,
        sort_by: str = Query("id"),
        sort_order: str = Query("desc"),
        page: int = Query(1, ge=1),
        limit: int = Query(50, ge=1, le=200),
        db: Session = Depends(get_db),
        store: Store = Depends(store_dep),
    ):
        items, total = service_cls.list_suppliers(
            db, M, store.id, search=search, sort_by=sort_by, sort_order=sort_order, page=page, limit=limit
        )
        return {"items": items, "total": total, "page": page, "limit": limit}

    @router.post("", status_code=status.HTTP_201_CREATED)
    def create_supplier(
        payload: StoreSupplierCreate,
        db: Session = Depends(get_db),
        store: Store = Depends(store_dep),
    ):
        return service_cls.create_supplier(db, M, store, payload)

    @router.get("/{supplier_id}")
    def get_supplier_detail(
        supplier_id: int,
        db: Session = Depends(get_db),
        store: Store = Depends(store_dep),
    ):
        return service_cls.get_supplier_detail(db, M, store.id, supplier_id)

    @router.put("/{supplier_id}")
    def update_supplier(
        supplier_id: int,
        payload: StoreSupplierUpdate,
        db: Session = Depends(get_db),
        store: Store = Depends(store_dep),
    ):
        return service_cls.update_supplier(db, M, store.id, supplier_id, payload)

    @router.delete("/{supplier_id}")
    def delete_supplier(
        supplier_id: int,
        db: Session = Depends(get_db),
        store: Store = Depends(store_dep),
    ):
        return service_cls.delete_supplier(db, M, store.id, supplier_id)

    @router.get("/{supplier_id}/statement/pdf")
    def supplier_statement_pdf(
        supplier_id: int,
        db: Session = Depends(get_db),
        store: Store = Depends(store_dep),
    ):
        pdf_bytes = service_cls.generate_supplier_statement_pdf(db, M, store.id, supplier_id)
        return Response(
            content=pdf_bytes,
            media_type="application/pdf",
            headers={"Content-Disposition": f"attachment; filename={M.store_key}_supplier_{supplier_id}.pdf"},
        )

    return router


def build_product_router(M: StoreModelsBundle, service_cls=StoreModuleService) -> APIRouter:
    router = APIRouter(prefix="/product", tags=[f"{M.store_key.capitalize()} Product"])
    store_dep = require_store_type(M.store_key)

    @router.get("/preview-id")
    def preview_id(db: Session = Depends(get_db), store: Store = Depends(store_dep)):
        return {"next_id": service_cls.preview_next_id(db, M, store.id, "product")}

    @router.get("/form-config")
    def form_config(store: Store = Depends(store_dep)):
        return service_cls.get_form_config(M)

    @router.get("")
    def list_products(
        search: Optional[str] = None,
        category: Optional[str] = None,
        low_stock_only: bool = False,
        expiring_only: bool = False,
        in_stock_only: bool = False,
        sort_by: str = Query("created_at"),
        sort_order: str = Query("desc"),
        page: int = Query(1, ge=1),
        limit: int = Query(50, ge=1, le=200),
        db: Session = Depends(get_db),
        store: Store = Depends(store_dep),
    ):
        items, total = service_cls.list_products(
            db, M, store.id,
            search=search, category=category,
            low_stock_only=low_stock_only, expiring_only=expiring_only,
            in_stock_only=in_stock_only, sort_by=sort_by, sort_order=sort_order,
            page=page, limit=limit,
        )
        return {"items": items, "total": total, "page": page, "limit": limit}

    @router.post("", status_code=status.HTTP_201_CREATED)
    def create_product(
        payload: StoreProductCreate,
        db: Session = Depends(get_db),
        store: Store = Depends(store_dep),
    ):
        return service_cls.create_product(db, M, store, payload)

    @router.get("/{product_id}")
    def get_product_detail(
        product_id: str,
        db: Session = Depends(get_db),
        store: Store = Depends(store_dep),
    ):
        return service_cls.get_product_detail(db, M, store.id, product_id)

    @router.put("/{product_id}")
    def update_product(
        product_id: str,
        payload: StoreProductUpdate,
        db: Session = Depends(get_db),
        store: Store = Depends(store_dep),
    ):
        return service_cls.update_product(db, M, store.id, product_id, payload)

    @router.post("/{product_id}/stock")
    def adjust_stock(
        product_id: str,
        payload: StoreStockAdjustPayload,
        db: Session = Depends(get_db),
        store: Store = Depends(store_dep),
    ):
        return service_cls.adjust_stock(db, M, store.id, product_id, payload.change_qty)

    @router.get("/{product_id}/batches")
    def get_batches(
        product_id: str,
        db: Session = Depends(get_db),
        store: Store = Depends(store_dep),
    ):
        batches = StoreQueries.get_product_batches(db, M, store.id, product_id)
        return [
            {
                "id": b.id,
                "qty": b.qty,
                "remaining_qty": b.remaining_qty,
                "expiry_date": str(b.expiry_date)[:10] if b.expiry_date else None,
                "received_at": b.received_at.isoformat() if b.received_at else None,
            }
            for b in batches
        ]

    @router.delete("/{product_id}")
    def delete_product(
        product_id: str,
        db: Session = Depends(get_db),
        store: Store = Depends(store_dep),
    ):
        return service_cls.delete_product(db, M, store.id, product_id)

    return router


def build_bill_router(M: StoreModelsBundle, service_cls=StoreModuleService) -> APIRouter:
    router = APIRouter(prefix="/bill", tags=[f"{M.store_key.capitalize()} Bill"])
    store_dep = require_store_type(M.store_key)

    @router.post("/make-bill", status_code=status.HTTP_201_CREATED)
    @router.post("", status_code=status.HTTP_201_CREATED)
    def make_bill(
        payload: StoreMakeBillRequest,
        db: Session = Depends(get_db),
        store: Store = Depends(store_dep),
    ):
        return service_cls.make_bill(db, M, store, store.user_id, payload)

    @router.get("/invoices")
    @router.get("")
    def list_bills(
        customer_id: Optional[int] = None,
        customer_type: Optional[str] = None,
        payment_status: Optional[str] = None,
        search: Optional[str] = None,
        sort_order: str = Query("desc"),
        page: int = Query(1, ge=1),
        limit: int = Query(50, ge=1, le=200),
        db: Session = Depends(get_db),
        store: Store = Depends(store_dep),
    ):
        items, total = service_cls.list_bills(
            db, M, store.id,
            customer_id=customer_id, customer_type=customer_type,
            payment_status=payment_status, search=search,
            sort_order=sort_order, page=page, limit=limit,
        )
        return {"items": items, "total": total, "page": page, "limit": limit}

    @router.get("/invoices/{bill_id}")
    @router.get("/{bill_id}")
    def get_bill(
        bill_id: int,
        db: Session = Depends(get_db),
        store: Store = Depends(store_dep),
    ):
        return service_cls.get_bill_detail(db, M, store.id, bill_id)

    @router.get("/invoices/{bill_id}/pdf")
    @router.get("/{bill_id}/pdf")
    def get_bill_pdf(
        bill_id: int,
        db: Session = Depends(get_db),
        store: Store = Depends(store_dep),
    ):
        pdf_bytes = service_cls.generate_bill_pdf(db, M, store, bill_id)
        return Response(
            content=pdf_bytes,
            media_type="application/pdf",
            headers={"Content-Disposition": f"attachment; filename={M.store_key}_bill_{bill_id}.pdf"},
        )

    @router.delete("/{bill_id}")
    def delete_bill(
        bill_id: int,
        db: Session = Depends(get_db),
        store: Store = Depends(store_dep),
    ):
        return service_cls.delete_bill(db, M, store.id, bill_id)

    return router


def build_setting_router(M: StoreModelsBundle, service_cls=StoreModuleService) -> APIRouter:
    router = APIRouter(prefix="/setting", tags=[f"{M.store_key.capitalize()} Setting"])
    store_dep = require_store_type(M.store_key)

    @router.get("")
    def get_settings(db: Session = Depends(get_db), store: Store = Depends(store_dep)):
        return service_cls.get_or_create_settings(db, M, store)

    @router.put("")
    def update_settings(
        payload: StoreSettingUpdate,
        db: Session = Depends(get_db),
        store: Store = Depends(store_dep),
    ):
        return service_cls.update_settings(db, M, store, payload)

    @router.get("/prefixes")
    def get_prefixes(db: Session = Depends(get_db), store: Store = Depends(store_dep)):
        return {"prefixes": service_cls.get_or_create_prefixes(db, M, store.id)}

    @router.put("/prefixes")
    def update_prefixes(
        payload: StorePrefixesUpdate,
        db: Session = Depends(get_db),
        store: Store = Depends(store_dep),
    ):
        return {"prefixes": service_cls.update_prefixes(db, M, store.id, payload.prefixes)}

    return router


def build_report_router(M: StoreModelsBundle, service_cls=StoreModuleService) -> APIRouter:
    router = APIRouter(prefix="/report", tags=[f"{M.store_key.capitalize()} Report"])
    store_dep = require_store_type(M.store_key)

    @router.get("/sales")
    def sales_report(
        period: str = Query("daily"),
        days: int = Query(7, ge=1, le=365),
        db: Session = Depends(get_db),
        store: Store = Depends(store_dep),
    ):
        return service_cls.get_sales_report(db, M, store.id, period=period, days=days)

    @router.get("/inventory-valuation")
    def inventory_valuation(db: Session = Depends(get_db), store: Store = Depends(store_dep)):
        return service_cls.get_inventory_valuation(db, M, store.id)

    @router.get("/summary")
    def summary_report(db: Session = Depends(get_db), store: Store = Depends(store_dep)):
        return {
            "home": service_cls.get_home_overview(db, M, store),
            "inventory": service_cls.get_inventory_valuation(db, M, store.id),
            "sales_7d": service_cls.get_sales_report(db, M, store.id, period="daily", days=7),
        }

    @router.get("/comprehensive")
    def comprehensive_report(
        period: str = Query("week"),
        start_date: Optional[str] = Query(None),
        end_date: Optional[str] = Query(None),
        db: Session = Depends(get_db),
        store: Store = Depends(store_dep),
    ):
        return ComprehensiveReportService.build_report(
            db, store, period=period, start_date=start_date, end_date=end_date
        )

    @router.get("/download-pdf")
    def download_report_pdf(
        period: str = Query("week"),
        start_date: Optional[str] = Query(None),
        end_date: Optional[str] = Query(None),
        sections: Optional[str] = Query(None),
        db: Session = Depends(get_db),
        store: Store = Depends(store_dep),
    ):
        report_data = ComprehensiveReportService.build_report(
            db, store, period=period, start_date=start_date, end_date=end_date
        )
        sec_list = [s.strip() for s in sections.split(",") if s.strip()] if sections else None
        pdf_bytes = generate_comprehensive_report_pdf(report_data, selected_sections=sec_list)
        rng = report_data.get("filters") or {}
        fname = f"{M.store_key}_report_{rng.get('start_date', 'report')}_to_{rng.get('end_date', 'report')}.pdf"
        return Response(
            content=pdf_bytes,
            media_type="application/pdf",
            headers={"Content-Disposition": f'attachment; filename="{fname}"'},
        )

    return router
