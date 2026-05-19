import random
import time
import datetime
from typing import Dict, Any

from apps.producers.base_producer import BaseKafkaProducer
from data.synthetic.generators.traffic_generator import TrafficGenerator
from apps.utils.logging_config import logger

# Simulated city configuration
N_ZONES = 5
SEND_INTERVAL_S = 5 # 10s per update

def run_traffic_producer():
    topic = "smart-mobility-traffic"
    producer = BaseKafkaProducer(topic)
    generator = TrafficGenerator(n_zones=N_ZONES)

    try:
        while True:
            now = datetime.datetime.utcnow()
            event_batch = []

            for zone_id in range(1, N_ZONES + 1):
                traffic_event: Dict[str, Any] = generator.generate_zone_traffic(
                    zone_id=zone_id,
                    current_time=now,
                )
                # Send one by one so each can be partitioned by zone_id
                producer.send_event(
                    event_type="traffic_flow",
                    data=traffic_event,
                    key=str(zone_id),
                )

            # Let the producer batch internally
            time.sleep(SEND_INTERVAL_S)

    except KeyboardInterrupt:
        logger.info("Traffic producer interrupted by user")
    finally:
        producer.close()
        logger.info(f"Final stats: {producer.message_count} sent, {producer.error_count} errors")

if __name__ == "__main__":
    run_traffic_producer()