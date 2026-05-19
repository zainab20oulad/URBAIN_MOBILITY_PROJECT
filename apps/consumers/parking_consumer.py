import json
from typing import Dict, Any
import logging
logger = logging.getLogger(__name__)
from apps.consumers.base_consumer import BaseKafkaConsumer, ConsumerConfig

class ParkingConsumer(BaseKafkaConsumer):
    def __init__(self, config: ConsumerConfig = None):
        super().__init__(
            topic="smart-mobility-parking",
            group_id=config.group_id if config else "smart-mobility-parking",
        )

    def validate_event(self, event: Dict[str, Any]) -> bool:
        required = {
            "zone_id",
            "timestamp",
            "zone_type",
            "capacity",
            "occupied_spaces",
            "occupancy_rate",
        }
        return super().validate_event(event) and all(k in event for k in required)

    def _process_event(self, event: Dict[str, Any]) -> None:
        logger.info(
            f"Parking [zone {event['zone_id']}, {event['zone_type']}] "
            f"occupancy={event['occupancy_rate']:.3f} "
            f"({event['occupied_spaces']}/{event['capacity']})"
        )
        # print(f"PARK|{json.dumps(event)}")

def run_parking_consumer(max_messages: int = None):
    consumer = ParkingConsumer()
    consumer.consume(max_messages=max_messages)

if __name__ == "__main__":
    run_parking_consumer()