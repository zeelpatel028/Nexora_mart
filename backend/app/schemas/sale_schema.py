from typing import List, Optional, Union
from pydantic import BaseModel, Field
import datetime

class SaleItemCreate(BaseModel):
    product_id: Union[str, int]
    variant_id: Optional[int] = None
    batch_number: Optional[str] = None
    quantity: float = Field(..., gt=0)
    unit_price: float = Field(..., ge=0)
    discount: float = 0.0

class SaleItemResponse(BaseModel):
    id: int
    product_id: Union[str, int]
    product_name: str
    variant_id: Optional[int] = None
    variant_name: Optional[str] = None
    batch_number: Optional[str] = None
    quantity: float
    unit_price: float
    discount: float
    total_price: float

    class Config:
        from_attributes = True

class SaleCreate(BaseModel):
    customer_id: Optional[int] = None
    customer_name: Optional[str] = None
    customer_phone: Optional[str] = None
    invoice_number: Optional[str] = None  # Auto-generated if omitted
    tax_amount: float = 0.0
    discount_amount: float = 0.0
    paid_amount: Optional[float] = None
    payment_method: str = "CASH"  # 'CASH', 'UPI', 'CARD', 'KHATA'
    idempotency_key: Optional[str] = None
    notes: Optional[str] = None
    items: List[SaleItemCreate]

class SaleResponse(BaseModel):
    id: int
    store_id: int
    customer_id: Optional[int] = None
    customer_name: Optional[str] = None
    customer_phone: Optional[str] = None
    invoice_number: str
    sale_date: Optional[datetime.datetime] = None
    invoice_date: Optional[datetime.datetime] = None
    created_at: Optional[datetime.datetime] = None
    subtotal: float
    tax_amount: float
    discount_amount: float
    total_amount: float
    paid_amount: float
    balance_amount: float = 0.0
    payment_status: str
    payment_method: str
    notes: Optional[str] = None
    items_count: int = 0

    class Config:
        from_attributes = True

class SaleDetailResponse(SaleResponse):
    items: List[SaleItemResponse] = []

