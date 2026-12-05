from typing import List
from sqlalchemy.orm import Session
from ..core.grocery_config import DEFAULT_GST_RATES, DEFAULT_UNITS
from ..models.grocery_lookup_model import GroceryGSTRate, GroceryUnit
from ..core.grocery_cache import (
    get_cached_gst_rates,
    set_cached_gst_rates,
    get_cached_units,
    set_cached_units,
)


class GroceryLookupService:
    @staticmethod
    def get_gst_rates(db: Session) -> List[dict]:
        cached = get_cached_gst_rates()
        if cached is not None:
            return cached

        rows = db.query(GroceryGSTRate).order_by(GroceryGSTRate.rate.asc()).all()
        if not rows:
            for r in DEFAULT_GST_RATES:
                db.add(GroceryGSTRate(rate=r))
            db.commit()
            rows = db.query(GroceryGSTRate).order_by(GroceryGSTRate.rate.asc()).all()

        res = [{"id": r.id, "rate": float(r.rate)} for r in rows]
        set_cached_gst_rates(res)
        return res

    @staticmethod
    def get_units(db: Session) -> List[dict]:
        cached = get_cached_units()
        if cached is not None:
            return cached

        rows = db.query(GroceryUnit).order_by(GroceryUnit.name.asc()).all()
        if not rows:
            for name, short in DEFAULT_UNITS:
                db.add(GroceryUnit(name=name, short_name=short))
            db.commit()
            rows = db.query(GroceryUnit).order_by(GroceryUnit.name.asc()).all()

        res = [{"id": r.id, "name": r.name, "short_name": r.short_name, "symbol": r.short_name} for r in rows]
        set_cached_units(res)
        return res
