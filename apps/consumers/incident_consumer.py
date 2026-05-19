import json
from typing import Dict, Any
import logging
logger = logging.getLogger(__name__)
from pymongo import MongoClient
from apps.consumers.base_consumer import BaseKafkaConsumer, ConsumerConfig

class IncidentConsumer(BaseKafkaConsumer):
    def __init__(self, config: ConsumerConfig = None):
        super().__init__(
            topic="smart-mobility-incidents",
            group_id=config.group_id if config else "smart-mobility-incidents",
        )
        try:
            self.mongo_client = MongoClient("mongodb://root:admin123@localhost:27017/urban_mobility?authSource=admin")
            self.db = self.mongo_client.urban_mobility
            logger.info("Connected to MongoDB for IncidentConsumer")
        except Exception as e:
            logger.error(f"Failed to connect to MongoDB: {e}")
            self.db = None

    def validate_event(self, event: Dict[str, Any]) -> bool:
        required = {
            "incident_id",
            "timestamp",
            "zone_id",
            "incident_type",
            "start_time",
            "expected_duration_mins",
            "impact_factor",
        }
        return super().validate_event(event) and all(k in event for k in required)

    def _process_event(self, event: Dict[str, Any]) -> None:
        logger.info(
            f"Incident [{event['incident_type']}#{event['incident_id']}] "
            f"on zone {event['zone_id']}, duration={event['expected_duration_mins']}min, "
            f"impact={event['impact_factor']}"
        )
        if self.db is not None:
            try:
                self.db.incident_data.insert_one(event)
                logger.info(f"Saved incident #{event['incident_id']} to MongoDB")
            except Exception as e:
                logger.error(f"Error saving to MongoDB: {e}")

def run_incident_consumer(max_messages: int = None):
    consumer = IncidentConsumer()
    consumer.consume(max_messages=max_messages)

if __name__ == "__main__":
    run_incident_consumer()