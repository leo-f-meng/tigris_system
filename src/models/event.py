from enum import Enum
from datetime import datetime
from typing import Optional, Any
from pydantic import BaseModel


class EventSource(str, Enum):
    CDC = "cdc"
    SENSOR = "sensor"
    DOCUMENT = "document"


# Lower number = higher priority
SOURCE_PRIORITY: dict[str, int] = {
    EventSource.CDC: 1,
    EventSource.SENSOR: 2,
    EventSource.DOCUMENT: 3,
}

# For metadata fields: CDC and document preferred over sensor
METADATA_SOURCE_PRIORITY: dict[str, int] = {
    EventSource.CDC: 1,
    EventSource.DOCUMENT: 2,
    EventSource.SENSOR: 3,
}


class Location(BaseModel):
    lat: float
    lng: float


class NormalizedEvent(BaseModel):
    status: Optional[str] = None
    location: Optional[Location] = None
    carrier: Optional[str] = None
    estimated_delivery: Optional[datetime] = None


class RawEvent(BaseModel):
    shipment_id: str
    source: EventSource
    event_time: datetime
    ingested_at: datetime
    raw_payload: dict[str, Any]
    normalized: NormalizedEvent

    @property
    def event_id(self) -> str:
        # Note: this compound key has known limitations documented in design trade-offs.
        # Two sensor events at the same second, or a CDC correction with the same timestamp,
        # will collide. Production solution: caller-provided event_id or content hash.
        return f"{self.shipment_id}:{self.source.value}:{self.event_time.isoformat()}"
