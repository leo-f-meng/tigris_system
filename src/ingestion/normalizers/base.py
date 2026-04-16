from abc import ABC, abstractmethod
from datetime import datetime, timezone
from typing import Any
from ...models.event import RawEvent

class BaseNormalizer(ABC):
    @abstractmethod
    def normalize(self, shipment_id: str, payload: dict[str, Any]) -> RawEvent:
        pass

    def _now(self) -> datetime:
        return datetime.now(timezone.utc)
