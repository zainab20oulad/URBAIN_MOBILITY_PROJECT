import json
from typing import Dict, Any
import logging
logger = logging.getLogger(__name__)
from apps.consumers.base_consumer import BaseKafkaConsumer, ConsumerConfig

class WeatherConsumer(BaseKafkaConsumer):
    def __init__(self, config: ConsumerConfig = None):
        super().__init__(
            topic="smart-mobility-weather",
            group_id=config.group_id if config else "smart-mobility-weather",
        )

    def validate_event(self, event: Dict[str, Any]) -> bool:
        required = {
            "city",
            "timestamp",
            "temperature_celsius",
            "humidity_percent",
            "wind_speed_kmh",
            "condition",
            "precip_mm_per_hour",
        }
        return super().validate_event(event) and all(k in event for k in required)

    def _process_event(self, event: Dict[str, Any]) -> None:
        logger.info(
            f"Weather [{event['city']}]: temp={event['temperature_celsius']}°C, "
            f"humidity={event['humidity_percent']}%, "
            f"wind={event['wind_speed_kmh']} km/h, "
            f"condition={event['condition']}"
        )
        # print(f"WEATHER|{json.dumps(event)}")

def run_weather_consumer(max_messages: int = None):
    consumer = WeatherConsumer()
    consumer.consume(max_messages=max_messages)

if __name__ == "__main__":
    run_weather_consumer()