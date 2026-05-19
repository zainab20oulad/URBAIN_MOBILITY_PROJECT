"""
Parking Pipeline
Reads from smart-mobility-parking → parses JSON → labels saturation → writes to MongoDB.

Label logic (matches ML training labels):
    occupancy_rate >= 0.85  → "saturé"
    occupancy_rate <  0.85  → "disponible"
"""

import logging
from pyspark.sql import DataFrame
from pyspark.sql.functions import col, from_json, when, current_timestamp

from spark_jobs.schema_definitions import PARKING_SCHEMA
from spark_jobs.mongodb_writer import make_mongo_writer

logger = logging.getLogger(__name__)

TOPIC      = "smart-mobility-parking"
COLLECTION = "parking_data"
CHECKPOINT = "/tmp/spark-checkpoint/parking"


def build_parking_stream(spark, kafka_bootstrap: str) -> DataFrame:
    """
    Read raw bytes from Kafka and parse into a structured DataFrame.
    """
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
            from_json(col("value").cast("string"), PARKING_SCHEMA).alias("data")
        )
        .select(
            col("kafka_key"),
            col("kafka_timestamp"),
            col("data.*")
        )
    )

    return parsed


def enrich_parking(df: DataFrame) -> DataFrame:
    """
    Add ML label and ingestion timestamp.

    Label:
        occupancy_rate >= 0.85 → "saturé"
        occupancy_rate <  0.85 → "disponible"
    """
    return (
        df
        .withColumn(
            "label",
            when(col("occupancy_rate") >= 0.85, "saturé")
            .otherwise("disponible")
        )
        .withColumn("ingested_at", current_timestamp())
    )


def run_parking_pipeline(spark, kafka_bootstrap: str):
    """
    Full pipeline: Kafka → parse → enrich → MongoDB.
    """
    logger.info(f"[Parking] Starting pipeline. Topic: {TOPIC} → Collection: {COLLECTION}")

    stream_df = build_parking_stream(spark, kafka_bootstrap)
    enriched  = enrich_parking(stream_df)
    write_fn  = make_mongo_writer(COLLECTION)

    query = (
        enriched
        .writeStream
        .foreachBatch(write_fn)
        .outputMode("append")
        .trigger(processingTime="10 seconds")
        .option("checkpointLocation", CHECKPOINT)
        .start()
    )

    logger.info(f"[Parking] Pipeline running. Query ID: {query.id}")
    return query