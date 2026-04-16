from datetime import datetime
from typing import Any
from .base import BaseNormalizer
from ...models.event import RawEvent, NormalizedEvent, EventSource

class DocumentNormalizer(BaseNormalizer):
    def normalize(self, shipment_id: str, payload: dict[str, Any]) -> RawEvent:
        estimated_delivery = None
        if payload.get("estimated_delivery"):
            estimated_delivery = datetime.fromisoformat(payload["estimated_delivery"])

        return RawEvent(
            shipment_id=shipment_id,
            source=EventSource.DOCUMENT,
            event_time=datetime.fromisoformat(payload["event_time"]),
            ingested_at=self._now(),
            raw_payload=payload,
            normalized=NormalizedEvent(
                status=payload.get("status"),
                carrier=payload.get("carrier"),
                estimated_delivery=estimated_delivery,
            ),
        )
