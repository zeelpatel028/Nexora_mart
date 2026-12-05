"""
Grocery Store Owner Dashboard Metrics & Reports Router.
"""
from fastapi import APIRouter, Depends, Query
from sqlalchemy.orm import Session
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
