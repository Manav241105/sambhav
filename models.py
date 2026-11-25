from sqlalchemy import Column, Integer, String, Float, DateTime, ForeignKey, Boolean
from sqlalchemy.sql import func
from database import Base

class VehicleMaster(Base):
    """Relational table for Vehicle Master data."""
    __tablename__ = "vehicles"
    
    vehicle_id = Column(String, primary_key=True, index=True)
    customer_id = Column(String, index=True)
    make = Column(String)
    model = Column(String)
    year = Column(Integer)
    vin = Column(String, unique=True, index=True)
    # Extended user-profile fields
    number_plate = Column(String, index=True)
    customer_username = Column(String)
    customer_email = Column(String)
    created_at = Column(DateTime, default=func.now())

class Booking(Base):
    """Relational table for Service Appointments."""
    __tablename__ = "bookings"
    
    booking_id = Column(String, primary_key=True, index=True)
    vehicle_id = Column(String, ForeignKey("vehicles.vehicle_id"))
    customer_name = Column(String)
    slot_time_iso = Column(DateTime)
    technician_name = Column(String)
    bay = Column(String)
    service_component = Column(String)
    status = Column(String, default="CONFIRMED")
    priority = Column(String, default="P3")
    created_at = Column(DateTime, default=func.now())

class TelemetryTimeseries(Base):
    """
    Time-Series table. In TimescaleDB, this should be converted to a hypertable.
    """
    __tablename__ = "telemetry_live"
    
    # TimescaleDB hypertable requirement: time column must be part of primary key or no primary key
    id = Column(Integer, primary_key=True, autoincrement=True)
    vehicle_id = Column(String, ForeignKey("vehicles.vehicle_id"), index=True)
    timestamp = Column(DateTime, default=func.now(), index=True)
    
    speed_mph = Column(Float)
    rpm = Column(Integer)
    coolant_temp_c = Column(Float)
    battery_voltage = Column(Float)
    engine_load_pct = Column(Float)
    
class AgentAlerts(Base):
    """Table for logging anomalies detected by the AI Agent"""
    __tablename__ = "agent_alerts"
    
    id = Column(Integer, primary_key=True, autoincrement=True)
    vehicle_id = Column(String, index=True)
    component = Column(String)
    priority = Column(String)
    message = Column(String)
    timestamp = Column(DateTime, default=func.now())