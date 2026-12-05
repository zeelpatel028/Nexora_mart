"""Legacy Electronics store-specific SQLAlchemy product tables."""
import datetime
import uuid
from sqlalchemy import Column, DateTime, ForeignKey, Integer, String, Text
from sqlalchemy.orm import relationship
from app.stores._platform.database import Base


class ElectronicsProduct(Base):
    __tablename__ = "electronics_products"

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
    device_type = Column(String(100), default="Smartphone")
    model_number = Column(String(100), nullable=True)
    model_name = Column(String(150), nullable=True)
    color = Column(String(50), nullable=True)
    ram = Column(String(50), nullable=True)
    storage_capacity = Column(String(50), nullable=True)
    processor = Column(String(150), nullable=True)
    screen_size = Column(String(50), nullable=True)
    battery_capacity = Column(String(50), nullable=True)
    connectivity = Column(String(150), nullable=True)
    warranty_months = Column(Integer, default=12)
    warranty_type = Column(String(100), default="Brand Carry-In")
    status = Column(String(50), default="active", nullable=False)
    created_at = Column(DateTime, default=lambda: datetime.datetime.now(datetime.timezone.utc), index=True)
    updated_at = Column(DateTime, default=lambda: datetime.datetime.now(datetime.timezone.utc), onupdate=lambda: datetime.datetime.now(datetime.timezone.utc))
    deleted_at = Column(DateTime, nullable=True, index=True)

    details = relationship("ElectronicsProductDetail", back_populates="electronics_product", uselist=False, cascade="all, delete-orphan")
    serials = relationship("ElectronicsProductSerial", back_populates="electronics_product", cascade="all, delete-orphan")


class ElectronicsProductDetail(Base):
    __tablename__ = "electronics_product_details_v2"

    id = Column(String(36), primary_key=True, default=lambda: str(uuid.uuid4()), index=True)
    electronics_product_id = Column(String(36), ForeignKey("electronics_products.id", ondelete="CASCADE"), unique=True, nullable=False, index=True)
    power_rating = Column(String(100), nullable=True)
    accessories_included = Column(Text, nullable=True)
    operating_system = Column(String(100), nullable=True)
    camera_specs = Column(String(200), nullable=True)
    manufacturer = Column(String(200), nullable=True)
    country_of_origin = Column(String(100), default="India")
    created_at = Column(DateTime, default=lambda: datetime.datetime.now(datetime.timezone.utc))

    electronics_product = relationship("ElectronicsProduct", back_populates="details")


class ElectronicsProductSerial(Base):
    __tablename__ = "electronics_product_serials_v2"

    id = Column(String(36), primary_key=True, default=lambda: str(uuid.uuid4()), index=True)
    electronics_product_id = Column(String(36), ForeignKey("electronics_products.id", ondelete="CASCADE"), nullable=False, index=True)
    serial_number = Column(String(100), nullable=False, index=True)
    imei_number = Column(String(100), nullable=True, index=True)
    status = Column(String(50), default="available")
    created_at = Column(DateTime, default=lambda: datetime.datetime.now(datetime.timezone.utc))

    electronics_product = relationship("ElectronicsProduct", back_populates="serials")
