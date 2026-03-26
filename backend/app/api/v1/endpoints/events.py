from typing import Optional, List, Annotated
from uuid import UUID
from fastapi import APIRouter, Depends, HTTPException, status, Query
from sqlalchemy.ext.asyncio import AsyncSession
from sqlalchemy import select, func, desc
from geoalchemy2.functions import ST_Distance, ST_MakePoint
from geoalchemy2.shape import from_shape
from shapely.geometry import Point

from app.core.database import get_db
from app.schemas.event import (
    EventCreate, EventResponse, EventUpdate, NearbyEventResponse,
    TensionIndexResponse, HeatmapPoint
)
from app.models.event import Event
from app.api.deps import get_current_active_user
from app.models.user import User

router = APIRouter(prefix="/events", tags=["events"])


@router.get("/", response_model=List[EventResponse])
async def get_events(
    db: Annotated[AsyncSession, Depends(get_db)],
    current_user: Annotated[User, Depends(get_current_active_user)],
    skip: int = Query(0, ge=0),
    limit: int = Query(100, ge=1, le=500),
    event_type: Optional[str] = None,
    severity: Optional[str] = None,
    country_code: Optional[str] = None,
    days: Optional[int] = Query(None, ge=1, le=90)
):
    """Get list of events with filters."""
    query = select(Event)
    
    # Apply filters
    if event_type:
        query = query.where(Event.event_type == event_type)
    if severity:
        query = query.where(Event.severity == severity)
    if country_code:
        query = query.where(Event.country_code == country_code)
    if days:
        from datetime import datetime, timedelta
        cutoff = datetime.utcnow() - timedelta(days=days)
        query = query.where(Event.occurred_at >= cutoff)
    
    # Only show confirmed events to regular users
    if current_user.role == "free":
        query = query.where(Event.status == "confirmed")
    
    query = query.order_by(desc(Event.occurred_at)).offset(skip).limit(limit)
    
    result = await db.execute(query)
    events = result.scalars().all()
    
    return events


@router.get("/{event_id}", response_model=EventResponse)
async def get_event(
    event_id: UUID,
    db: Annotated[AsyncSession, Depends(get_db)],
    current_user: Annotated[User, Depends(get_current_active_user)]
):
    """Get a single event by ID."""
    query = select(Event).where(Event.id == event_id)
    
    # Free users can only see confirmed events
    if current_user.role == "free":
        query = query.where(Event.status == "confirmed")
    
    result = await db.execute(query)
    event = result.scalar_one_or_none()
    
    if not event:
        raise HTTPException(
            status_code=status.HTTP_404_NOT_FOUND,
            detail="Event not found"
        )
    
    # Increment view count
    event.views_count += 1
    await db.commit()
    
    return event


@router.post("/", response_model=EventResponse, status_code=status.HTTP_201_CREATED)
async def create_event(
    event_data: EventCreate,
    db: Annotated[AsyncSession, Depends(get_db)],
    current_user: Annotated[User, Depends(get_current_active_user)]
):
    """Create a new event (admin only)."""
    from app.services.auth import require_role
    from app.schemas.user import UserRole
    
    # Only admin can create events directly
    if current_user.role != UserRole.ADMIN:
        raise HTTPException(
            status_code=status.HTTP_403_FORBIDDEN,
            detail="Only admin can create events"
        )
    
    # Create location point
    point = Point(event_data.location.lng, event_data.location.lat)
    
    # Create event
    event = Event(
        title=event_data.title,
        description=event_data.description,
        event_type=event_data.event_type,
        severity=event_data.severity,
        location=from_shape(point, srid=4326),
        location_name=event_data.location.name,
        country_code=event_data.location.country_code,
        region=event_data.location.region,
        city=event_data.location.city,
        occurred_at=event_data.occurred_at,
        status="confirmed" if current_user.role == UserRole.ADMIN else "raw",
        confidence_score=1.0 if current_user.role == UserRole.ADMIN else 0.0
    )
    
    db.add(event)
    await db.commit()
    await db.refresh(event)
    
    return event


@router.patch("/{event_id}", response_model=EventResponse)
async def update_event(
    event_id: UUID,
    event_update: EventUpdate,
    db: Annotated[AsyncSession, Depends(get_db)],
    current_user: Annotated[User, Depends(get_current_active_user)]
):
    """Update an event (admin only)."""
    from app.schemas.user import UserRole
    
    if current_user.role != UserRole.ADMIN:
        raise HTTPException(
            status_code=status.HTTP_403_FORBIDDEN,
            detail="Only admin can update events"
        )
    
    query = select(Event).where(Event.id == event_id)
    result = await db.execute(query)
    event = result.scalar_one_or_none()
    
    if not event:
        raise HTTPException(
            status_code=status.HTTP_404_NOT_FOUND,
            detail="Event not found"
        )
    
    # Update fields
    update_data = event_update.model_dump(exclude_unset=True)
    for field, value in update_data.items():
        setattr(event, field, value)
    
    await db.commit()
    await db.refresh(event)
    
    return event


@router.get("/nearby/", response_model=List[NearbyEventResponse])
async def get_nearby_events(
    lat: float = Query(..., ge=-90, le=90),
    lng: float = Query(..., ge=-180, le=180),
    radius_km: float = Query(50, ge=1, le=500),
    limit: int = Query(50, ge=1, le=100),
    db: Annotated[AsyncSession, Depends(get_db)],
    current_user: Annotated[User, Depends(get_current_active_user)]
):
    """Get events near a location."""
    from sqlalchemy import text
    
    # Use raw SQL for geographic query
    query = text("""
        SELECT 
            id,
            title,
            event_type,
            severity,
            ST_Distance(location, ST_MakePoint(:lng, :lat)::geography) / 1000 as distance_km,
            occurred_at
        FROM events
        WHERE location IS NOT NULL
            AND status = 'confirmed'
            AND ST_DWithin(location, ST_MakePoint(:lng, :lat)::geography, :radius_meters)
        ORDER BY distance_km
        LIMIT :limit
    """)
    
    result = await db.execute(
        query,
        {
            "lat": lat,
            "lng": lng,
            "radius_meters": radius_km * 1000,
            "limit": limit
        }
    )
    
    events = result.fetchall()
    
    return [
        NearbyEventResponse(
            id=row[0],
            title=row[1],
            event_type=row[2],
            severity=row[3],
            distance_km=row[4],
            occurred_at=row[5]
        )
        for row in events
    ]


@router.get("/tension/index", response_model=List[TensionIndexResponse])
async def get_tension_index(
    days: int = Query(7, ge=1, le=30),
    db: Annotated[AsyncSession, Depends(get_db)]
):
    """Get global tension index."""
    from sqlalchemy import text
    
    query = text("""
        SELECT * FROM get_global_tension_index(:days)
    """)
    
    result = await db.execute(query, {"days": days})
    rows = result.fetchall()
    
    return [
        TensionIndexResponse(
            date=row[0].isoformat(),
            tension_score=row[1],
            event_count=row[2],
            critical_count=row[3]
        )
        for row in rows
    ]


@router.get("/heatmap/data", response_model=List[HeatmapPoint])
async def get_heatmap(
    west: float = Query(..., ge=-180, le=180),
    south: float = Query(..., ge=-90, le=90),
    east: float = Query(..., ge=-180, le=180),
    north: float = Query(..., ge=-90, le=90),
    hours: int = Query(24, ge=1, le=168),
    db: Annotated[AsyncSession, Depends(get_db)]
):
    """Get heatmap data for the specified bounding box."""
    from sqlalchemy import text
    
    query = text("""
        SELECT * FROM get_heatmap_data(:west, :south, :east, :north, :hours)
    """)
    
    result = await db.execute(
        query,
        {"west": west, "south": south, "east": east, "north": north, "hours": hours}
    )
    rows = result.fetchall()
    
    return [
        HeatmapPoint(
            lat=row[0],
            lng=row[1],
            intensity=row[2],
            event_count=row[3]
        )
        for row in rows
    ]
