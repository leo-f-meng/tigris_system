from datetime import datetime
from typing import Any
from .base import BaseNormalizer
from ...models.event import RawEvent, NormalizedEvent, EventSource, Location

class SensorNormalizer(BaseNormalizer):
    def normalize(self, shipment_id: str, payload: dict[str, Any]) -> RawEvent:
        return RawEvent(
            shipment_id=shipment_id,
            source=EventSource.SENSOR,
            event_time=datetime.fromisoformat(payload["event_time"]),
            ingested_at=self._now(),
            raw_payload=payload,
            normalized=NormalizedEvent(
                location=Location(lat=payload["lat"], lng=payload["lng"]),
            ),
        )
