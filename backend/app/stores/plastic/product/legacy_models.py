"""Legacy Plastic store-specific product tables."""
import datetime
from decimal import Decimal
import uuid
from sqlalchemy import Boolean, Column, DateTime, ForeignKey, Integer, Numeric, String, Text
from sqlalchemy.orm import relationship
from app.stores._platform.database import Base


class PlasticProduct(Base):
    __tablename__ = "plastic_products"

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
    plastic_type = Column(String(100), default="Polypropylene (PP)")
    material_grade = Column(String(100), default="100% Virgin Grade")
    color = Column(String(50), nullable=True)
    shape = Column(String(50), default="Round")
    capacity = Column(String(50), nullable=True)
    capacity_unit = Column(String(50), default="L")
    length = Column(String(50), nullable=True)
    width = Column(String(50), nullable=True)
    height = Column(String(50), nullable=True)
    thickness = Column(String(50), nullable=True)
    weight = Column(String(50), nullable=True)
    food_grade = Column(Boolean, default=False)
    recyclable = Column(Boolean, default=True)
    uv_resistant = Column(Boolean, default=False)
    status = Column(String(50), default="active", nullable=False)
    created_at = Column(DateTime, default=lambda: datetime.datetime.now(datetime.timezone.utc), index=True)
    updated_at = Column(DateTime, default=lambda: datetime.datetime.now(datetime.timezone.utc), onupdate=lambda: datetime.datetime.now(datetime.timezone.utc))
    deleted_at = Column(DateTime, nullable=True, index=True)

    details = relationship("PlasticProductDetail", back_populates="plastic_product", uselist=False, cascade="all, delete-orphan")
    variants = relationship("PlasticProductVariant", back_populates="plastic_product", cascade="all, delete-orphan")


class PlasticProductDetail(Base):
    __tablename__ = "plastic_product_details_v2"

    id = Column(String(36), primary_key=True, default=lambda: str(uuid.uuid4()), index=True)
    plastic_product_id = Column(String(36), ForeignKey("plastic_products.id", ondelete="CASCADE"), unique=True, nullable=False, index=True)
    handle_type = Column(String(100), nullable=True)
    cap_type = Column(String(100), nullable=True)
    temperature_tolerance = Column(String(100), nullable=True)
    load_capacity = Column(String(50), nullable=True)
    created_at = Column(DateTime, default=lambda: datetime.datetime.now(datetime.timezone.utc))

    plastic_product = relationship("PlasticProduct", back_populates="details")


class PlasticProductVariant(Base):
    __tablename__ = "plastic_product_variants_v2"

    id = Column(String(36), primary_key=True, default=lambda: str(uuid.uuid4()), index=True)
    plastic_product_id = Column(String(36), ForeignKey("plastic_products.id", ondelete="CASCADE"), nullable=False, index=True)
    color = Column(String(50), nullable=True)
    capacity = Column(String(50), nullable=True)
    size = Column(String(50), nullable=True)
    sku = Column(String(100), nullable=True, index=True)
    barcode = Column(String(100), nullable=True, index=True)
    purchase_price = Column(Numeric(12, 2), default=Decimal("0.00"))
    selling_price = Column(Numeric(12, 2), default=Decimal("0.00"))
    stock_quantity = Column(Numeric(12, 3), default=Decimal("0.000"))
    is_active = Column(Boolean, default=True)
    created_at = Column(DateTime, default=lambda: datetime.datetime.now(datetime.timezone.utc))

    plastic_product = relationship("PlasticProduct", back_populates="variants")
