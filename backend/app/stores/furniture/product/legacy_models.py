"""Legacy Furniture store-specific product tables."""
import datetime
from decimal import Decimal
import uuid
from sqlalchemy import Boolean, Column, DateTime, ForeignKey, Integer, Numeric, String, Text
from sqlalchemy.orm import relationship
from app.stores._platform.database import Base


class FurnitureProduct(Base):
    __tablename__ = "furniture_products"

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
    furniture_type = Column(String(100), default="Sofa & Couch")
    material = Column(String(100), default="Solid Teak Wood")
    wood_type = Column(String(100), nullable=True)
    finish_type = Column(String(100), default="Walnut Finish")
    color = Column(String(50), nullable=True)
    seating_capacity = Column(Integer, nullable=True)
    length = Column(String(50), nullable=True)
    width = Column(String(50), nullable=True)
    height = Column(String(50), nullable=True)
    dimension_unit = Column(String(20), default="inch")
    weight = Column(String(50), nullable=True)
    weight_unit = Column(String(20), default="kg")
    assembly_required = Column(Boolean, default=False)
    storage_available = Column(Boolean, default=False)
    warranty_period = Column(Integer, default=36)
    warranty_unit = Column(String(20), default="Months")
    status = Column(String(50), default="active", nullable=False)
    created_at = Column(DateTime, default=lambda: datetime.datetime.now(datetime.timezone.utc), index=True)
    updated_at = Column(DateTime, default=lambda: datetime.datetime.now(datetime.timezone.utc), onupdate=lambda: datetime.datetime.now(datetime.timezone.utc))
    deleted_at = Column(DateTime, nullable=True, index=True)

    details = relationship("FurnitureProductDetail", back_populates="furniture_product", uselist=False, cascade="all, delete-orphan")
    variants = relationship("FurnitureProductVariant", back_populates="furniture_product", cascade="all, delete-orphan")


class FurnitureProductDetail(Base):
    __tablename__ = "furniture_product_details_v2"

    id = Column(String(36), primary_key=True, default=lambda: str(uuid.uuid4()), index=True)
    furniture_product_id = Column(String(36), ForeignKey("furniture_products.id", ondelete="CASCADE"), unique=True, nullable=False, index=True)
    upholstery_material = Column(String(100), nullable=True)
    frame_material = Column(String(100), nullable=True)
    number_of_doors = Column(Integer, nullable=True)
    number_of_drawers = Column(Integer, nullable=True)
    number_of_shelves = Column(Integer, nullable=True)
    foldable = Column(Boolean, default=False)
    care_instructions = Column(Text, nullable=True)
    created_at = Column(DateTime, default=lambda: datetime.datetime.now(datetime.timezone.utc))

    furniture_product = relationship("FurnitureProduct", back_populates="details")


class FurnitureProductVariant(Base):
    __tablename__ = "furniture_product_variants_v2"

    id = Column(String(36), primary_key=True, default=lambda: str(uuid.uuid4()), index=True)
    furniture_product_id = Column(String(36), ForeignKey("furniture_products.id", ondelete="CASCADE"), nullable=False, index=True)
    color = Column(String(50), nullable=True)
    size = Column(String(50), nullable=True)
    finish = Column(String(50), nullable=True)
    sku = Column(String(100), nullable=True, index=True)
    barcode = Column(String(100), nullable=True, index=True)
    purchase_price = Column(Numeric(12, 2), default=Decimal("0.00"))
    selling_price = Column(Numeric(12, 2), default=Decimal("0.00"))
    stock_quantity = Column(Numeric(12, 3), default=Decimal("0.000"))
    is_active = Column(Boolean, default=True)
    created_at = Column(DateTime, default=lambda: datetime.datetime.now(datetime.timezone.utc))

    furniture_product = relationship("FurnitureProduct", back_populates="variants")
