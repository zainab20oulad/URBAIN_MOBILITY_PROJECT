import json
from typing import Dict, Any
import logging
logger = logging.getLogger(__name__)
from apps.consumers.base_consumer import BaseKafkaConsumer, ConsumerConfig

class BikeConsumer(BaseKafkaConsumer):
    def __init__(self, config: ConsumerConfig = None):
        super().__init__(
            topic="smart-mobility-bikes",
            group_id=config.group_id if config else "smart-mobility-bikes",
        )

    def validate_event(self, event: Dict[str, Any]) -> bool:
        required = {
            "station_id",
            "timestamp",
            "available_bikes",
            "available_docks",
            "capacity",
            "inflow_per_hour",
            "outflow_per_hour",
        }
        return super().validate_event(event) and all(k in event for k in required)

    def _process_event(self, event: Dict[str, Any]) -> None:
        logger.info(
            f"Bike [station {event['station_id']}]: "
            f"available={event['available_bikes']}/{event['capacity']}, "
            f"inflow={event['inflow_per_hour']}, "
            f"outflow={event['outflow_per_hour']}, "
            f"zone={event.get('station_zone', '?')}"
        )
        # Format for downstream (Spark / logging / DB)
        # print(f"BIKE|{json.dumps(event)}")

def run_bike_consumer(max_messages: int = None):
    consumer = BikeConsumer()
    consumer.consume(max_messages=max_messages)

if __name__ == "__main__":
    run_bike_consumer()