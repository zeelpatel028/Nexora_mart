"""Legacy Medical/Pharmacy store-specific product tables."""
import datetime
from decimal import Decimal
import uuid
from sqlalchemy import Boolean, Column, DateTime, ForeignKey, Integer, Numeric, String, Text
from sqlalchemy.orm import relationship
from app.stores._platform.database import Base


class MedicalProduct(Base):
    __tablename__ = "medical_products"

    id = Column(String(36), primary_key=True, default=lambda: str(uuid.uuid4()), index=True)
    store_id = Column(Integer, ForeignKey("stores.id", ondelete="CASCADE"), nullable=False, index=True)
    product_id = Column(Integer, ForeignKey("products.id", ondelete="SET NULL"), nullable=True, index=True)
    category_id = Column(Integer, ForeignKey("categories.id", ondelete="SET NULL"), nullable=True, index=True)
    brand_id = Column(Integer, ForeignKey("brands.id", ondelete="SET NULL"), nullable=True, index=True)
    product_name = Column(String(255), nullable=False, index=True)
    generic_name = Column(String(255), nullable=True, index=True)
    product_code = Column(String(100), nullable=True, index=True)
    sku = Column(String(100), nullable=True, index=True)
    barcode = Column(String(100), nullable=True, index=True)
    description = Column(Text, nullable=True)
    medicine_type = Column(String(100), default="Prescription Medicine")
    composition = Column(Text, nullable=True)
    strength = Column(String(100), nullable=True)
    strength_unit = Column(String(50), default="mg")
    dosage_form = Column(String(100), default="Tablet")
    route_of_administration = Column(String(100), default="Oral")
    prescription_required = Column(Boolean, default=False)
    schedule_type = Column(String(50), default="Schedule H")
    therapeutic_category = Column(String(150), nullable=True)
    drug_license_number = Column(String(100), nullable=True)
    storage_condition = Column(String(200), default="Cool & Dry Place")
    status = Column(String(50), default="active", nullable=False)
    created_at = Column(DateTime, default=lambda: datetime.datetime.now(datetime.timezone.utc), index=True)
    updated_at = Column(DateTime, default=lambda: datetime.datetime.now(datetime.timezone.utc), onupdate=lambda: datetime.datetime.now(datetime.timezone.utc))
    deleted_at = Column(DateTime, nullable=True, index=True)

    details = relationship("MedicalProductDetail", back_populates="medical_product", uselist=False, cascade="all, delete-orphan")
    batches = relationship("MedicalProductBatch", back_populates="medical_product", cascade="all, delete-orphan")


class MedicalProductDetail(Base):
    __tablename__ = "medical_product_details_v2"

    id = Column(String(36), primary_key=True, default=lambda: str(uuid.uuid4()), index=True)
    medical_product_id = Column(String(36), ForeignKey("medical_products.id", ondelete="CASCADE"), unique=True, nullable=False, index=True)
    pack_size = Column(String(100), nullable=True)
    strips_per_box = Column(Integer, default=10)
    tablets_per_strip = Column(Integer, default=10)
    side_effects = Column(Text, nullable=True)
    precautions = Column(Text, nullable=True)
    temperature_range = Column(String(100), nullable=True)
    keep_refrigerated = Column(Boolean, default=False)
    light_sensitive = Column(Boolean, default=False)
    manufacturer = Column(String(200), nullable=True)
    country_of_origin = Column(String(100), default="India")
    created_at = Column(DateTime, default=lambda: datetime.datetime.now(datetime.timezone.utc))

    medical_product = relationship("MedicalProduct", back_populates="details")


class MedicalProductBatch(Base):
    __tablename__ = "medical_product_batches_v2"

    id = Column(String(36), primary_key=True, default=lambda: str(uuid.uuid4()), index=True)
    medical_product_id = Column(String(36), ForeignKey("medical_products.id", ondelete="CASCADE"), nullable=False, index=True)
    batch_number = Column(String(100), nullable=False, index=True)
    manufacturing_date = Column(DateTime, nullable=True)
    expiry_date = Column(DateTime, nullable=False, index=True)
    purchase_price = Column(Numeric(12, 2), default=Decimal("0.00"))
    selling_price = Column(Numeric(12, 2), default=Decimal("0.00"))
    mrp = Column(Numeric(12, 2), nullable=True)
    initial_quantity = Column(Numeric(12, 3), default=Decimal("0.000"))
    current_quantity = Column(Numeric(12, 3), default=Decimal("0.000"))
    rack_location = Column(String(100), nullable=True)
    is_active = Column(Boolean, default=True)
    created_at = Column(DateTime, default=lambda: datetime.datetime.now(datetime.timezone.utc))

    medical_product = relationship("MedicalProduct", back_populates="batches")
