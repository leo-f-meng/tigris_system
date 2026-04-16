import pytest
import mongomock
from datetime import datetime, timezone, timedelta
from src.models.event import EventSource, NormalizedEvent, RawEvent, Location
from src.models.shipment import ShipmentState, ResolutionSource

T0 = datetime(2026, 4, 15, 10, 0, 0, tzinfo=timezone.utc)
T1 = T0 + timedelta(hours=1)

@pytest.fixture
def mock_mongo():
    client = mongomock.MongoClient()
    db = client["test"]
    from src.storage.mongo import MongoStorage
    return MongoStorage(db=db)

@pytest.fixture
def sample_cdc_event():
    return RawEvent(
        shipment_id="shp_001",
        source=EventSource.CDC,
        event_time=T0,
        ingested_at=T0,
        raw_payload={"status": "SHIPPED"},
        normalized=NormalizedEvent(status="SHIPPED", carrier="DHL"),
    )

@pytest.fixture
def sample_sensor_event():
    return RawEvent(
        shipment_id="shp_001",
        source=EventSource.SENSOR,
        event_time=T1,
        ingested_at=T1,
        raw_payload={"lat": 51.5, "lng": -0.1},
        normalized=NormalizedEvent(location=Location(lat=51.5, lng=-0.1)),
    )

@pytest.fixture
def sample_state():
    return ShipmentState(
        shipment_id="shp_001",
        status="SHIPPED",
        carrier="DHL",
        resolved_status_from=ResolutionSource(source=EventSource.CDC, event_time=T0),
        updated_at=T0,
    )
