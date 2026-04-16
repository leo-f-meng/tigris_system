import uuid
import logging
from datetime import datetime, timezone
from typing import Optional


def _ensure_utc(dt: datetime) -> datetime:
    if dt.tzinfo is None:
        return dt.replace(tzinfo=timezone.utc)
    return dt
from ..models.event import RawEvent, EventSource
from ..models.shipment import ShipmentState, Conflict
from ..storage.mongo import MongoStorage
from .resolver.status import resolve_status
from .resolver.location import resolve_location
from .resolver.metadata import resolve_metadata

logger = logging.getLogger(__name__)

class EventProcessor:
    def __init__(self, storage: MongoStorage):
        self._storage = storage

    def process(self, event: RawEvent) -> None:
        inserted = self._storage.write_event(event)
        if not inserted:
            logger.info(f"Duplicate event ignored: {event.event_id}")
            return

        current = self._storage.get_shipment(event.shipment_id)
        now = datetime.now(timezone.utc)
        updates: dict = {}

        # Resolve status
        status_result = resolve_status(current, event)
        if status_result.is_conflict:
            self._write_conflict(
                event, "backward_status_transition",
                f"Incoming {event.normalized.status} is a backward transition "
                f"from current {current.status if current else None}",
            )
        elif status_result.new_status is not None:
            updates["status"] = status_result.new_status
            updates["resolved_status_from"] = status_result.resolution_source

        # Resolve location
        location_result = resolve_location(current, event)
        if location_result.new_location is not None:
            updates["location"] = location_result.new_location
            updates["resolved_location_from"] = location_result.resolution_source

        # Resolve metadata
        metadata_result = resolve_metadata(current, event)
        if metadata_result.carrier is not None:
            updates["carrier"] = metadata_result.carrier
            updates["resolved_carrier_from"] = metadata_result.carrier_resolution_source
        if metadata_result.estimated_delivery is not None:
            updates["estimated_delivery"] = metadata_result.estimated_delivery
            updates["resolved_estimated_delivery_from"] = metadata_result.estimated_delivery_resolution_source

        if not updates:
            return

        updates["updated_at"] = now

        if current:
            new_state = current.model_copy(update=updates)
        else:
            new_state = ShipmentState(shipment_id=event.shipment_id, **updates)

        # Detect logical conflict: sensor still reporting location after DELIVERED
        self._detect_status_location_mismatch(new_state, event)

        self._storage.upsert_shipment(new_state)

    def _detect_status_location_mismatch(self, state: ShipmentState, event: RawEvent) -> None:
        if (
            state.status == "DELIVERED"
            and event.source == EventSource.SENSOR
            and event.normalized.location is not None
            and state.resolved_status_from is not None
            and _ensure_utc(event.event_time) > _ensure_utc(state.resolved_status_from.event_time)
        ):
            self._write_conflict(
                event, "status_location_mismatch",
                f"Sensor reporting location at {event.event_time} after DELIVERED "
                f"was recorded at {state.resolved_status_from.event_time}",
            )

    def _write_conflict(self, event: RawEvent, conflict_type: str, detail: str) -> None:
        conflict = Conflict(
            conflict_id=str(uuid.uuid4()),
            shipment_id=event.shipment_id,
            type=conflict_type,
            detail=detail,
            detected_at=datetime.now(timezone.utc),
        )
        self._storage.write_conflict(conflict)
        logger.warning(f"Conflict {conflict_type} for shipment {event.shipment_id}")
