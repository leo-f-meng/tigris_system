import json
import logging
from typing import Any
from fastapi import APIRouter, HTTPException
from pydantic import BaseModel
from confluent_kafka import Producer
from ..config import settings

router = APIRouter(prefix="/ingest", tags=["ingestion"])
logger = logging.getLogger(__name__)

_producer: Producer | None = None

def _get_producer() -> Producer:
    global _producer
    if _producer is None:
        _producer = Producer({"bootstrap.servers": settings.kafka_brokers})
    return _producer

class IngestRequest(BaseModel):
    shipment_id: str
    payload: dict[str, Any]

def _publish(source: str, request: IngestRequest) -> None:
    message = json.dumps({
        "source": source,
        "shipment_id": request.shipment_id,
        "payload": request.payload,
    }).encode()
    producer = _get_producer()
    producer.produce(
        settings.kafka_topic,
        key=request.shipment_id.encode(),
        value=message,
    )
    producer.flush()

@router.post("/cdc", status_code=202)
def ingest_cdc(request: IngestRequest) -> dict:
    try:
        _publish("cdc", request)
        return {"status": "accepted"}
    except Exception:
        logger.exception("Failed to publish CDC event")
        raise HTTPException(status_code=500, detail="Failed to publish event")

@router.post("/sensor", status_code=202)
def ingest_sensor(request: IngestRequest) -> dict:
    try:
        _publish("sensor", request)
        return {"status": "accepted"}
    except Exception:
        logger.exception("Failed to publish sensor event")
        raise HTTPException(status_code=500, detail="Failed to publish event")

@router.post("/document", status_code=202)
def ingest_document(request: IngestRequest) -> dict:
    try:
        _publish("document", request)
        return {"status": "accepted"}
    except Exception:
        logger.exception("Failed to publish document event")
        raise HTTPException(status_code=500, detail="Failed to publish event")
