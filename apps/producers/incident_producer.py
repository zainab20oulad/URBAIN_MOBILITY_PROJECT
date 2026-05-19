import random
import time
import datetime
from typing import Dict, Any

from apps.producers.base_producer import BaseKafkaProducer
from data.synthetic.generators.incident_generator import IncidentGenerator
from apps.utils.logging_config import logger

SEND_INTERVAL_S = 5  # Check every 5 seconds for testing
INCIDENT_PROBABILITY = 1.0  # 100% chance for testing

def run_incident_producer():
    topic = "smart-mobility-incidents"
    producer = BaseKafkaProducer(topic)
    generator = IncidentGenerator(city_zones=5, roads_per_zone=10)

    try:
        while True:
            now = datetime.datetime.utcnow()

            if random.random() < INCIDENT_PROBABILITY:
                incident_event = generator.generate_incident(current_time=now)
                generator.incident_id_counter += 1

                producer.send_event(
                    event_type="traffic_incident",
                    data=incident_event,
                    key=str(incident_event["incident_id"]),
                )

            time.sleep(SEND_INTERVAL_S)

    except KeyboardInterrupt:
        logger.info("Incident producer interrupted by user")
    finally:
        producer.close()
        logger.info(f"Final stats: {producer.message_count} incident events sent, {producer.error_count} errors")

if __name__ == "__main__":
    run_incident_producer()