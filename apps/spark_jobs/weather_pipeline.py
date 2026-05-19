"""
Weather Pipeline
Reads from smart-mobility-weather → parses JSON → writes to MongoDB weather_data.
This is the ONLY file that touches the weather Kafka topic.
The 3 join files (traffic_weather_join, bike_weather_join, parking_weather_join)
read from weather_data in MongoDB — NOT from Kafka directly.
"""

import logging
from pyspark.sql import DataFrame
from pyspark.sql.functions import col, from_json, current_timestamp

from spark_jobs.schema_definitions import WEATHER_SCHEMA
from spark_jobs.mongodb_writer import make_mongo_writer

logger = logging.getLogger(__name__)

TOPIC      = "smart-mobility-weather"
COLLECTION = "weather_data"
CHECKPOINT = "/tmp/spark-checkpoint/weather"


def build_weather_stream(spark, kafka_bootstrap: str) -> DataFrame:
    raw = (
        spark.readStream
        .format("kafka")
        .option("kafka.bootstrap.servers", kafka_bootstrap)
        .option("subscribe", TOPIC)
        .option("startingOffsets", "earliest")
        .option("failOnDataLoss", "false")
        .load()
    )

    parsed = (
        raw
        .select(
            col("key").cast("string").alias("kafka_key"),
            col("timestamp").alias("kafka_timestamp"),
            from_json(col("value").cast("string"), WEATHER_SCHEMA).alias("data")
        )
        .select(
            col("kafka_key"),
            col("kafka_timestamp"),
            col("data.*")
        )
        .withColumn("ingested_at", current_timestamp())
    )

    return parsed


def run_weather_pipeline(spark, kafka_bootstrap: str):
    """
    Full pipeline: Kafka smart-mobility-weather → MongoDB weather_data
    """
    logger.info(f"[Weather] Starting. Topic: {TOPIC} → Collection: {COLLECTION}")

    stream_df = build_weather_stream(spark, kafka_bootstrap)
    write_fn  = make_mongo_writer(COLLECTION)

    query = (
        stream_df
        .writeStream
        .foreachBatch(write_fn)
        .outputMode("append")
        .trigger(processingTime="30 seconds")
        .option("checkpointLocation", CHECKPOINT)
        .start()
    )

    logger.info(f"[Weather] Pipeline running. Query ID: {query.id}")
    return query