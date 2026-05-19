import random
import time
import datetime
from typing import Dict, Any

from apps.producers.base_producer import BaseKafkaProducer
from data.synthetic.generators.parking_generator import ParkingZoneGenerator
from apps.utils.logging_config import logger

N_ZONES = 20
SEND_INTERVAL_S = 60  # 1 minute per update

def run_parking_producer():
    topic = "smart-mobility-parking"
    producer = BaseKafkaProducer(topic)
    generator = ParkingZoneGenerator(zone_count=N_ZONES)

    try:
        while True:
            now = datetime.datetime.utcnow()

            for zone_id in range(1, N_ZONES + 1):
                parking_event = generator.generate_zone_occupancy(
                    zone_id=zone_id,
                    current_time=now,
                )
                producer.send_event(
                    event_type="parking_occupancy",
                    data=parking_event,
                    key=str(zone_id),
                )

            time.sleep(SEND_INTERVAL_S)

    except KeyboardInterrupt:
        logger.info("Parking producer interrupted by user")
    finally:
        producer.close()
        logger.info(f"Final stats: {producer.message_count} sent, {producer.error_count} errors")

if __name__ == "__main__":
    run_parking_producer()