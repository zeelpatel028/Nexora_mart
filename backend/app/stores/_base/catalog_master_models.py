"""Shared catalog master & infrastructure models (subcategories, conversions, warehouses, taxes, HSN)."""
import datetime
from decimal import Decimal
import uuid
from sqlalchemy import Boolean, Column, DateTime, ForeignKey, Integer, Numeric, String, Text
from sqlalchemy.orm import relationship
from app.stores._platform.database import Base


class ProductSubcategory(Base):
    __tablename__ = "product_subcategories"

    id = Column(Integer, primary_key=True, index=True, autoincrement=True)
    category_id = Column(Integer, ForeignKey("categories.id", ondelete="CASCADE"), nullable=False, index=True)
    store_id = Column(Integer, ForeignKey("stores.id", ondelete="CASCADE"), nullable=False, index=True)
    name = Column(String(100), nullable=False)
    code = Column(String(50), nullable=True)
    description = Column(Text, nullable=True)
    is_active = Column(Boolean, default=True, nullable=False)
    created_at = Column(DateTime, default=lambda: datetime.datetime.now(datetime.timezone.utc))

    category = relationship("Category")


class ProductUnitConversion(Base):
    __tablename__ = "product_unit_conversions"

    id = Column(Integer, primary_key=True, index=True, autoincrement=True)
    store_id = Column(Integer, ForeignKey("stores.id", ondelete="CASCADE"), nullable=False, index=True)
    from_unit = Column(String(50), nullable=False)  # e.g. "BAG", "BOX", "STRIP", "CARTON", "ROLL"
    to_unit = Column(String(50), nullable=False)    # e.g. "KG", "PIECE", "TABLET", "METER"
    multiplier = Column(Numeric(12, 4), nullable=False)  # e.g. 25.0000 (1 Bag = 25 KG)
    description = Column(String(200), nullable=True)
    is_active = Column(Boolean, default=True, nullable=False)
    created_at = Column(DateTime, default=lambda: datetime.datetime.now(datetime.timezone.utc))


class Warehouse(Base):
    __tablename__ = "warehouses"

    id = Column(Integer, primary_key=True, index=True, autoincrement=True)
    store_id = Column(Integer, ForeignKey("stores.id", ondelete="CASCADE"), nullable=False, index=True)
    name = Column(String(150), nullable=False)
    code = Column(String(50), nullable=True)
    address = Column(Text, nullable=True)
    contact_person = Column(String(150), nullable=True)
    phone = Column(String(50), nullable=True)
    is_active = Column(Boolean, default=True, nullable=False)
    created_at = Column(DateTime, default=lambda: datetime.datetime.now(datetime.timezone.utc))


class StockLocation(Base):
    __tablename__ = "stock_locations"

    id = Column(Integer, primary_key=True, index=True, autoincrement=True)
    store_id = Column(Integer, ForeignKey("stores.id", ondelete="CASCADE"), nullable=False, index=True)
    warehouse_id = Column(Integer, ForeignKey("warehouses.id", ondelete="SET NULL"), nullable=True, index=True)
    name = Column(String(100), nullable=False)
    rack_number = Column(String(50), nullable=True)
    shelf_number = Column(String(50), nullable=True)
    bin_number = Column(String(50), nullable=True)
    is_active = Column(Boolean, default=True, nullable=False)


class TaxRate(Base):
    __tablename__ = "tax_rates"

    id = Column(Integer, primary_key=True, index=True, autoincrement=True)
    store_id = Column(Integer, ForeignKey("stores.id", ondelete="CASCADE"), nullable=True, index=True)
    name = Column(String(100), nullable=False)  # e.g. "GST 5%", "GST 18%"
    rate = Column(Numeric(5, 2), nullable=False)
    cgst_rate = Column(Numeric(5, 2), default=Decimal("0.00"))
    sgst_rate = Column(Numeric(5, 2), default=Decimal("0.00"))
    igst_rate = Column(Numeric(5, 2), default=Decimal("0.00"))
    is_default = Column(Boolean, default=False)
    is_active = Column(Boolean, default=True, nullable=False)


class HsnCode(Base):
    __tablename__ = "hsn_codes"

    id = Column(Integer, primary_key=True, index=True, autoincrement=True)
    code = Column(String(50), unique=True, nullable=False, index=True)
    description = Column(Text, nullable=True)
    default_gst_rate = Column(Numeric(5, 2), default=Decimal("18.00"))


class InventoryTransaction(Base):
    __tablename__ = "inventory_transactions"

    id = Column(String(36), primary_key=True, default=lambda: str(uuid.uuid4()), index=True)
    store_id = Column(Integer, ForeignKey("stores.id", ondelete="CASCADE"), nullable=False, index=True)
    product_id = Column(String(36), nullable=False, index=True)
    variant_id = Column(String(36), nullable=True, index=True)
    batch_id = Column(String(36), nullable=True, index=True)
    transaction_type = Column(String(50), nullable=False)  # PURCHASE, SALE, SALE_RETURN, PURCHASE_RETURN, ADJUSTMENT, TRANSFER
    quantity = Column(Numeric(12, 3), nullable=False)
    unit = Column(String(50), default="pcs")
    reference_type = Column(String(50), nullable=True)     # INVOICE, PURCHASE_ORDER, MANUAL_ADJUSTMENT
    reference_id = Column(String(100), nullable=True)
    notes = Column(Text, nullable=True)
    created_at = Column(DateTime, default=lambda: datetime.datetime.now(datetime.timezone.utc), index=True)
