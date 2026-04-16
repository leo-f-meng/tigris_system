# Shipment Tracking

A logistics backend that ingests shipment events from CDC, sensor, and document sources, resolves conflicting data using field-specific rules, and exposes a query API for current shipment state.

## Prerequisites

- Python 3.11+
- [uv](https://github.com/astral-sh/uv)
- [Docker](https://www.docker.com/) (for MongoDB and Kafka)

## Setup

```bash
uv venv
uv pip install -r requirements.txt
```

## Running

**1. Start MongoDB and Kafka**

```bash
docker compose up -d
```

This starts MongoDB on `localhost:27017` and Kafka on `localhost:9092`. Your app runs locally and connects to these services.

**2. Start the API server**

```bash
uv run uvicorn main:app --reload
```

The Kafka consumer starts automatically as a background thread when the server starts.

**3. Stop infrastructure**

```bash
docker compose down
```

## API

| Method | Endpoint           | Description                                                                       |
| ------ | ------------------ | --------------------------------------------------------------------------------- |
| POST   | `/ingest/cdc`      | Ingest a CDC event                                                                |
| POST   | `/ingest/sensor`   | Ingest a sensor reading                                                           |
| POST   | `/ingest/document` | Ingest a parsed document                                                          |
| GET    | `/shipments/{id}`  | Get resolved state for a shipment                                                 |
| GET    | `/shipments`       | List shipments (filters: `status`, `carrier`, `has_conflicts`, `limit`, `offset`) |

## System Tests

> Run these after `docker compose up -d && uv run uvicorn main:app --reload`.
> The consumer processes events asynchronously — add a short `sleep 1` between ingestion and query if needed.

### Happy path — shipment lifecycle

```bash
# 1. CDC creates shipment: CREATED
curl -s -X POST http://localhost:8000/ingest/cdc \
  -H "Content-Type: application/json" \
  -d '{"shipment_id": "shp_001", "payload": {"event_time": "2026-04-15T08:00:00+00:00", "status": "CREATED", "carrier": "DHL"}}'

# 2. CDC advances status to SHIPPED
curl -s -X POST http://localhost:8000/ingest/cdc \
  -H "Content-Type: application/json" \
  -d '{"shipment_id": "shp_001", "payload": {"event_time": "2026-04-15T10:00:00+00:00", "status": "SHIPPED", "carrier": "DHL"}}'

# 3. Sensor reports GPS location mid-transit
curl -s -X POST http://localhost:8000/ingest/sensor \
  -H "Content-Type: application/json" \
  -d '{"shipment_id": "shp_001", "payload": {"event_time": "2026-04-15T12:00:00+00:00", "lat": 51.5074, "lng": -0.1278}}'

# 4. Document updates estimated delivery
curl -s -X POST http://localhost:8000/ingest/document \
  -H "Content-Type: application/json" \
  -d '{"shipment_id": "shp_001", "payload": {"event_time": "2026-04-15T13:00:00+00:00", "estimated_delivery": "2026-04-16T14:00:00+00:00"}}'

sleep 1

# 5. Query — expect status=SHIPPED, carrier=DHL, location set, estimated_delivery set
curl -s http://localhost:8000/shipments/shp_001 | python3 -m json.tool
```

---

### Edge case 1 — sensor updates location, but CDC wins on carrier (source authority)

```bash
# CDC sets carrier=DHL at T=10:00
curl -s -X POST http://localhost:8000/ingest/cdc \
  -H "Content-Type: application/json" \
  -d '{"shipment_id": "shp_002", "payload": {"event_time": "2026-04-15T10:00:00+00:00", "status": "IN_TRANSIT", "carrier": "DHL"}}'

# Sensor tries to set carrier=FedEx at T=12:00 (newer, but lower authority)
curl -s -X POST http://localhost:8000/ingest/sensor \
  -H "Content-Type: application/json" \
  -d '{"shipment_id": "shp_002", "payload": {"event_time": "2026-04-15T12:00:00+00:00", "lat": 51.5, "lng": -0.1, "carrier": "FedEx"}}'

sleep 1

# Query — carrier must still be DHL (CDC beats sensor on metadata regardless of timestamp)
curl -s http://localhost:8000/shipments/shp_002 | python3 -m json.tool
```

---

### Edge case 2 — backward status transition flagged as conflict

```bash
# CDC sets status to DELIVERED
curl -s -X POST http://localhost:8000/ingest/cdc \
  -H "Content-Type: application/json" \
  -d '{"shipment_id": "shp_003", "payload": {"event_time": "2026-04-15T14:00:00+00:00", "status": "DELIVERED", "carrier": "DHL"}}'

# Late CDC event tries to roll back to SHIPPED (backward transition)
curl -s -X POST http://localhost:8000/ingest/cdc \
  -H "Content-Type: application/json" \
  -d '{"shipment_id": "shp_003", "payload": {"event_time": "2026-04-15T15:00:00+00:00", "status": "SHIPPED", "carrier": "DHL"}}'

sleep 1

# Query — status must still be DELIVERED; active_conflict_ids must be non-empty
curl -s http://localhost:8000/shipments/shp_003 | python3 -m json.tool
```

---

### Edge case 3 — sensor reports location after DELIVERED (status/location mismatch conflict)

```bash
# CDC marks shipment as delivered
curl -s -X POST http://localhost:8000/ingest/cdc \
  -H "Content-Type: application/json" \
  -d '{"shipment_id": "shp_004", "payload": {"event_time": "2026-04-15T14:00:00+00:00", "status": "DELIVERED", "carrier": "UPS"}}'

# Sensor keeps reporting movement after delivery
curl -s -X POST http://localhost:8000/ingest/sensor \
  -H "Content-Type: application/json" \
  -d '{"shipment_id": "shp_004", "payload": {"event_time": "2026-04-15T15:00:00+00:00", "lat": 51.6, "lng": -0.2}}'

sleep 1

# Query — status=DELIVERED, active_conflict_ids non-empty (status_location_mismatch)
curl -s http://localhost:8000/shipments/shp_004 | python3 -m json.tool
```

---

### Edge case 4 — duplicate event is silently ignored (idempotency)

```bash
# Send the same event twice (identical shipment_id, source, event_time)
curl -s -X POST http://localhost:8000/ingest/cdc \
  -H "Content-Type: application/json" \
  -d '{"shipment_id": "shp_005", "payload": {"event_time": "2026-04-15T10:00:00+00:00", "status": "SHIPPED", "carrier": "DHL"}}'

curl -s -X POST http://localhost:8000/ingest/cdc \
  -H "Content-Type: application/json" \
  -d '{"shipment_id": "shp_005", "payload": {"event_time": "2026-04-15T10:00:00+00:00", "status": "SHIPPED", "carrier": "DHL"}}'

sleep 1

# Query — shipment exists exactly once, no errors
curl -s http://localhost:8000/shipments/shp_005 | python3 -m json.tool
```

---

### Edge case 5 — out-of-order event (old location reading arrives late)

```bash
# Sensor reports location at T=12:00 (current best)
curl -s -X POST http://localhost:8000/ingest/sensor \
  -H "Content-Type: application/json" \
  -d '{"shipment_id": "shp_006", "payload": {"event_time": "2026-04-15T12:00:00+00:00", "lat": 51.6, "lng": -0.2}}'

# Old sensor reading from T=10:00 arrives late (stale — should be ignored for location)
curl -s -X POST http://localhost:8000/ingest/sensor \
  -H "Content-Type: application/json" \
  -d '{"shipment_id": "shp_006", "payload": {"event_time": "2026-04-15T10:00:00+00:00", "lat": 51.4, "lng": -0.05}}'

sleep 1

# Query — location must be lat=51.6 (the newer reading), not lat=51.4
curl -s http://localhost:8000/shipments/shp_006 | python3 -m json.tool
```

---

### Query filters

```bash
# List all shipments with status=SHIPPED
curl -s "http://localhost:8000/shipments?status=SHIPPED" | python3 -m json.tool

# List shipments that have active conflicts
curl -s "http://localhost:8000/shipments?has_conflicts=true" | python3 -m json.tool

# Pagination — page 1 of 2
curl -s "http://localhost:8000/shipments?limit=3&offset=0" | python3 -m json.tool

# Query a shipment that does not exist — expect 404
curl -s -o /dev/null -w "%{http_code}" http://localhost:8000/shipments/does_not_exist
```

## Tests

```bash
uv run pytest tests/ -v
```

Tests use `mongomock` — no running infrastructure required.
