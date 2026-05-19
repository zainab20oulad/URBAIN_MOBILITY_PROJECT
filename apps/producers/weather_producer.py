import random
import time
import datetime
from typing import Dict, Any

from apps.producers.base_producer import BaseKafkaProducer
from data.synthetic.generators.weather_generator import WeatherGenerator
from apps.utils.logging_config import logger

SEND_INTERVAL_S = 100

def run_weather_producer():
    topic = "smart-mobility-weather"
    producer = BaseKafkaProducer(topic)
    generator = WeatherGenerator(cities=["Fes", "Casablanca", "Marrakech"])

    try:
        while True:
            now = datetime.datetime.utcnow()

            for city in generator.cities:
                weather_event = generator.generate_city_weather(
                    city=city,
                    current_time=now,
                )
                producer.send_event(
                    event_type="weather_observation",
                    data=weather_event,
                    key=city,
                )

            time.sleep(SEND_INTERVAL_S)

    except KeyboardInterrupt:
        logger.info("Weather producer interrupted by user")
    finally:
        producer.close()
        logger.info(f"Final stats: {producer.message_count} sent, {producer.error_count} errors")

if __name__ == "__main__":
    run_weather_producer()