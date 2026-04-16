from datetime import datetime, timezone, timedelta
from src.models.event import EventSource, NormalizedEvent, RawEvent
from src.models.shipment import ShipmentState, ResolutionSource
from src.processor.resolver.status import resolve_status


def _make_event(status: str, source: EventSource, event_time: datetime) -> RawEvent:
    return RawEvent(
        shipment_id="shp_001",
        source=source,
        event_time=event_time,
        ingested_at=event_time,
        raw_payload={},
        normalized=NormalizedEvent(status=status),
    )


def _make_state(status: str, source: EventSource, event_time: datetime) -> ShipmentState:
    return ShipmentState(
        shipment_id="shp_001",
        status=status,
        resolved_status_from=ResolutionSource(source=source, event_time=event_time),
        updated_at=event_time,
    )


T0 = datetime(2026, 4, 15, 10, 0, 0, tzinfo=timezone.utc)
T1 = T0 + timedelta(hours=1)


def test_no_current_state_incoming_wins():
    event = _make_event("SHIPPED", EventSource.CDC, T0)
    result = resolve_status(None, event)
    assert result.new_status == "SHIPPED"
    assert result.is_conflict is False


def test_valid_forward_transition_newer_timestamp_wins():
    current = _make_state("SHIPPED", EventSource.CDC, T0)
    event = _make_event("IN_TRANSIT", EventSource.SENSOR, T1)
    result = resolve_status(current, event)
    assert result.new_status == "IN_TRANSIT"
    assert result.is_conflict is False


def test_valid_forward_transition_older_timestamp_rejected():
    current = _make_state("IN_TRANSIT", EventSource.CDC, T1)
    event = _make_event("OUT_FOR_DELIVERY", EventSource.SENSOR, T0)
    result = resolve_status(current, event)
    assert result.new_status is None
    assert result.is_conflict is False


def test_backward_transition_flagged_as_conflict():
    current = _make_state("DELIVERED", EventSource.CDC, T1)
    event = _make_event("SHIPPED", EventSource.CDC, T1)
    result = resolve_status(current, event)
    assert result.new_status is None
    assert result.is_conflict is True


def test_same_timestamp_higher_priority_source_wins():
    current = _make_state("SHIPPED", EventSource.SENSOR, T0)
    event = _make_event("IN_TRANSIT", EventSource.CDC, T0)
    result = resolve_status(current, event)
    assert result.new_status == "IN_TRANSIT"


def test_same_timestamp_lower_priority_source_rejected():
    current = _make_state("SHIPPED", EventSource.CDC, T0)
    event = _make_event("IN_TRANSIT", EventSource.SENSOR, T0)
    result = resolve_status(current, event)
    assert result.new_status is None
