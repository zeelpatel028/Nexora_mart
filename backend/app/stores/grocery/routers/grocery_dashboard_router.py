"""
Grocery Store Owner Dashboard Metrics & Reports Router.
"""
from typing import Optional
from fastapi import APIRouter, Depends, Query, Response
from sqlalchemy.orm import Session
from app.stores._base.comprehensive_report_service import ComprehensiveReportService
from app.stores._base.report_pdf import generate_comprehensive_report_pdf
from app.stores._platform.store_model import Store
from ..dependencies import get_db, get_current_store
from ..services.grocery_dashboard_service import GroceryDashboardService

router = APIRouter(prefix="/dashboard", tags=["Grocery Dashboard"])


@router.get("/overview")
def get_dashboard_overview(
    db: Session = Depends(get_db),
    store: Store = Depends(get_current_store),
):
    return GroceryDashboardService.get_overview(db, store.id)


@router.get("/reports/sales")
def get_sales_report(
    period: str = Query("daily", description="daily | weekly | monthly | yearly"),
    days: int = Query(7, ge=1, le=365),
    db: Session = Depends(get_db),
    store: Store = Depends(get_current_store),
):
    return GroceryDashboardService.get_sales_report(db, store.id, period, days)


@router.post("/seed-demo")
def trigger_grocery_demo_seed(
    db: Session = Depends(get_db),
    store: Store = Depends(get_current_store),
):
    """Demo data seeding is disabled; returns non-seeded status safely."""
    return {
        "seeded": False,
        "reason": "demo_seed_disabled",
        "message": "Demo data seeding is disabled.",
    }


@router.get("/reports/valuation")
def get_inventory_valuation(
    db: Session = Depends(get_db),
    store: Store = Depends(get_current_store),
):
    return GroceryDashboardService.get_inventory_valuation(db, store.id)


@router.get("/reports/comprehensive")
def get_grocery_comprehensive_report(
    period: str = Query("week", description="day | week | month | year | custom"),
    start_date: Optional[str] = Query(None, description="YYYY-MM-DD"),
    end_date: Optional[str] = Query(None, description="YYYY-MM-DD"),
    db: Session = Depends(get_db),
    store: Store = Depends(get_current_store),
):
    return ComprehensiveReportService.build_report(
        db, store, period=period, start_date=start_date, end_date=end_date
    )


@router.get("/reports/download-pdf")
def download_grocery_comprehensive_pdf(
    period: str = Query("week"),
    start_date: Optional[str] = Query(None),
    end_date: Optional[str] = Query(None),
    sections: Optional[str] = Query(None),
    db: Session = Depends(get_db),
    store: Store = Depends(get_current_store),
):
    report_data = ComprehensiveReportService.build_report(
        db, store, period=period, start_date=start_date, end_date=end_date
    )
    sec_list = [s.strip() for s in sections.split(",") if s.strip()] if sections else None
    pdf_bytes = generate_comprehensive_report_pdf(report_data, selected_sections=sec_list)
    rng = report_data.get("filters") or {}
    fname = f"tulsi_mart_report_{rng.get('start_date', 'report')}.pdf"
    return Response(
        content=pdf_bytes,
        media_type="application/pdf",
        headers={"Content-Disposition": f'attachment; filename="{fname}"'},
    )
