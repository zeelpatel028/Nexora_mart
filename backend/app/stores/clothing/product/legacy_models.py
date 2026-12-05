"""Legacy Clothing store-specific product tables."""
import datetime
from decimal import Decimal
import uuid
from sqlalchemy import Boolean, Column, DateTime, ForeignKey, Integer, Numeric, String, Text
from sqlalchemy.orm import relationship
from app.stores._platform.database import Base


class ClothingProduct(Base):
    __tablename__ = "clothing_products"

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
    gender = Column(String(50), default="Men")
    clothing_type = Column(String(100), default="T-Shirt")
    fabric_type = Column(String(100), default="Cotton")
    pattern = Column(String(100), default="Plain")
    fit_type = Column(String(100), default="Regular Fit")
    sleeve_type = Column(String(100), nullable=True)
    neck_type = Column(String(100), nullable=True)
    occasion = Column(String(100), default="Casual")
    season = Column(String(100), default="All Season")
    country_of_origin = Column(String(100), default="India")
    status = Column(String(50), default="active", nullable=False)
    created_at = Column(DateTime, default=lambda: datetime.datetime.now(datetime.timezone.utc), index=True)
    updated_at = Column(DateTime, default=lambda: datetime.datetime.now(datetime.timezone.utc), onupdate=lambda: datetime.datetime.now(datetime.timezone.utc))
    deleted_at = Column(DateTime, nullable=True, index=True)

    details = relationship("ClothingProductDetail", back_populates="clothing_product", uselist=False, cascade="all, delete-orphan")
    variants = relationship("ClothingProductVariant", back_populates="clothing_product", cascade="all, delete-orphan")


class ClothingProductDetail(Base):
    __tablename__ = "clothing_product_details_v2"

    id = Column(String(36), primary_key=True, default=lambda: str(uuid.uuid4()), index=True)
    clothing_product_id = Column(String(36), ForeignKey("clothing_products.id", ondelete="CASCADE"), unique=True, nullable=False, index=True)
    chest = Column(String(50), nullable=True)
    waist = Column(String(50), nullable=True)
    shoulder = Column(String(50), nullable=True)
    sleeve_length = Column(String(50), nullable=True)
    shirt_length = Column(String(50), nullable=True)
    hip = Column(String(50), nullable=True)
    inseam = Column(String(50), nullable=True)
    measurement_unit = Column(String(20), default="Inches")
    care_instructions = Column(Text, nullable=True)
    wash_type = Column(String(100), nullable=True)
    created_at = Column(DateTime, default=lambda: datetime.datetime.now(datetime.timezone.utc))

    clothing_product = relationship("ClothingProduct", back_populates="details")


class ClothingProductVariant(Base):
    __tablename__ = "clothing_product_variants_v2"

    id = Column(String(36), primary_key=True, default=lambda: str(uuid.uuid4()), index=True)
    clothing_product_id = Column(String(36), ForeignKey("clothing_products.id", ondelete="CASCADE"), nullable=False, index=True)
    size = Column(String(50), nullable=False)
    color = Column(String(50), nullable=False)
    sku = Column(String(100), nullable=True, index=True)
    barcode = Column(String(100), nullable=True, index=True)
    stock_quantity = Column(Numeric(12, 3), default=Decimal("0.000"))
    purchase_price = Column(Numeric(12, 2), default=Decimal("0.00"))
    selling_price = Column(Numeric(12, 2), default=Decimal("0.00"))
    mrp = Column(Numeric(12, 2), nullable=True)
    wholesale_price = Column(Numeric(12, 2), nullable=True)
    min_stock_alert = Column(Numeric(12, 3), default=Decimal("3.000"))
    variant_image_url = Column(String(500), nullable=True)
    is_active = Column(Boolean, default=True)
    created_at = Column(DateTime, default=lambda: datetime.datetime.now(datetime.timezone.utc))

    clothing_product = relationship("ClothingProduct", back_populates="variants")
