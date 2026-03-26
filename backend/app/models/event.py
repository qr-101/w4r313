from sqlalchemy import Column, String, Boolean, DateTime, Enum, Integer, Text, ForeignKey, Float
from sqlalchemy.dialects.postgresql import UUID, JSONB
from sqlalchemy.sql import func
from sqlalchemy.orm import relationship
from geoalchemy2 import Geography
import uuid

from app.core.database import Base


class Event(Base):
    __tablename__ = "events"
    
    id = Column(UUID(as_uuid=True), primary_key=True, default=uuid.uuid4)
    
    # Core data
    title = Column(Text, nullable=False)
    description = Column(Text)
    event_type = Column(Enum(
        'military_strike', 'naval_movement', 'air_activity', 'drone_activity',
        'explosion', 'ground_combat', 'political_statement', 'diplomatic_incident',
        'cyber_attack', 'terrorist_attack', 'civilian_protest', 'economic_sanction',
        'border_incident', 'military_exercise', 'intelligence_activity',
        'natural_disaster', 'other',
        name='event_type'
    ), nullable=False)
    severity = Column(Enum('info', 'warning', 'critical', 'emergency', name='event_severity'), default='info')
    status = Column(Enum('raw', 'unconfirmed', 'pending', 'confirmed', 'debunked', 'archived', name='event_status'), default='raw')
    
    # Location
    location = Column(Geography(geometry_type='POINT', srid=4326))
    location_name = Column(String(255))
    country_code = Column(String(2))
    region = Column(String(100))
    city = Column(String(100))
    
    # Timing
    occurred_at = Column(DateTime, nullable=False)
    detected_at = Column(DateTime, server_default=func.now())
    verified_at = Column(DateTime, nullable=True)
    
    # Sources & Verification
    primary_source_id = Column(UUID(as_uuid=True), ForeignKey("data_sources.id"))
    source_count = Column(Integer, default=1)
    sources = Column(JSONB, default=list)
    confidence_score = Column(Float, default=0.00)
    
    # AI enrichment
    ai_summary = Column(Text)
    sentiment_score = Column(Float)
    entities = Column(JSONB)
    
    # Military details
    assets = Column(JSONB)
    casualties = Column(JSONB)
    
    # Metadata
    hash = Column(String(64), unique=True)
    views_count = Column(Integer, default=0)
    confirmed_by_admin = Column(Boolean, default=False)
    created_at = Column(DateTime, server_default=func.now())
    updated_at = Column(DateTime, server_default=func.now(), onupdate=func.now())
    
    # Relationships
    primary_source = relationship("DataSource")
    verifications = relationship("Verification", back_populates="event", cascade="all, delete-orphan")
    ai_analyses = relationship("AIAnalysis", back_populates="event", cascade="all, delete-orphan")
    predictions = relationship("Prediction", back_populates="event")
    notifications = relationship("Notification", back_populates="event")


class EventCluster(Base):
    __tablename__ = "event_clusters"
    
    id = Column(UUID(as_uuid=True), primary_key=True, default=uuid.uuid4)
    cluster_hash = Column(String(64), unique=True, nullable=False)
    events = Column(JSONB, default=list)
    primary_event_id = Column(UUID(as_uuid=True), ForeignKey("events.id"))
    event_count = Column(Integer, default=1)
    center_point = Column(Geography(geometry_type='POINT', srid=4326))
    radius_km = Column(Float)
    time_window_start = Column(DateTime)
    time_window_end = Column(DateTime)
    created_at = Column(DateTime, server_default=func.now())
    updated_at = Column(DateTime, server_default=func.now(), onupdate=func.now())
    
    # Relationship
    primary_event = relationship("Event")


class Verification(Base):
    __tablename__ = "verifications"
    
    id = Column(UUID(as_uuid=True), primary_key=True, default=uuid.uuid4)
    event_id = Column(UUID(as_uuid=True), ForeignKey("events.id", ondelete="CASCADE"), nullable=False)
    source_id = Column(UUID(as_uuid=True), ForeignKey("data_sources.id"))
    source_content = Column(Text)
    source_url = Column(Text)
    verification_type = Column(String(50))
    confidence = Column(Float)
    verified_by = Column(String(50))
    verified_at = Column(DateTime, server_default=func.now())
    created_at = Column(DateTime, server_default=func.now())
    
    # Relationships
    event = relationship("Event", back_populates="verifications")
    source = relationship("DataSource")
