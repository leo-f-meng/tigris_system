from dataclasses import dataclass
from datetime import datetime, timezone
from typing import Optional
from ...models.event import RawEvent, SOURCE_PRIORITY
from ...models.shipment import ShipmentState, ResolutionSource
from ...models.status import ShipmentStatus, is_valid_transition, is_backward_transition


def _ensure_utc(dt: datetime) -> datetime:
    """Return a timezone-aware UTC datetime; naive datetimes are assumed UTC."""
    if dt.tzinfo is None:
        return dt.replace(tzinfo=timezone.utc)
    return dt


@dataclass
class StatusResolutionResult:
    new_status: Optional[str]
    resolution_source: Optional[ResolutionSource]
    is_conflict: bool


def resolve_status(
    current: Optional[ShipmentState],
    incoming: RawEvent,
) -> StatusResolutionResult:
    incoming_status_str = incoming.normalized.status
    if not incoming_status_str:
        return StatusResolutionResult(None, None, False)

    try:
        incoming_status = ShipmentStatus(incoming_status_str)
    except ValueError:
        return StatusResolutionResult(None, None, False)

    resolution_source = ResolutionSource(source=incoming.source, event_time=incoming.event_time)

    if not current or not current.status:
        return StatusResolutionResult(incoming_status_str, resolution_source, False)

    try:
        current_status = ShipmentStatus(current.status)
    except ValueError:
        return StatusResolutionResult(incoming_status_str, resolution_source, False)

    if current_status == incoming_status:
        return StatusResolutionResult(None, None, False)

    if is_backward_transition(current_status, incoming_status):
        return StatusResolutionResult(None, None, True)

    # Valid forward transition — compare event_time
    if not current.resolved_status_from:
        return StatusResolutionResult(incoming_status_str, resolution_source, False)

    current_event_time = _ensure_utc(current.resolved_status_from.event_time)
    incoming_event_time = _ensure_utc(incoming.event_time)

    if incoming_event_time > current_event_time:
        return StatusResolutionResult(incoming_status_str, resolution_source, False)

    if incoming_event_time == current_event_time:
        current_priority = SOURCE_PRIORITY.get(current.resolved_status_from.source, 99)
        incoming_priority = SOURCE_PRIORITY.get(incoming.source, 99)
        if incoming_priority < current_priority:
            return StatusResolutionResult(incoming_status_str, resolution_source, False)

    return StatusResolutionResult(None, None, False)
