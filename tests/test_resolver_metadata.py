from datetime import datetime, timezone, timedelta
from src.models.event import EventSource, NormalizedEvent, RawEvent
from src.models.shipment import ShipmentState, ResolutionSource
from src.processor.resolver.metadata import resolve_metadata

def _make_event(carrier: str, source: EventSource, event_time: datetime) -> RawEvent:
    return RawEvent(
        shipment_id="shp_001",
        source=source,
        event_time=event_time,
        ingested_at=event_time,
        raw_payload={},
        normalized=NormalizedEvent(carrier=carrier),
    )

def _make_state(carrier: str, source: EventSource, event_time: datetime) -> ShipmentState:
    return ShipmentState(
        shipment_id="shp_001",
        carrier=carrier,
        resolved_carrier_from=ResolutionSource(source=source, event_time=event_time),
        updated_at=event_time,
    )

T0 = datetime(2026, 4, 15, 10, 0, 0, tzinfo=timezone.utc)
T1 = T0 + timedelta(hours=1)

def test_no_current_carrier_incoming_wins():
    event = _make_event("DHL", EventSource.CDC, T0)
    result = resolve_metadata(None, event)
    assert result.carrier == "DHL"

def test_cdc_beats_sensor_regardless_of_time():
    current = _make_state("DHL", EventSource.CDC, T0)
    event = _make_event("FedEx", EventSource.SENSOR, T1)
    result = resolve_metadata(current, event)
    assert result.carrier is None  # sensor loses to CDC

def test_document_beats_sensor():
    current = _make_state("DHL", EventSource.SENSOR, T0)
    event = _make_event("FedEx", EventSource.DOCUMENT, T1)
    result = resolve_metadata(current, event)
    assert result.carrier == "FedEx"

def test_same_source_newer_event_time_wins():
    current = _make_state("DHL", EventSource.CDC, T0)
    event = _make_event("FedEx", EventSource.CDC, T1)
    result = resolve_metadata(current, event)
    assert result.carrier == "FedEx"

def test_same_source_older_event_time_rejected():
    current = _make_state("DHL", EventSource.CDC, T1)
    event = _make_event("FedEx", EventSource.CDC, T0)
    result = resolve_metadata(current, event)
    assert result.carrier is None
