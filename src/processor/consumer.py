import json
import logging
from confluent_kafka import Consumer, KafkaError
from ..config import settings
from ..models.event import EventSource
from ..ingestion.normalizers.cdc import CdcNormalizer
from ..ingestion.normalizers.sensor import SensorNormalizer
from ..ingestion.normalizers.document import DocumentNormalizer
from ..storage.mongo import MongoStorage
from .processor import EventProcessor

logger = logging.getLogger(__name__)

NORMALIZERS = {
    EventSource.CDC: CdcNormalizer(),
    EventSource.SENSOR: SensorNormalizer(),
    EventSource.DOCUMENT: DocumentNormalizer(),
}

def run_consumer(storage: MongoStorage) -> None:
    consumer = Consumer({
        "bootstrap.servers": settings.kafka_brokers,
        "group.id": settings.kafka_group_id,
        "auto.offset.reset": "earliest",
        "enable.auto.commit": False,
    })
    consumer.subscribe([settings.kafka_topic])
    processor = EventProcessor(storage)
    logger.info(f"Consumer subscribed to {settings.kafka_topic}")

    try:
        while True:
            msg = consumer.poll(timeout=1.0)
            if msg is None:
                continue
            if msg.error():
                if msg.error().code() == KafkaError._PARTITION_EOF:
                    continue
                logger.error(f"Kafka error: {msg.error()}")
                continue

            try:
                data = json.loads(msg.value())
                source = EventSource(data["source"])
                normalizer = NORMALIZERS[source]
                event = normalizer.normalize(data["shipment_id"], data["payload"])
                processor.process(event)
                consumer.commit(message=msg)
            except Exception:
                logger.exception("Failed to process message — offset not committed, will retry")
    finally:
        consumer.close()
