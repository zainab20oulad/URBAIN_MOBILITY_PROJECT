"""
Stream Processor — Main Orchestrator
Launches all Spark streaming pipelines.

PHASE 1 — Streaming pipelines (run continuously):
    traffic_pipeline  : smart-mobility-traffic  → traffic_data
    bike_pipeline     : smart-mobility-bikes    → bike_data
    parking_pipeline  : smart-mobility-parking  → parking_data
    weather_pipeline  : smart-mobility-weather  → weather_data

Run via spark-submit:
    spark-submit \
      --packages org.apache.spark:spark-sql-kafka-0-10_2.12:3.5.0,\
                 org.mongodb.spark:mongo-spark-connector_2.12:10.3.0 \
      apps/spark_jobs/stream_processor.py
"""

import logging
import threading

from spark_jobs.spark_config import create_spark_session
from spark_jobs.traffic_pipeline import run_traffic_pipeline
from spark_jobs.bike_pipeline import run_bike_pipeline
from spark_jobs.parking_pipeline import run_parking_pipeline
from spark_jobs.weather_pipeline import run_weather_pipeline

logging.basicConfig(
    level=logging.INFO,
    format="%(asctime)s [%(levelname)s] %(name)s — %(message)s"
)
logger = logging.getLogger(__name__)


def main():
    from spark_jobs.spark_config import _get_kafka_bootstrap
    kafka_bootstrap = _get_kafka_bootstrap()

    logger.info("=" * 65)
    logger.info("  URBAN MOBILITY — Stream Processor Starting")
    logger.info(f"  Kafka Bootstrap : {kafka_bootstrap}")
    logger.info("=" * 65)

    spark   = create_spark_session("UrbanMobility-StreamProcessor")
    queries = []

    try:
        logger.info("Starting Traffic pipeline...")
        queries.append(("traffic", run_traffic_pipeline(spark, kafka_bootstrap)))

        logger.info("Starting Bike pipeline...")
        queries.append(("bikes",   run_bike_pipeline(spark, kafka_bootstrap)))

        logger.info("Starting Parking pipeline...")
        queries.append(("parking", run_parking_pipeline(spark, kafka_bootstrap)))

        logger.info("Starting Weather pipeline...")
        queries.append(("weather", run_weather_pipeline(spark, kafka_bootstrap)))

        logger.info("=" * 65)
        logger.info("  All 4 streaming pipelines running.")
        logger.info("=" * 65)

        spark.streams.awaitAnyTermination()

    except KeyboardInterrupt:
        logger.info("Interrupted by user. Shutting down...")

    finally:
        for name, q in queries:
            try:
                if q.isActive:
                    q.stop()
                    logger.info(f"[{name}] Pipeline stopped.")
            except Exception as e:
                logger.warning(f"[{name}] Error while stopping: {e}")

        spark.stop()
        logger.info("SparkSession closed. Goodbye.")


if __name__ == "__main__":
    main()