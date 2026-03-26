from pydantic import BaseModel, Field
from uuid import UUID
from datetime import datetime
from typing import Optional, List, Dict, Any
from enum import Enum


class EventType(str, Enum):
    MILITARY_STRIKE = "military_strike"
    NAVAL_MOVEMENT = "naval_movement"
    AIR_ACTIVITY = "air_activity"
    DRONE_ACTIVITY = "drone_activity"
    EXPLOSION = "explosion"
    GROUND_COMBAT = "ground_combat"
    POLITICAL_STATEMENT = "political_statement"
    DIPLOMATIC_INCIDENT = "diplomatic_incident"
    CYBER_ATTACK = "cyber_attack"
    TERRORIST_ATTACK = "terrorist_attack"
    CIVILIAN_PROTEST = "civilian_protest"
    ECONOMIC_SANCTION = "economic_sanction"
    BORDER_INCIDENT = "border_incident"
    MILITARY_EXERCISE = "military_exercise"
    INTELLIGENCE_ACTIVITY = "intelligence_activity"
    NATURAL_DISASTER = "natural_disaster"
    OTHER = "other"


class EventSeverity(str, Enum):
    INFO = "info"
    WARNING = "warning"
    CRITICAL = "critical"
    EMERGENCY = "emergency"


class EventStatus(str, Enum):
    RAW = "raw"
    UNCONFIRMED = "unconfirmed"
    PENDING = "pending"
    CONFIRMED = "confirmed"
    DEBUNKED = "debunked"
    ARCHIVED = "archived"


class Location(BaseModel):
    lat: float = Field(..., ge=-90, le=90)
    lng: float = Field(..., ge=-180, le=180)
    name: Optional[str] = None
    country_code: Optional[str] = Field(None, min_length=2, max_length=2)
    region: Optional[str] = None
    city: Optional[str] = None


class EventBase(BaseModel):
    title: str = Field(..., min_length=3, max_length=500)
    description: Optional[str] = None
    event_type: EventType
    severity: EventSeverity = EventSeverity.INFO
    location: Location
    occurred_at: datetime


class EventCreate(EventBase):
    pass


class EventUpdate(BaseModel):
    title: Optional[str] = None
    description: Optional[str] = None
    severity: Optional[EventSeverity] = None
    status: Optional[EventStatus] = None
    confidence_score: Optional[float] = Field(None, ge=0, le=1)
    ai_summary: Optional[str] = None


class EventResponse(BaseModel):
    id: UUID
    title: str
    description: Optional[str]
    event_type: EventType
    severity: EventSeverity
    status: EventStatus
    location_name: Optional[str]
    country_code: Optional[str]
    region: Optional[str]
    city: Optional[str]
    occurred_at: datetime
    detected_at: datetime
    verified_at: Optional[datetime]
    confidence_score: float
    ai_summary: Optional[str]
    sentiment_score: Optional[float]
    source_count: int
    views_count: int
    
    class Config:
        from_attributes = True


class NearbyEventResponse(BaseModel):
    id: UUID
    title: str
    event_type: EventType
    severity: EventSeverity
    distance_km: float
    occurred_at: datetime


class TensionIndexResponse(BaseModel):
    date: str
    tension_score: float
    event_count: int
    critical_count: int


class HeatmapPoint(BaseModel):
    lat: float
    lng: float
    intensity: int
    event_count: int
