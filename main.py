import logging
import threading
from fastapi import FastAPI
from src.config import settings
from src.storage.mongo import MongoStorage
from src.ingestion.api import router as ingestion_router
from src.query.api import router as query_router, set_storage
from src.processor.consumer import run_consumer

logging.basicConfig(level=logging.INFO)
logger = logging.getLogger(__name__)

storage = MongoStorage(uri=settings.mongo_uri, db_name=settings.mongo_db)
set_storage(storage)

app = FastAPI(title="Tigris Shipment Tracking")
app.include_router(ingestion_router)
app.include_router(query_router)

@app.on_event("startup")
def start_consumer() -> None:
    thread = threading.Thread(target=run_consumer, args=(storage,), daemon=True)
    thread.start()
    logger.info("Kafka consumer thread started")
