from datetime import datetime, timezone, timedelta
from src.models.event import EventSource, NormalizedEvent, RawEvent, Location
from src.models.shipment import ShipmentState, ResolutionSource
from src.processor.resolver.location import resolve_location

def _make_event(lat: float, lng: float, source: EventSource, event_time: datetime) -> RawEvent:
    return RawEvent(
        shipment_id="shp_001",
        source=source,
        event_time=event_time,
        ingested_at=event_time,
        raw_payload={},
        normalized=NormalizedEvent(location=Location(lat=lat, lng=lng)),
    )

def _make_state(lat: float, lng: float, source: EventSource, event_time: datetime) -> ShipmentState:
    return ShipmentState(
        shipment_id="shp_001",
        location=Location(lat=lat, lng=lng),
        resolved_location_from=ResolutionSource(source=source, event_time=event_time),
        updated_at=event_time,
    )

T0 = datetime(2026, 4, 15, 10, 0, 0, tzinfo=timezone.utc)
T1 = T0 + timedelta(minutes=30)

def test_no_current_location_incoming_wins():
    event = _make_event(51.5, -0.1, EventSource.SENSOR, T0)
    result = resolve_location(None, event)
    assert result.new_location.lat == 51.5
    assert result.resolution_source.source == EventSource.SENSOR

def test_newer_event_time_wins_regardless_of_source():
    current = _make_state(51.5, -0.1, EventSource.CDC, T0)
    event = _make_event(51.6, -0.2, EventSource.SENSOR, T1)
    result = resolve_location(current, event)
    assert result.new_location.lat == 51.6

def test_older_event_time_rejected():
    current = _make_state(51.6, -0.2, EventSource.SENSOR, T1)
    event = _make_event(51.5, -0.1, EventSource.CDC, T0)
    result = resolve_location(current, event)
    assert result.new_location is None

def test_no_location_in_event_returns_none():
    event = RawEvent(
        shipment_id="shp_001",
        source=EventSource.CDC,
        event_time=T1,
        ingested_at=T1,
        raw_payload={},
        normalized=NormalizedEvent(status="SHIPPED"),
    )
    result = resolve_location(None, event)
    assert result.new_location is None
