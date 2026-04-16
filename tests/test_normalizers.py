from datetime import datetime, timezone
from src.ingestion.normalizers.cdc import CdcNormalizer
from src.ingestion.normalizers.sensor import SensorNormalizer
from src.ingestion.normalizers.document import DocumentNormalizer
from src.models.event import EventSource

def test_cdc_normalizer_status_and_carrier():
    normalizer = CdcNormalizer()
    payload = {
        "event_time": "2026-04-15T10:00:00+00:00",
        "status": "SHIPPED",
        "carrier": "DHL",
    }
    event = normalizer.normalize("shp_001", payload)
    assert event.shipment_id == "shp_001"
    assert event.source == EventSource.CDC
    assert event.normalized.status == "SHIPPED"
    assert event.normalized.carrier == "DHL"
    assert event.normalized.location is None

def test_sensor_normalizer_location():
    normalizer = SensorNormalizer()
    payload = {
        "event_time": "2026-04-15T10:30:00+00:00",
        "lat": 51.5074,
        "lng": -0.1278,
    }
    event = normalizer.normalize("shp_001", payload)
    assert event.source == EventSource.SENSOR
    assert event.normalized.location.lat == 51.5074
    assert event.normalized.location.lng == -0.1278
    assert event.normalized.status is None

def test_document_normalizer_carrier_and_status():
    normalizer = DocumentNormalizer()
    payload = {
        "event_time": "2026-04-15T09:00:00+00:00",
        "status": "SHIPPED",
        "carrier": "FedEx",
    }
    event = normalizer.normalize("shp_001", payload)
    assert event.source == EventSource.DOCUMENT
    assert event.normalized.status == "SHIPPED"
    assert event.normalized.carrier == "FedEx"

def test_cdc_raw_payload_preserved():
    normalizer = CdcNormalizer()
    payload = {"event_time": "2026-04-15T10:00:00+00:00", "status": "SHIPPED", "extra_field": "value"}
    event = normalizer.normalize("shp_001", payload)
    assert event.raw_payload == payload
