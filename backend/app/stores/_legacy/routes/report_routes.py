from typing import Optional
from fastapi import APIRouter, Depends, Query, Response
from sqlalchemy.orm import Session
from app.stores._base.comprehensive_report_service import ComprehensiveReportService
from app.stores._base.report_pdf import generate_comprehensive_report_pdf
from app.stores._platform.database import get_db
from app.auth.dependencies import get_current_user, get_fast_store_context
from app.auth.user_model import User
from app.stores._legacy.schemas.report_schema import (
    DashboardSummaryResponse,
    SalesAnalyticsResponse,
    CategoryPerformanceResponse,
    InventoryValuationResponse,
    AnalyticsOverviewResponse,
)
from app.stores._legacy.services.report_service import ReportService
from app.stores._platform.store_service import StoreService

router = APIRouter(prefix="/reports", tags=["Reports"])

@router.get("/dashboard-summary", response_model=DashboardSummaryResponse)
def get_dashboard_summary(
    db: Session = Depends(get_db),
    current_user: User = Depends(get_current_user)
):
    """
    Returns store overview, sales metrics, inventory counts, profit estimates.
    Isolates data to the current authenticated merchant's store.
    """
    ctx = get_fast_store_context(db=db, current_user=current_user)
    return ReportService.get_dashboard_summary(db, ctx.store)

@router.get("/sales-analytics", response_model=SalesAnalyticsResponse)
def get_sales_analytics(
    days: int = Query(14, ge=1, le=365),
    db: Session = Depends(get_db),
    current_user: User = Depends(get_current_user)
):
    """
    Returns daily sales trends and totals for the specified period.
    """
    ctx = get_fast_store_context(db=db, current_user=current_user)
    return ReportService.get_sales_analytics(db, ctx.store, days=days)

@router.get("/category-performance", response_model=CategoryPerformanceResponse)
def get_category_performance(
    db: Session = Depends(get_db),
    current_user: User = Depends(get_current_user)
):
    """
    Returns sales volume and revenue broken down by product categories.
    """
    ctx = get_fast_store_context(db=db, current_user=current_user)
    return ReportService.get_category_performance(db, ctx.store)

@router.get("/inventory-valuation", response_model=InventoryValuationResponse)
def get_inventory_valuation(
    db: Session = Depends(get_db),
    current_user: User = Depends(get_current_user)
):
    """
    Returns total inventory cost, retail valuation, and potential profit margins.
    """
    ctx = get_fast_store_context(db=db, current_user=current_user)
    return ReportService.get_inventory_valuation(db, ctx.store)

@router.get("/analytics-overview", response_model=AnalyticsOverviewResponse)
def get_analytics_overview(
    db: Session = Depends(get_db),
    current_user: User = Depends(get_current_user)
):
    """
    Returns high-fidelity live dashboard analytics overview:
    KPI stat cards, weekly combo chart metrics, category sales distribution,
    recent activities, and low stock inventory alerts.
    """
    ctx = get_fast_store_context(db=db, current_user=current_user)
    return ReportService.get_analytics_overview(db, ctx.store, user=current_user)


@router.get("/comprehensive")
def get_comprehensive_report(
    period: str = Query("week"),
    start_date: Optional[str] = Query(None),
    end_date: Optional[str] = Query(None),
    db: Session = Depends(get_db),
    current_user: User = Depends(get_current_user),
):
    """Returns deduplicated date-filtered summary cards and detailed report sections."""
    ctx = get_fast_store_context(db=db, current_user=current_user)
    return ComprehensiveReportService.build_report(
        db, ctx.store, period=period, start_date=start_date, end_date=end_date
    )


@router.get("/download-pdf")
def download_comprehensive_report_pdf(
    period: str = Query("week"),
    start_date: Optional[str] = Query(None),
    end_date: Optional[str] = Query(None),
    sections: Optional[str] = Query(None),
    db: Session = Depends(get_db),
    current_user: User = Depends(get_current_user),
):
    """Generates and returns formatted multi-section PDF report for the selected range."""
    ctx = get_fast_store_context(db=db, current_user=current_user)
    report_data = ComprehensiveReportService.build_report(
        db, ctx.store, period=period, start_date=start_date, end_date=end_date
    )
    sec_list = [s.strip() for s in sections.split(",") if s.strip()] if sections else None
    pdf_bytes = generate_comprehensive_report_pdf(report_data, selected_sections=sec_list)
    rng = report_data.get("filters") or {}
    fname = f"tulsi_mart_report_{rng.get('start_date', 'report')}_to_{rng.get('end_date', 'report')}.pdf"
    return Response(
        content=pdf_bytes,
        media_type="application/pdf",
        headers={"Content-Disposition": f'attachment; filename="{fname}"'},
    )


