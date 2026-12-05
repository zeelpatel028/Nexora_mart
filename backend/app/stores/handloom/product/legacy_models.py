"""Legacy Handloom store-specific product tables."""
import datetime
from decimal import Decimal
import uuid
from sqlalchemy import Boolean, Column, DateTime, ForeignKey, Integer, Numeric, String, Text
from sqlalchemy.orm import relationship
from app.stores._platform.database import Base


class HandloomProduct(Base):
    __tablename__ = "handloom_products"

    id = Column(String(36), primary_key=True, default=lambda: str(uuid.uuid4()), index=True)
    store_id = Column(Integer, ForeignKey("stores.id", ondelete="CASCADE"), nullable=False, index=True)
    product_id = Column(Integer, ForeignKey("products.id", ondelete="SET NULL"), nullable=True, index=True)
    category_id = Column(Integer, ForeignKey("categories.id", ondelete="SET NULL"), nullable=True, index=True)
    brand_id = Column(Integer, ForeignKey("brands.id", ondelete="SET NULL"), nullable=True, index=True)
    product_name = Column(String(255), nullable=False, index=True)
    product_code = Column(String(100), nullable=True, index=True)
    sku = Column(String(100), nullable=True, index=True)
    barcode = Column(String(100), nullable=True, index=True)
    description = Column(Text, nullable=True)
    product_type = Column(String(100), default="Saree")
    fabric_type = Column(String(100), default="Pure Khadi Cotton")
    weaving_technique = Column(String(100), default="Traditional Pit Loom")
    craft_type = Column(String(100), default="Zari Brocade")
    material = Column(String(150), nullable=True)
    design_pattern = Column(String(100), default="Traditional")
    origin_region = Column(String(150), nullable=True)
    artisan_name = Column(String(150), nullable=True)
    handwoven = Column(Boolean, default=True)
    status = Column(String(50), default="active", nullable=False)
    created_at = Column(DateTime, default=lambda: datetime.datetime.now(datetime.timezone.utc), index=True)
    updated_at = Column(DateTime, default=lambda: datetime.datetime.now(datetime.timezone.utc), onupdate=lambda: datetime.datetime.now(datetime.timezone.utc))
    deleted_at = Column(DateTime, nullable=True, index=True)

    details = relationship("HandloomProductDetail", back_populates="handloom_product", uselist=False, cascade="all, delete-orphan")
    variants = relationship("HandloomProductVariant", back_populates="handloom_product", cascade="all, delete-orphan")


class HandloomProductDetail(Base):
    __tablename__ = "handloom_product_details_v2"

    id = Column(String(36), primary_key=True, default=lambda: str(uuid.uuid4()), index=True)
    handloom_product_id = Column(String(36), ForeignKey("handloom_products.id", ondelete="CASCADE"), unique=True, nullable=False, index=True)
    saree_length = Column(String(50), nullable=True)
    saree_width = Column(String(50), nullable=True)
    blouse_piece_included = Column(Boolean, default=True)
    blouse_piece_length = Column(String(50), nullable=True)
    bedsheet_size = Column(String(50), nullable=True)
    pillow_covers_count = Column(Integer, default=2)
    thread_count = Column(String(50), nullable=True)
    care_instructions = Column(Text, nullable=True)
    created_at = Column(DateTime, default=lambda: datetime.datetime.now(datetime.timezone.utc))

    handloom_product = relationship("HandloomProduct", back_populates="details")


class HandloomProductVariant(Base):
    __tablename__ = "handloom_product_variants_v2"

    id = Column(String(36), primary_key=True, default=lambda: str(uuid.uuid4()), index=True)
    handloom_product_id = Column(String(36), ForeignKey("handloom_products.id", ondelete="CASCADE"), nullable=False, index=True)
    color = Column(String(50), nullable=True)
    size = Column(String(50), nullable=True)
    pattern = Column(String(100), nullable=True)
    sku = Column(String(100), nullable=True, index=True)
    barcode = Column(String(100), nullable=True, index=True)
    purchase_price = Column(Numeric(12, 2), default=Decimal("0.00"))
    selling_price = Column(Numeric(12, 2), default=Decimal("0.00"))
    stock_quantity = Column(Numeric(12, 3), default=Decimal("0.000"))
    is_active = Column(Boolean, default=True)
    created_at = Column(DateTime, default=lambda: datetime.datetime.now(datetime.timezone.utc))

    handloom_product = relationship("HandloomProduct", back_populates="variants")
