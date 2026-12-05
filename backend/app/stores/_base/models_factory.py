"""
Declarative store model bundle descriptor and concrete table builders.
Each store creates its own SQLAlchemy models with exact `<store>_*` table names,
foreign keys, and composite performance indexes.
"""
from dataclasses import dataclass
import datetime
import uuid
from typing import Type, Any
from sqlalchemy import (
    Boolean,
    Column,
    DateTime,
    Float,
    ForeignKey,
    Index,
    Integer,
    JSON,
    String,
    Text,
    UniqueConstraint,
)
from app.stores._platform.database import Base


@dataclass
class StoreModelsBundle:
    store_key: str
    Customer: Type[Any]
    Supplier: Type[Any]
    Product: Type[Any]
    ProductBatch: Type[Any]
    PurchaseOrder: Type[Any]
    Bill: Type[Any]
    BillItem: Type[Any]
    Setting: Type[Any]
    Prefix: Type[Any]
    IdCounter: Type[Any]
    Expense: Type[Any]


def make_customer_model(store_key: str):
    tbl = f"{store_key}_customer"
    cls_name = f"{store_key.capitalize()}StoreCustomer"
    return type(
        cls_name,
        (Base,),
        {
            "__tablename__": tbl,
            "__table_args__": (
                Index(f"ix_{tbl}_store_code", "store_id", "customer_code"),
                Index(f"ix_{tbl}_store_name", "store_id", "name"),
                {"extend_existing": True},
            ),
            "id": Column(Integer, primary_key=True, autoincrement=True, index=True),
            "store_id": Column(Integer, ForeignKey("stores.id", ondelete="CASCADE"), nullable=False, index=True),
            "user_id": Column(Integer, ForeignKey("users.id", ondelete="SET NULL"), nullable=True, index=True),
            "customer_code": Column(String(100), nullable=False, index=True),
            "name": Column(String(255), nullable=False, index=True),
            "phone": Column(String(50), nullable=False),
            "email": Column(String(255), nullable=True),
            "address": Column(Text, nullable=True),
            "gst_number": Column(String(50), nullable=True),
            "is_active": Column(Boolean, default=True, nullable=False),
            "created_at": Column(DateTime, default=lambda: datetime.datetime.now(datetime.timezone.utc), nullable=False),
            "updated_at": Column(
                DateTime,
                default=lambda: datetime.datetime.now(datetime.timezone.utc),
                onupdate=lambda: datetime.datetime.now(datetime.timezone.utc),
                nullable=False,
            ),
            "is_deleted": Column(Boolean, default=False, nullable=False),
        },
    )


def make_supplier_model(store_key: str):
    tbl = f"{store_key}_supplier"
    cls_name = f"{store_key.capitalize()}StoreSupplier"
    return type(
        cls_name,
        (Base,),
        {
            "__tablename__": tbl,
            "__table_args__": (
                Index(f"ix_{tbl}_store_code", "store_id", "supplier_code"),
                Index(f"ix_{tbl}_store_name", "store_id", "store_name"),
                {"extend_existing": True},
            ),
            "id": Column(Integer, primary_key=True, autoincrement=True, index=True),
            "store_id": Column(Integer, ForeignKey("stores.id", ondelete="CASCADE"), nullable=False, index=True),
            "user_id": Column(Integer, ForeignKey("users.id", ondelete="SET NULL"), nullable=True, index=True),
            "supplier_code": Column(String(100), nullable=False, index=True),
            "store_name": Column(String(255), nullable=False),
            "seller_name": Column(String(255), nullable=False),
            "phone": Column(String(50), nullable=False),
            "email": Column(String(255), nullable=True),
            "address": Column(Text, nullable=True),
            "gst_number": Column(String(50), nullable=True),
            "bank_name": Column(String(100), nullable=True),
            "account_holder": Column(String(100), nullable=True),
            "account_number": Column(String(100), nullable=True),
            "ifsc": Column(String(50), nullable=True),
            "upi_id": Column(String(100), nullable=True),
            "is_active": Column(Boolean, default=True, nullable=False),
            "created_at": Column(DateTime, default=lambda: datetime.datetime.now(datetime.timezone.utc), nullable=False),
            "updated_at": Column(
                DateTime,
                default=lambda: datetime.datetime.now(datetime.timezone.utc),
                onupdate=lambda: datetime.datetime.now(datetime.timezone.utc),
                nullable=False,
            ),
            "is_deleted": Column(Boolean, default=False, nullable=False),
        },
    )


def make_product_model(store_key: str):
    tbl = f"{store_key}_product"
    supp_tbl = f"{store_key}_supplier"
    cls_name = f"{store_key.capitalize()}StoreProduct"
    return type(
        cls_name,
        (Base,),
        {
            "__tablename__": tbl,
            "__table_args__": (
                Index(f"ix_{tbl}_store_name", "store_id", "name"),
                Index(f"ix_{tbl}_store_code", "store_id", "product_code"),
                Index(f"ix_{tbl}_store_supp", "store_id", "supplier_id"),
                {"extend_existing": True},
            ),
            "id": Column(String(36), primary_key=True, default=lambda: str(uuid.uuid4()), index=True),
            "store_id": Column(Integer, ForeignKey("stores.id", ondelete="CASCADE"), nullable=False, index=True),
            "user_id": Column(Integer, ForeignKey("users.id", ondelete="SET NULL"), nullable=True, index=True),
            "product_code": Column(String(100), nullable=False, index=True),
            "name": Column(String(255), nullable=False, index=True),
            "product_name": Column(String(255), nullable=True),
            "category": Column(String(120), nullable=True, index=True),
            "brand": Column(String(120), nullable=True),
            "sku": Column(String(120), nullable=True),
            "barcode": Column(String(120), nullable=True),
            "supplier_id": Column(Integer, ForeignKey(f"{supp_tbl}.id", ondelete="SET NULL"), nullable=True, index=True),
            "purchase_price_with_tax": Column(Float, default=0.0, nullable=False),
            "purchase_gst_rate": Column(Float, default=0.0, nullable=False),
            "purchase_unit": Column(String(50), default="Piece", nullable=False),
            "selling_price_with_tax": Column(Float, default=0.0, nullable=False),
            "selling_unit": Column(String(50), default="Piece", nullable=False),
            "selling_gst_rate": Column(Float, default=0.0, nullable=False),
            "available_stock": Column(Float, default=0.0, nullable=False),
            "low_stock_enabled": Column(Boolean, default=False, nullable=False),
            "low_stock_qty": Column(Float, default=5.0, nullable=False),
            "expiry_alert_enabled": Column(Boolean, default=False, nullable=False),
            "attributes": Column(JSON, nullable=True),
            "is_active": Column(Boolean, default=True, nullable=False),
            "created_at": Column(DateTime, default=lambda: datetime.datetime.now(datetime.timezone.utc), nullable=False),
            "updated_at": Column(
                DateTime,
                default=lambda: datetime.datetime.now(datetime.timezone.utc),
                onupdate=lambda: datetime.datetime.now(datetime.timezone.utc),
                nullable=False,
            ),
            "is_deleted": Column(Boolean, default=False, nullable=False),
        },
    )


def make_product_batch_model(store_key: str):
    tbl = f"{store_key}_product_batch"
    prod_tbl = f"{store_key}_product"
    cls_name = f"{store_key.capitalize()}StoreProductBatch"
    return type(
        cls_name,
        (Base,),
        {
            "__tablename__": tbl,
            "__table_args__": (
                Index(f"ix_{tbl}_store_prod", "store_id", "product_id"),
                {"extend_existing": True},
            ),
            "id": Column(Integer, primary_key=True, autoincrement=True, index=True),
            "store_id": Column(Integer, ForeignKey("stores.id", ondelete="CASCADE"), nullable=False, index=True),
            "user_id": Column(Integer, ForeignKey("users.id", ondelete="SET NULL"), nullable=True, index=True),
            "product_id": Column(String(36), ForeignKey(f"{prod_tbl}.id", ondelete="CASCADE"), nullable=False, index=True),
            "purchase_order_id": Column(Integer, nullable=True, index=True),
            "batch_number": Column(String(100), nullable=True),
            "qty": Column(Float, nullable=False),
            "remaining_qty": Column(Float, nullable=False),
            "expiry_date": Column(DateTime, nullable=True, index=True),
            "received_at": Column(DateTime, default=lambda: datetime.datetime.now(datetime.timezone.utc), nullable=False),
            "created_at": Column(DateTime, default=lambda: datetime.datetime.now(datetime.timezone.utc), nullable=False),
            "is_deleted": Column(Boolean, default=False, nullable=False),
        },
    )


def make_purchase_order_model(store_key: str):
    tbl = f"{store_key}_purchase_order"
    supp_tbl = f"{store_key}_supplier"
    prod_tbl = f"{store_key}_product"
    cls_name = f"{store_key.capitalize()}StorePurchaseOrder"
    return type(
        cls_name,
        (Base,),
        {
            "__tablename__": tbl,
            "__table_args__": (
                Index(f"ix_{tbl}_store_code", "store_id", "order_code"),
                Index(f"ix_{tbl}_store_supp", "store_id", "supplier_id"),
                {"extend_existing": True},
            ),
            "id": Column(Integer, primary_key=True, autoincrement=True, index=True),
            "store_id": Column(Integer, ForeignKey("stores.id", ondelete="CASCADE"), nullable=False, index=True),
            "user_id": Column(Integer, ForeignKey("users.id", ondelete="SET NULL"), nullable=True, index=True),
            "order_code": Column(String(100), nullable=False, index=True),
            "order_number": Column(String(100), nullable=True),
            "supplier_id": Column(Integer, ForeignKey(f"{supp_tbl}.id", ondelete="SET NULL"), nullable=True, index=True),
            "product_id": Column(String(36), ForeignKey(f"{prod_tbl}.id", ondelete="SET NULL"), nullable=True, index=True),
            "qty": Column(Float, nullable=False),
            "unit": Column(String(50), default="Piece", nullable=False),
            "purchase_price": Column(Float, nullable=False),
            "total_amount": Column(Float, nullable=False),
            "paid_amount": Column(Float, default=0.0, nullable=True),
            "expected_delivery_date": Column(DateTime, nullable=True),
            "status": Column(String(50), default="placed", nullable=False),
            "received_at": Column(DateTime, nullable=True),
            "expiry_date": Column(DateTime, nullable=True),
            "payment_status": Column(String(50), default="pending", nullable=False),
            "paid_at": Column(DateTime, nullable=True),
            "created_at": Column(DateTime, default=lambda: datetime.datetime.now(datetime.timezone.utc), nullable=False),
            "updated_at": Column(
                DateTime,
                default=lambda: datetime.datetime.now(datetime.timezone.utc),
                onupdate=lambda: datetime.datetime.now(datetime.timezone.utc),
                nullable=False,
            ),
            "is_deleted": Column(Boolean, default=False, nullable=False),
        },
    )


def make_bill_model(store_key: str):
    tbl = f"{store_key}_bill"
    cust_tbl = f"{store_key}_customer"
    cls_name = f"{store_key.capitalize()}StoreBill"
    return type(
        cls_name,
        (Base,),
        {
            "__tablename__": tbl,
            "__table_args__": (
                Index(f"ix_{tbl}_store_cust_pay", "store_id", "customer_id", "payment_status"),
                Index(f"ix_{tbl}_store_created", "store_id", "created_at"),
                Index(f"ix_{tbl}_store_inv_code", "store_id", "invoice_code"),
                {"extend_existing": True},
            ),
            "id": Column(Integer, primary_key=True, autoincrement=True, index=True),
            "store_id": Column(Integer, ForeignKey("stores.id", ondelete="CASCADE"), nullable=False, index=True),
            "user_id": Column(Integer, ForeignKey("users.id", ondelete="SET NULL"), nullable=True, index=True),
            "invoice_code": Column(String(100), nullable=False, index=True),
            "customer_type": Column(String(50), nullable=False, default="walk_in"),
            "customer_id": Column(Integer, ForeignKey(f"{cust_tbl}.id", ondelete="SET NULL"), nullable=True, index=True),
            "walk_in_name": Column(String(255), nullable=True),
            "walk_in_phone": Column(String(50), nullable=True),
            "walk_in_address": Column(Text, nullable=True),
            "subtotal": Column(Float, default=0.0, nullable=False),
            "total_tax": Column(Float, default=0.0, nullable=False),
            "discount_amount": Column(Float, default=0.0, nullable=False),
            "grand_total": Column(Float, default=0.0, nullable=False),
            "paid_amount": Column(Float, default=0.0, nullable=False),
            "payment_method": Column(String(50), default="CASH", nullable=False),
            "idempotency_key": Column(String(120), nullable=True, index=True),
            "payment_status": Column(String(50), default="unpaid", nullable=False),
            "paid_at": Column(DateTime, nullable=True),
            "template_id": Column(String(50), default="modern_orange", nullable=False),
            "created_by": Column(Integer, nullable=True),
            "created_at": Column(DateTime, default=lambda: datetime.datetime.now(datetime.timezone.utc), nullable=False),
            "updated_at": Column(
                DateTime,
                default=lambda: datetime.datetime.now(datetime.timezone.utc),
                onupdate=lambda: datetime.datetime.now(datetime.timezone.utc),
                nullable=False,
            ),
            "is_deleted": Column(Boolean, default=False, nullable=False),
        },
    )


def make_bill_item_model(store_key: str):
    tbl = f"{store_key}_bill_item"
    bill_tbl = f"{store_key}_bill"
    prod_tbl = f"{store_key}_product"
    cls_name = f"{store_key.capitalize()}StoreBillItem"
    return type(
        cls_name,
        (Base,),
        {
            "__tablename__": tbl,
            "__table_args__": (
                Index(f"ix_{tbl}_store_bill", "store_id", "bill_id"),
                {"extend_existing": True},
            ),
            "id": Column(Integer, primary_key=True, autoincrement=True, index=True),
            "bill_id": Column(Integer, ForeignKey(f"{bill_tbl}.id", ondelete="CASCADE"), nullable=False, index=True),
            "store_id": Column(Integer, ForeignKey("stores.id", ondelete="CASCADE"), nullable=False, index=True),
            "product_id": Column(String(36), ForeignKey(f"{prod_tbl}.id", ondelete="SET NULL"), nullable=True, index=True),
            "product_name": Column(String(255), nullable=False),
            "price_with_tax": Column(Float, nullable=False),
            "base_price": Column(Float, nullable=False),
            "gst_rate": Column(Float, default=0.0, nullable=False),
            "tax_amount": Column(Float, default=0.0, nullable=False),
            "unit": Column(String(50), default="Piece", nullable=False),
            "qty": Column(Float, default=1.0, nullable=False),
            "line_total": Column(Float, nullable=False),
            "created_at": Column(DateTime, default=lambda: datetime.datetime.now(datetime.timezone.utc), nullable=False),
        },
    )


def make_setting_model(store_key: str):
    tbl = f"{store_key}_setting"
    cls_name = f"{store_key.capitalize()}StoreSetting"
    return type(
        cls_name,
        (Base,),
        {
            "__tablename__": tbl,
            "__table_args__": {"extend_existing": True},
            "id": Column(Integer, primary_key=True, autoincrement=True, index=True),
            "store_id": Column(Integer, ForeignKey("stores.id", ondelete="CASCADE"), unique=True, nullable=False, index=True),
            "user_id": Column(Integer, ForeignKey("users.id", ondelete="SET NULL"), nullable=True, index=True),
            "theme": Column(String(50), default="system", nullable=False),
            "language": Column(String(20), default="en", nullable=False),
            "currency_code": Column(String(10), default="INR", nullable=False),
            "currency_symbol": Column(String(10), default="₹", nullable=False),
            "bill_template_id": Column(String(50), default="modern_orange", nullable=False),
            "bill_sound_enabled": Column(Boolean, default=True, nullable=False),
            "bill_sound_id": Column(String(50), default="sound_gpay", nullable=False),
            "created_at": Column(DateTime, default=lambda: datetime.datetime.now(datetime.timezone.utc), nullable=False),
            "updated_at": Column(
                DateTime,
                default=lambda: datetime.datetime.now(datetime.timezone.utc),
                onupdate=lambda: datetime.datetime.now(datetime.timezone.utc),
                nullable=False,
            ),
        },
    )


def make_prefix_model(store_key: str):
    tbl = f"{store_key}_prefix"
    cls_name = f"{store_key.capitalize()}StorePrefix"
    return type(
        cls_name,
        (Base,),
        {
            "__tablename__": tbl,
            "__table_args__": (
                UniqueConstraint("store_id", "key", name=f"uq_{tbl}_store_key"),
                {"extend_existing": True},
            ),
            "id": Column(Integer, primary_key=True, autoincrement=True, index=True),
            "store_id": Column(Integer, ForeignKey("stores.id", ondelete="CASCADE"), nullable=False, index=True),
            "user_id": Column(Integer, ForeignKey("users.id", ondelete="SET NULL"), nullable=True, index=True),
            "key": Column(String(50), nullable=False, index=True),
            "prefix_value": Column(String(20), nullable=False),
            "created_at": Column(DateTime, default=lambda: datetime.datetime.now(datetime.timezone.utc), nullable=False),
            "updated_at": Column(
                DateTime,
                default=lambda: datetime.datetime.now(datetime.timezone.utc),
                onupdate=lambda: datetime.datetime.now(datetime.timezone.utc),
                nullable=False,
            ),
            "is_deleted": Column(Boolean, default=False, nullable=False),
        },
    )


def make_id_counter_model(store_key: str):
    tbl = f"{store_key}_id_counter"
    cls_name = f"{store_key.capitalize()}StoreIdCounter"
    return type(
        cls_name,
        (Base,),
        {
            "__tablename__": tbl,
            "__table_args__": (
                UniqueConstraint("store_id", "key", name=f"uq_{tbl}_store_key"),
                {"extend_existing": True},
            ),
            "id": Column(Integer, primary_key=True, autoincrement=True, index=True),
            "store_id": Column(Integer, ForeignKey("stores.id", ondelete="CASCADE"), nullable=False, index=True),
            "key": Column(String(50), nullable=False, index=True),
            "last_number": Column(Integer, default=0, nullable=False),
            "updated_at": Column(
                DateTime,
                default=lambda: datetime.datetime.now(datetime.timezone.utc),
                onupdate=lambda: datetime.datetime.now(datetime.timezone.utc),
                nullable=False,
            ),
        },
    )


def make_expense_model(store_key: str):
    tbl = f"{store_key}_expense"
    cls_name = f"{store_key.capitalize()}StoreExpense"
    return type(
        cls_name,
        (Base,),
        {
            "__tablename__": tbl,
            "__table_args__": (
                Index(f"ix_{tbl}_store_date", "store_id", "expense_date"),
                {"extend_existing": True},
            ),
            "id": Column(Integer, primary_key=True, autoincrement=True, index=True),
            "store_id": Column(Integer, ForeignKey("stores.id", ondelete="CASCADE"), nullable=False, index=True),
            "user_id": Column(Integer, ForeignKey("users.id", ondelete="SET NULL"), nullable=True, index=True),
            "expense_code": Column(String(100), nullable=False, index=True),
            "category": Column(String(120), nullable=False),
            "amount": Column(Float, nullable=False),
            "payment_method": Column(String(50), default="CASH", nullable=False),
            "expense_date": Column(DateTime, default=lambda: datetime.datetime.now(datetime.timezone.utc), nullable=False),
            "description": Column(Text, nullable=True),
            "created_at": Column(DateTime, default=lambda: datetime.datetime.now(datetime.timezone.utc), nullable=False),
            "is_deleted": Column(Boolean, default=False, nullable=False),
        },
    )
