"""Legacy Agro store-specific product tables."""
import datetime
from decimal import Decimal
import uuid
from sqlalchemy import Boolean, Column, DateTime, ForeignKey, Integer, Numeric, String, Text
from sqlalchemy.orm import relationship
from app.stores._platform.database import Base


class AgroProduct(Base):
    __tablename__ = "agro_products"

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
    agro_product_type = Column(String(50), default="Crop Medicine")
    status = Column(String(50), default="active", nullable=False)
    created_at = Column(DateTime, default=lambda: datetime.datetime.now(datetime.timezone.utc), index=True)
    updated_at = Column(DateTime, default=lambda: datetime.datetime.now(datetime.timezone.utc), onupdate=lambda: datetime.datetime.now(datetime.timezone.utc))
    deleted_at = Column(DateTime, nullable=True, index=True)

    medicine_details = relationship("AgroMedicineDetail", back_populates="agro_product", uselist=False, cascade="all, delete-orphan")
    crop_details = relationship("AgroCropDetail", back_populates="agro_product", uselist=False, cascade="all, delete-orphan")
    fertilizer_details = relationship("AgroFertilizerDetail", back_populates="agro_product", uselist=False, cascade="all, delete-orphan")
    seed_details = relationship("AgroSeedDetail", back_populates="agro_product", uselist=False, cascade="all, delete-orphan")


class AgroMedicineDetail(Base):
    __tablename__ = "agro_medicine_details"

    id = Column(String(36), primary_key=True, default=lambda: str(uuid.uuid4()), index=True)
    agro_product_id = Column(String(36), ForeignKey("agro_products.id", ondelete="CASCADE"), unique=True, nullable=False, index=True)
    medicine_type = Column(String(100), default="Insecticide")
    active_ingredient = Column(String(200), nullable=True)
    chemical_composition = Column(Text, nullable=True)
    concentration = Column(String(100), nullable=True)
    formulation_type = Column(String(50), default="EC")
    target_pest = Column(String(200), nullable=True)
    suitable_crops = Column(String(255), nullable=True)
    application_method = Column(String(100), default="Spray")
    recommended_dosage = Column(String(100), nullable=True)
    dosage_unit = Column(String(50), default="ml / Litre")
    waiting_period_phi = Column(String(50), nullable=True)
    re_entry_interval = Column(String(50), nullable=True)
    toxicity_class = Column(String(50), nullable=True)
    registration_number = Column(String(100), nullable=True)
    label_instructions = Column(Text, nullable=True)
    safety_instructions = Column(Text, nullable=True)
    created_at = Column(DateTime, default=lambda: datetime.datetime.now(datetime.timezone.utc))

    agro_product = relationship("AgroProduct", back_populates="medicine_details")


class AgroCropDetail(Base):
    __tablename__ = "agro_crop_details"

    id = Column(String(36), primary_key=True, default=lambda: str(uuid.uuid4()), index=True)
    agro_product_id = Column(String(36), ForeignKey("agro_products.id", ondelete="CASCADE"), unique=True, nullable=False, index=True)
    crop_category = Column(String(100), default="Cereals")
    crop_variety = Column(String(150), nullable=True)
    crop_season = Column(String(50), default="Kharif")
    crop_duration = Column(String(50), nullable=True)
    growing_region = Column(String(150), nullable=True)
    grade = Column(String(50), default="Grade A")
    moisture_content = Column(String(50), nullable=True)
    organic_certified = Column(Boolean, default=False)
    harvest_year = Column(String(20), nullable=True)
    created_at = Column(DateTime, default=lambda: datetime.datetime.now(datetime.timezone.utc))

    agro_product = relationship("AgroProduct", back_populates="crop_details")


class AgroFertilizerDetail(Base):
    __tablename__ = "agro_fertilizer_details"

    id = Column(String(36), primary_key=True, default=lambda: str(uuid.uuid4()), index=True)
    agro_product_id = Column(String(36), ForeignKey("agro_products.id", ondelete="CASCADE"), unique=True, nullable=False, index=True)
    fertilizer_type = Column(String(100), default="Chemical Fertilizer")
    nitrogen_pct = Column(Numeric(5, 2), default=Decimal("0.00"))
    phosphorus_pct = Column(Numeric(5, 2), default=Decimal("0.00"))
    potassium_pct = Column(Numeric(5, 2), default=Decimal("0.00"))
    sulphur_pct = Column(Numeric(5, 2), default=Decimal("0.00"))
    zinc_pct = Column(Numeric(5, 2), default=Decimal("0.00"))
    boron_pct = Column(Numeric(5, 2), default=Decimal("0.00"))
    physical_form = Column(String(50), default="Granules")
    application_method = Column(String(100), default="Soil Application")
    suitable_crops = Column(String(255), nullable=True)
    created_at = Column(DateTime, default=lambda: datetime.datetime.now(datetime.timezone.utc))

    agro_product = relationship("AgroProduct", back_populates="fertilizer_details")


class AgroSeedDetail(Base):
    __tablename__ = "agro_seed_details"

    id = Column(String(36), primary_key=True, default=lambda: str(uuid.uuid4()), index=True)
    agro_product_id = Column(String(36), ForeignKey("agro_products.id", ondelete="CASCADE"), unique=True, nullable=False, index=True)
    seed_type = Column(String(100), default="Vegetable Seeds")
    crop_name = Column(String(150), nullable=True)
    seed_variety = Column(String(150), nullable=True)
    hybrid_type = Column(String(50), default="Hybrid")
    seed_class = Column(String(50), default="Certified Seed")
    germination_rate = Column(Numeric(5, 2), default=Decimal("85.00"))
    physical_purity = Column(Numeric(5, 2), default=Decimal("98.00"))
    genetic_purity = Column(Numeric(5, 2), default=Decimal("99.00"))
    seed_certification_number = Column(String(100), nullable=True)
    lot_number = Column(String(100), nullable=True)
    days_to_maturity = Column(Integer, nullable=True)
    created_at = Column(DateTime, default=lambda: datetime.datetime.now(datetime.timezone.utc))

    agro_product = relationship("AgroProduct", back_populates="seed_details")
