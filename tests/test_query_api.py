# tests/test_query_api.py
import mongomock
import pytest
from unittest.mock import patch
from datetime import datetime, timezone
from fastapi.testclient import TestClient
from src.models.event import EventSource
from src.models.shipment import ShipmentState, ResolutionSource

T0 = datetime(2026, 4, 15, 10, 0, 0, tzinfo=timezone.utc)

@pytest.fixture
def client(mock_mongo):
    from fastapi import FastAPI
    from src.query.api import router, set_storage
    set_storage(mock_mongo)
    app = FastAPI()
    app.include_router(router)
    return TestClient(app)

@pytest.fixture
def seeded_client(client, mock_mongo):
    state = ShipmentState(
        shipment_id="shp_001",
        status="SHIPPED",
        carrier="DHL",
        resolved_status_from=ResolutionSource(source=EventSource.CDC, event_time=T0),
        updated_at=T0,
    )
    mock_mongo.upsert_shipment(state)
    return client

def test_get_existing_shipment(seeded_client):
    response = seeded_client.get("/shipments/shp_001")
    assert response.status_code == 200
    data = response.json()
    assert data["shipment_id"] == "shp_001"
    assert data["status"] == "SHIPPED"
    assert data["carrier"] == "DHL"

def test_get_missing_shipment(client):
    response = client.get("/shipments/does_not_exist")
    assert response.status_code == 404

def test_list_shipments_no_filter(seeded_client):
    response = seeded_client.get("/shipments")
    assert response.status_code == 200
    data = response.json()
    assert data["total"] == 1
    assert len(data["items"]) == 1

def test_list_shipments_status_filter(seeded_client, mock_mongo):
    other = ShipmentState(
        shipment_id="shp_002",
        status="DELIVERED",
        updated_at=T0,
    )
    mock_mongo.upsert_shipment(other)
    response = seeded_client.get("/shipments?status=SHIPPED")
    assert response.status_code == 200
    data = response.json()
    assert data["total"] == 1
    assert data["items"][0]["shipment_id"] == "shp_001"

def test_list_shipments_pagination(seeded_client, mock_mongo):
    for i in range(2, 6):
        mock_mongo.upsert_shipment(ShipmentState(shipment_id=f"shp_00{i}", status="SHIPPED", updated_at=T0))
    response = seeded_client.get("/shipments?limit=2&offset=0")
    data = response.json()
    assert data["total"] == 5
    assert len(data["items"]) == 2
