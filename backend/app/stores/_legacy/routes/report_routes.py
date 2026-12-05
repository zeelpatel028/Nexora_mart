from fastapi import APIRouter, Depends, Query
from sqlalchemy.orm import Session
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


