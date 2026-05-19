"""
incident_pipeline.py
Consumes smart-mobility-incidents from Kafka,
classifies severity via NLP, stores in MongoDB incidents_data.

Run: py -3.10 -m apps.nlp.incident_pipeline
"""

import os
import json
import logging
from datetime import datetime
from pymongo import MongoClient
from kafka import KafkaConsumer

from apps.nlp.severity_classifier import classify_severity

logging.basicConfig(level=logging.INFO, format="%(asctime)s [%(levelname)s] %(message)s")
logger = logging.getLogger(__name__)


def get_mongo_client():
    user = os.getenv("MONGO_USERNAME", "admin")
    pwd  = os.getenv("MONGO_PASSWORD", "admin123")
    port = os.getenv("MONGO_PORT", "27017")
    db   = os.getenv("MONGO_DB_NAME", "urban_mobility")
    uri  = f"mongodb://{user}:{pwd}@localhost:{port}/{db}?authSource=admin&directConnection=true"
    return MongoClient(uri)


def main():
    logger.info("Starting NLP incident pipeline...")

    # MongoDB
    client     = get_mongo_client()
    db         = client[os.getenv("MONGO_DB_NAME", "urban_mobility")]
    collection = db["incidents_data"]

    # Kafka consumer
    consumer = KafkaConsumer(
        "smart-mobility-incidents",
        bootstrap_servers=os.getenv("KAFKA_BOOTSTRAP_SERVERS", "127.0.0.1:9092"),
        value_deserializer=lambda m: json.loads(m.decode("utf-8")),
        auto_offset_reset="earliest",
        group_id="nlp-incident-consumer",
    )

    logger.info("Listening on smart-mobility-incidents...")

    for message in consumer:
        event = message.value

        # Get description from event
        description = event.get("description", "")
        if not description:
            continue

        # Classify severity via NLP
        nlp_severity = classify_severity(description)

        # Enrich event
        event["nlp_severity"]  = nlp_severity
        event["processed_at"]  = datetime.now().isoformat()

        # Store in MongoDB
        collection.insert_one(event)
        logger.info(
            f"Incident {event.get('incident_id')} | "
            f"type={event.get('incident_type')} | "
            f"original={event.get('severity')} | "
            f"nlp={nlp_severity}"
        )


if __name__ == "__main__":
    main()