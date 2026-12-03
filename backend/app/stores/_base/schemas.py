from typing import Any, Dict, List, Optional
from pydantic import BaseModel, Field


class StoreCustomerCreate(BaseModel):
    name: str = Field(..., min_length=1, max_length=255)
    phone: Optional[str] = Field("", max_length=50)
    email: Optional[str] = Field(None, max_length=255)
    address: Optional[str] = None
    gst_number: Optional[str] = Field(None, max_length=50)
    credit_limit: Optional[float] = Field(None, ge=0)


class StoreCustomerUpdate(BaseModel):
    name: Optional[str] = Field(None, min_length=1, max_length=255)
    phone: Optional[str] = Field(None, min_length=5, max_length=50)
    email: Optional[str] = Field(None, max_length=255)
    address: Optional[str] = None
    gst_number: Optional[str] = Field(None, max_length=50)
    is_active: Optional[bool] = None


class StoreCustomerPaymentPayload(BaseModel):
    amount: float = Field(..., gt=0)
    payment_method: str = Field(default="CASH", max_length=50)
    notes: Optional[str] = None


class StoreSupplierCreate(BaseModel):
    store_name: Optional[str] = Field(None, max_length=255)
    seller_name: Optional[str] = Field(None, max_length=255)
    name: Optional[str] = Field(None, max_length=255)
    company_name: Optional[str] = Field(None, max_length=255)
    phone: Optional[str] = Field("", max_length=50)
    email: Optional[str] = Field(None, max_length=255)
    address: Optional[str] = None
    gst_number: Optional[str] = Field(None, max_length=50)
    bank_name: Optional[str] = Field(None, max_length=100)
    account_holder: Optional[str] = Field(None, max_length=100)
    account_number: Optional[str] = Field(None, max_length=100)
    ifsc: Optional[str] = Field(None, max_length=50)
    upi_id: Optional[str] = Field(None, max_length=100)


class StoreSupplierUpdate(BaseModel):
    store_name: Optional[str] = Field(None, max_length=255)
    seller_name: Optional[str] = Field(None, max_length=255)
    phone: Optional[str] = Field(None, min_length=5, max_length=50)
    email: Optional[str] = Field(None, max_length=255)
    address: Optional[str] = None
    gst_number: Optional[str] = Field(None, max_length=50)
    bank_name: Optional[str] = Field(None, max_length=100)
    account_holder: Optional[str] = Field(None, max_length=100)
    account_number: Optional[str] = Field(None, max_length=100)
    ifsc: Optional[str] = Field(None, max_length=50)
    upi_id: Optional[str] = Field(None, max_length=100)
    is_active: Optional[bool] = None


class StorePurchaseOrderCreate(BaseModel):
    supplier_id: int
    product_id: str
    qty: float = Field(..., gt=0)
    unit: str = Field(default="Piece", max_length=50)
    purchase_price: float = Field(..., ge=0)
    expected_delivery_date: Optional[str] = None


class StorePurchaseOrderReceive(BaseModel):
    expiry_date: Optional[str] = None
    batch_number: Optional[str] = None


class StorePurchaseOrderPayment(BaseModel):
    payment_method: str = Field(default="CASH", max_length=50)
    amount: Optional[float] = None
    notes: Optional[str] = None


class StoreProductCreate(BaseModel):
    name: Optional[str] = Field(None, min_length=1, max_length=255)
    product_name: Optional[str] = Field(None, min_length=1, max_length=255)
    category: Optional[str] = Field(None, max_length=120)
    brand: Optional[str] = Field(None, max_length=120)
    sku: Optional[str] = Field(None, max_length=120)
    barcode: Optional[str] = Field(None, max_length=120)
    supplier_id: Optional[int] = None
    purchase_price_with_tax: float = Field(default=0.0, ge=0)
    purchase_gst_rate: float = Field(default=0.0, ge=0, le=100)
    purchase_unit: str = Field(default="Piece", max_length=50)
    selling_price_with_tax: float = Field(default=0.0, ge=0)
    selling_unit: str = Field(default="Piece", max_length=50)
    selling_gst_rate: float = Field(default=0.0, ge=0, le=100)
    available_stock: float = Field(default=0.0, ge=0)
    low_stock_enabled: bool = False
    low_stock_qty: float = Field(default=5.0, ge=0)
    expiry_alert_enabled: bool = False
    attributes: Optional[Dict[str, Any]] = None


class StoreProductUpdate(BaseModel):
    name: Optional[str] = Field(None, min_length=1, max_length=255)
    category: Optional[str] = Field(None, max_length=120)
    brand: Optional[str] = Field(None, max_length=120)
    sku: Optional[str] = Field(None, max_length=120)
    barcode: Optional[str] = Field(None, max_length=120)
    supplier_id: Optional[int] = None
    purchase_price_with_tax: Optional[float] = Field(None, ge=0)
    purchase_gst_rate: Optional[float] = Field(None, ge=0, le=100)
    purchase_unit: Optional[str] = Field(None, max_length=50)
    selling_price_with_tax: Optional[float] = Field(None, ge=0)
    selling_unit: Optional[str] = Field(None, max_length=50)
    selling_gst_rate: Optional[float] = Field(None, ge=0, le=100)
    available_stock: Optional[float] = Field(None, ge=0)
    low_stock_enabled: Optional[bool] = None
    low_stock_qty: Optional[float] = Field(None, ge=0)
    expiry_alert_enabled: Optional[bool] = None
    attributes: Optional[Dict[str, Any]] = None
    is_active: Optional[bool] = None


class StoreStockAdjustPayload(BaseModel):
    change_qty: float
    reason: str = "Manual Stock Audit"


class StoreBillItemInput(BaseModel):
    product_id: str
    product_name: str
    price_with_tax: float = Field(..., ge=0)
    gst_rate: float = Field(default=0.0, ge=0, le=100)
    unit: str = Field(default="Piece", max_length=50)
    qty: float = Field(..., gt=0)


class StoreMakeBillRequest(BaseModel):
    customer_type: str = Field(default="walk_in")  # walk_in | khata
    customer_id: Optional[int] = None
    walk_in_name: Optional[str] = None
    walk_in_phone: Optional[str] = None
    walk_in_address: Optional[str] = None
    discount_amount: float = Field(default=0.0, ge=0)
    paid_amount: Optional[float] = Field(default=None, ge=0)
    payment_method: str = Field(default="CASH", max_length=50)
    idempotency_key: Optional[str] = Field(default=None, max_length=120)
    template_id: str = Field(default="modern_orange", max_length=50)
    items: List[StoreBillItemInput] = Field(..., min_length=1)


class StoreSettingUpdate(BaseModel):
    theme: Optional[str] = Field(None, max_length=50)
    language: Optional[str] = Field(None, max_length=20)
    currency_code: Optional[str] = Field(None, max_length=10)
    currency_symbol: Optional[str] = Field(None, max_length=10)
    bill_template_id: Optional[str] = Field(None, max_length=50)
    bill_sound_enabled: Optional[bool] = None
    bill_sound_id: Optional[str] = Field(None, max_length=50)


class StorePrefixesUpdate(BaseModel):
    prefixes: Dict[str, str]


class StoreExpenseCreate(BaseModel):
    category: str = Field(..., min_length=1, max_length=120)
    amount: float = Field(..., gt=0)
    payment_method: str = Field(default="CASH", max_length=50)
    description: Optional[str] = None
