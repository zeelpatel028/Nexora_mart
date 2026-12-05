import datetime
import re
from typing import Any, List, Tuple
from fastapi.responses import JSONResponse
from pydantic import BaseModel


class PaginatedResponse(BaseModel):
    items: List[Any]
    total: int
    page: int
    limit: int
    total_pages: int
    has_next: bool
    has_prev: bool


def utc_now() -> datetime.datetime:
    return datetime.datetime.now(datetime.timezone.utc)


def paginate(items: List[Any], total: int, page: int = 1, limit: int = 50) -> dict:
    total_pages = max(1, (total + limit - 1) // limit) if limit > 0 else 1
    return {
        "items": items,
        "total": total,
        "page": page,
        "limit": limit,
        "total_pages": total_pages,
        "has_next": page < total_pages,
        "has_prev": page > 1,
    }


def validate_phone(phone: str) -> bool:
    """Validate 8 to 16 digit phone numbers."""
    if not phone:
        return True
    cleaned = re.sub(r"[^\d+]", "", phone)
    return 8 <= len(cleaned) <= 16


def validate_gst(gst: str) -> bool:
    """Validate standard 15-character Indian GST format."""
    if not gst:
        return True
    pattern = r"^[0-9]{2}[A-Z]{5}[0-9]{4}[A-Z]{1}[1-9A-Z]{1}Z[0-9A-Z]{1}$"
    return bool(re.match(pattern, gst.strip().upper()))


def success_response(data: Any = None, message: str = "Success", status_code: int = 200) -> dict:
    return {
        "success": True,
        "message": message,
        "data": data,
    }


def error_response(detail: str = "An error occurred", status_code: int = 400) -> JSONResponse:
    return JSONResponse(
        status_code=status_code,
        content={
            "success": False,
            "message": detail,
            "detail": detail,
        },
    )


def compute_gst_breakdown(price_with_tax: float, gst_rate: float, qty: float = 1.0) -> Tuple[float, float, float]:
    """
    Compute (base_price_per_unit, tax_amount_total, line_total) from inclusive selling price.
    """
    p = float(price_with_tax or 0.0)
    rate = float(gst_rate or 0.0)
    q = float(qty or 0.0)
    base_unit = round(p / (1.0 + rate / 100.0), 4) if rate > 0 else round(p, 4)
    line_total = round(p * q, 2)
    base_total = round(base_unit * q, 2)
    tax_total = round(max(0.0, line_total - base_total), 2)
    return round(base_unit, 2), tax_total, line_total
