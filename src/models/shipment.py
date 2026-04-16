from datetime import datetime
from typing import Optional, List
from pydantic import BaseModel
from .event import Location, EventSource


class ResolutionSource(BaseModel):
    source: EventSource
    event_time: datetime


class Conflict(BaseModel):
    conflict_id: str
    shipment_id: str
    type: str
    detail: str
    detected_at: datetime
    resolved_at: Optional[datetime] = None
    resolved_by: Optional[str] = None


class ShipmentState(BaseModel):
    shipment_id: str
    status: Optional[str] = None
    location: Optional[Location] = None
    carrier: Optional[str] = None
    estimated_delivery: Optional[datetime] = None
    resolved_status_from: Optional[ResolutionSource] = None
    resolved_location_from: Optional[ResolutionSource] = None
    resolved_carrier_from: Optional[ResolutionSource] = None
    resolved_estimated_delivery_from: Optional[ResolutionSource] = None
    updated_at: datetime
    active_conflict_ids: List[str] = []
