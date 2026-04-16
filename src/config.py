from pydantic_settings import BaseSettings

class Settings(BaseSettings):
    mongo_uri: str = "mongodb://localhost:27017"
    mongo_db: str = "tigris"
    kafka_brokers: str = "localhost:9092"
    kafka_topic: str = "shipment.events"
    kafka_group_id: str = "shipment-processor"
    location_staleness_hours: int = 6

settings = Settings()
