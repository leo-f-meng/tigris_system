from datetime import datetime, timezone
from typing import Any
from .base import BaseNormalizer
from ...models.event import RawEvent, NormalizedEvent, EventSource, Location

class CdcNormalizer(BaseNormalizer):
    def normalize(self, shipment_id: str, payload: dict[str, Any]) -> RawEvent:
        location = None
        if payload.get("lat") is not None and payload.get("lng") is not None:
            location = Location(lat=payload["lat"], lng=payload["lng"])

        estimated_delivery = None
        if payload.get("estimated_delivery"):
            estimated_delivery = datetime.fromisoformat(payload["estimated_delivery"])

        return RawEvent(
            shipment_id=shipment_id,
            source=EventSource.CDC,
            event_time=datetime.fromisoformat(payload["event_time"]),
            ingested_at=self._now(),
            raw_payload=payload,
            normalized=NormalizedEvent(
                status=payload.get("status"),
                location=location,
                carrier=payload.get("carrier"),
                estimated_delivery=estimated_delivery,
            ),
        )
