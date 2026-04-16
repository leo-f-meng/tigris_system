from dataclasses import dataclass
from datetime import datetime, timezone
from typing import Optional, Any, Tuple


def _ensure_utc(dt: datetime) -> datetime:
    if dt.tzinfo is None:
        return dt.replace(tzinfo=timezone.utc)
    return dt
from ...models.event import RawEvent, EventSource, METADATA_SOURCE_PRIORITY
from ...models.shipment import ShipmentState, ResolutionSource

@dataclass
class MetadataUpdates:
    carrier: Optional[str] = None
    carrier_resolution_source: Optional[ResolutionSource] = None
    estimated_delivery: Optional[datetime] = None
    estimated_delivery_resolution_source: Optional[ResolutionSource] = None

def _resolve_field(
    incoming_value: Optional[Any],
    incoming_source: EventSource,
    incoming_event_time: datetime,
    current_resolution: Optional[ResolutionSource],
) -> Tuple[Optional[Any], Optional[ResolutionSource]]:
    if incoming_value is None:
        return None, None

    resolution_source = ResolutionSource(source=incoming_source, event_time=incoming_event_time)

    if current_resolution is None:
        return incoming_value, resolution_source

    incoming_priority = METADATA_SOURCE_PRIORITY.get(incoming_source, 99)
    current_priority = METADATA_SOURCE_PRIORITY.get(current_resolution.source, 99)

    if incoming_priority < current_priority:
        return incoming_value, resolution_source

    if incoming_priority == current_priority and _ensure_utc(incoming_event_time) > _ensure_utc(current_resolution.event_time):
        return incoming_value, resolution_source

    return None, None

def resolve_metadata(
    current: Optional[ShipmentState],
    incoming: RawEvent,
) -> MetadataUpdates:
    updates = MetadataUpdates()

    carrier, carrier_source = _resolve_field(
        incoming.normalized.carrier,
        incoming.source,
        incoming.event_time,
        current.resolved_carrier_from if current else None,
    )
    updates.carrier = carrier
    updates.carrier_resolution_source = carrier_source

    delivery, delivery_source = _resolve_field(
        incoming.normalized.estimated_delivery,
        incoming.source,
        incoming.event_time,
        current.resolved_estimated_delivery_from if current else None,
    )
    updates.estimated_delivery = delivery
    updates.estimated_delivery_resolution_source = delivery_source

    return updates
