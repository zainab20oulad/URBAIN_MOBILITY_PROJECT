import random
import time
import datetime
from typing import Dict, Any

from apps.producers.base_producer import BaseKafkaProducer
from data.synthetic.generators.bike_generator import BikeStationGenerator
from apps.utils.logging_config import logger

N_STATIONS = 50
SEND_INTERVAL_S = 60

def run_bike_producer():
    topic = "smart-mobility-bikes"
    producer = BaseKafkaProducer(topic)
    generator = BikeStationGenerator(station_count=N_STATIONS)

    try:
        while True:
            now = datetime.datetime.utcnow()

            for station_id in range(1, N_STATIONS + 1):
                station_event = generator.generate_station_update(
                    station_id=station_id,
                    current_time=now,
                )
                producer.send_event(
                    event_type="bike_station_update",
                    data=station_event,
                    key=str(station_id),
                )

            time.sleep(SEND_INTERVAL_S)

    except KeyboardInterrupt:
        logger.info("Bike producer interrupted by user")
    finally:
        producer.close()
        logger.info(f"Final stats: {producer.message_count} sent, {producer.error_count} errors")

if __name__ == "__main__":
    run_bike_producer()