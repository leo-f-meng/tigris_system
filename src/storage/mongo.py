from typing import Optional, Any
from pymongo import MongoClient, ASCENDING
from pymongo.errors import DuplicateKeyError
from ..models.event import RawEvent
from ..models.shipment import ShipmentState, Conflict


class MongoStorage:
    def __init__(self, uri: str = None, db_name: str = None, db: Any = None):
        if db is not None:
            self._db = db
        else:
            self._client = MongoClient(uri)
            self._db = self._client[db_name]
        self._ensure_indexes()

    def _ensure_indexes(self) -> None:
        self._db.shipments.create_index([("status", ASCENDING)])
        self._db.shipments.create_index([("updated_at", ASCENDING)])
        self._db.shipment_conflicts.create_index([("shipment_id", ASCENDING)])

    def write_event(self, event: RawEvent) -> bool:
        """Insert into immutable event log. Returns False if duplicate."""
        doc = event.model_dump()
        doc["_id"] = event.event_id
        try:
            self._db.events.insert_one(doc)
            return True
        except DuplicateKeyError:
            return False

    def get_shipment(self, shipment_id: str) -> Optional[ShipmentState]:
        doc = self._db.shipments.find_one({"_id": shipment_id})
        if not doc:
            return None
        doc["shipment_id"] = doc.pop("_id")
        return ShipmentState(**doc)

    def upsert_shipment(self, state: ShipmentState) -> None:
        doc = state.model_dump(exclude={"shipment_id"})
        self._db.shipments.update_one(
            {"_id": state.shipment_id},
            {"$set": doc},
            upsert=True,
        )

    def write_conflict(self, conflict: Conflict) -> None:
        doc = conflict.model_dump()
        doc["_id"] = conflict.conflict_id
        self._db.shipment_conflicts.insert_one(doc)
        self._db.shipments.update_one(
            {"_id": conflict.shipment_id},
            {"$addToSet": {"active_conflict_ids": conflict.conflict_id}},
        )

    def list_shipments(
        self,
        status: Optional[str] = None,
        carrier: Optional[str] = None,
        has_conflicts: Optional[bool] = None,
        limit: int = 20,
        offset: int = 0,
    ) -> tuple[list[ShipmentState], int]:
        query: dict = {}
        if status:
            query["status"] = status
        if carrier:
            query["carrier"] = carrier
        if has_conflicts is True:
            query["active_conflict_ids"] = {"$ne": []}
        elif has_conflicts is False:
            query["active_conflict_ids"] = []

        total = self._db.shipments.count_documents(query)
        docs = list(self._db.shipments.find(query).skip(offset).limit(limit))
        states = []
        for doc in docs:
            doc["shipment_id"] = doc.pop("_id")
            states.append(ShipmentState(**doc))
        return states, total
