import json
from typing import Dict, Any
import logging
logger = logging.getLogger(__name__)
from apps.consumers.base_consumer import BaseKafkaConsumer, ConsumerConfig

class TrafficConsumer(BaseKafkaConsumer):
    def __init__(self, config: ConsumerConfig = None):
        super().__init__(
            topic="smart-mobility-traffic",
            group_id=config.group_id if config else "smart-mobility-traffic",
        )

    def validate_event(self, event: Dict[str, Any]) -> bool:
        required = {
            "zone_id",
            "timestamp",
            "traffic_volume",
            "avg_speed_kmh",
            "jam_factor",
            "capacity",
        }
        return super().validate_event(event) and all(k in event for k in required)

    def _process_event(self, event: Dict[str, Any]) -> None:
        logger.info(
            f"Traffic [zone {event['zone_id']}]: "
            f"volume={event['traffic_volume']}, "
            f"speed={event['avg_speed_kmh']:.2f}, "
            f"jam={event['jam_factor']:.3f}"
        )
        # For Spark: this JSON can be written to a stream or stored
        # print(f"TRAF|{json.dumps(event)}")

def run_traffic_consumer(max_messages: int = None):
    consumer = TrafficConsumer()
    consumer.consume(max_messages=max_messages)

if __name__ == "__main__":
    # Consumes forever unless max_messages is passed via CLI
    run_traffic_consumer()