from typing import Optional
from fastapi import APIRouter, HTTPException, Query
from ..storage.mongo import MongoStorage

router = APIRouter(prefix="/shipments", tags=["query"])

_storage: Optional[MongoStorage] = None

def set_storage(storage: MongoStorage) -> None:
    global _storage
    _storage = storage

def _require_storage() -> MongoStorage:
    if _storage is None:
        raise HTTPException(status_code=503, detail="Storage not initialised")
    return _storage

@router.get("/{shipment_id}")
def get_shipment(shipment_id: str) -> dict:
    state = _require_storage().get_shipment(shipment_id)
    if not state:
        raise HTTPException(status_code=404, detail="Shipment not found")
    return state.model_dump()

@router.get("")
def list_shipments(
    status: Optional[str] = Query(None),
    carrier: Optional[str] = Query(None),
    has_conflicts: Optional[bool] = Query(None),
    limit: int = Query(20, ge=1, le=100),
    offset: int = Query(0, ge=0),
) -> dict:
    storage = _require_storage()
    items, total = storage.list_shipments(
        status=status,
        carrier=carrier,
        has_conflicts=has_conflicts,
        limit=limit,
        offset=offset,
    )
    return {
        "items": [item.model_dump() for item in items],
        "total": total,
        "limit": limit,
        "offset": offset,
    }
