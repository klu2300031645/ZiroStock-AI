from sqlalchemy import Column, Integer, String, Float, Boolean, DateTime, ForeignKey, Text
from sqlalchemy.sql import func
from backend.database import Base

class Store(Base):
    __tablename__ = "stores"
    id = Column(Integer, primary_key=True)
    code = Column(String(20), unique=True, nullable=False, index=True)
    name = Column(String(100), nullable=False)
    pincode = Column(String(10), nullable=False)
    city = Column(String(80), default="Demo City")
    active = Column(Boolean, default=True)

class Product(Base):
    __tablename__ = "products"
    id = Column(Integer, primary_key=True)
    sku = Column(String(30), unique=True, nullable=False, index=True)
    name = Column(String(100), nullable=False)
    unit = Column(String(20), default="units")

class Inventory(Base):
    __tablename__ = "inventory"
    id = Column(Integer, primary_key=True)
    store_id = Column(Integer, ForeignKey("stores.id"), nullable=False, index=True)
    product_id = Column(Integer, ForeignKey("products.id"), nullable=False, index=True)
    on_hand = Column(Integer, nullable=False)
    reserved = Column(Integer, default=0)
    hourly_burn = Column(Float, nullable=False)
    updated_at = Column(DateTime, server_default=func.now(), onupdate=func.now())

class Route(Base):
    __tablename__ = "routes"
    id = Column(Integer, primary_key=True)
    from_store_id = Column(Integer, ForeignKey("stores.id"), nullable=False)
    to_store_id = Column(Integer, ForeignKey("stores.id"), nullable=False)
    distance_km = Column(Float, nullable=False)
    base_minutes = Column(Integer, nullable=False)
    traffic_factor = Column(Float, default=1.0)
    weather_factor = Column(Float, default=1.0)

class Vehicle(Base):
    __tablename__ = "vehicles"
    id = Column(Integer, primary_key=True)
    code = Column(String(30), unique=True, nullable=False)
    home_store_id = Column(Integer, ForeignKey("stores.id"), nullable=False)
    capacity_units = Column(Integer, nullable=False)
    available = Column(Boolean, default=True)

class Transfer(Base):
    __tablename__ = "transfers"
    id = Column(Integer, primary_key=True)
    transfer_code = Column(String(40), unique=True, nullable=False)
    product_id = Column(Integer, ForeignKey("products.id"), nullable=False)
    source_store_id = Column(Integer, ForeignKey("stores.id"), nullable=False)
    destination_store_id = Column(Integer, ForeignKey("stores.id"), nullable=False)
    quantity = Column(Integer, nullable=False)
    distance_km = Column(Float, nullable=False)
    eta_minutes = Column(Integer, nullable=False)
    estimated_cost = Column(Float, nullable=False)
    status = Column(String(30), default="PROPOSED")
    reason = Column(Text)
    created_at = Column(DateTime, server_default=func.now())

class SyncEvent(Base):
    __tablename__ = "sync_events"
    id = Column(Integer, primary_key=True)
    store_id = Column(Integer, ForeignKey("stores.id"), nullable=False)
    product_id = Column(Integer, ForeignKey("products.id"), nullable=False)
    action = Column(String(40), nullable=False)
    visible = Column(Boolean, nullable=False)
    message = Column(Text)
    created_at = Column(DateTime, server_default=func.now())
