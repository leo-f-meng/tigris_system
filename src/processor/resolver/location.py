from dataclasses import dataclass
from typing import Optional
from ...models.event import RawEvent, Location
from ...models.shipment import ShipmentState, ResolutionSource

@dataclass
class LocationResolutionResult:
    new_location: Optional[Location]
    resolution_source: Optional[ResolutionSource]

def resolve_location(
    current: Optional[ShipmentState],
    incoming: RawEvent,
) -> LocationResolutionResult:
    incoming_location = incoming.normalized.location
    if not incoming_location:
        return LocationResolutionResult(None, None)

    resolution_source = ResolutionSource(source=incoming.source, event_time=incoming.event_time)

    if not current or not current.location or not current.resolved_location_from:
        return LocationResolutionResult(incoming_location, resolution_source)

    if incoming.event_time > current.resolved_location_from.event_time:
        return LocationResolutionResult(incoming_location, resolution_source)

    return LocationResolutionResult(None, None)
