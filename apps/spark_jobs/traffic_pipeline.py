"""
Traffic Pipeline
Reads from smart-mobility-traffic → parses JSON → labels congestion → writes to MongoDB.

Label logic (matches ML training labels):
    jam_factor >= 0.7  → "congestionné"
    jam_factor <  0.7  → "fluide"
"""

import logging
from pyspark.sql import DataFrame
from pyspark.sql.functions import col, from_json, when, current_timestamp

from spark_jobs.schema_definitions import TRAFFIC_SCHEMA
from spark_jobs.mongodb_writer import make_mongo_writer

logger = logging.getLogger(__name__)

TOPIC     = "smart-mobility-traffic"
COLLECTION = "traffic_data"
CHECKPOINT = "/tmp/spark-checkpoint/traffic"


def build_traffic_stream(spark, kafka_bootstrap: str) -> DataFrame:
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

    # Cast Kafka value (bytes) → string → parse JSON
    parsed = (
        raw
        .select(
            col("key").cast("string").alias("kafka_key"),
            col("timestamp").alias("kafka_timestamp"),
            from_json(col("value").cast("string"), TRAFFIC_SCHEMA).alias("data")
        )
        .select(
            col("kafka_key"),
            col("kafka_timestamp"),
            col("data.*")
        )
    )

    return parsed


def enrich_traffic(df: DataFrame) -> DataFrame:
    """
    Add ML label and ingestion timestamp.

    Label:
        jam_factor >= 0.7 → "congestionné"
        jam_factor <  0.7 → "fluide"
    """
    return (
        df
        .withColumn(
            "label",
            when(col("jam_factor") >= 0.7, "congestionné")
            .otherwise("fluide")
        )
        .withColumn("ingested_at", current_timestamp())
    )


def run_traffic_pipeline(spark, kafka_bootstrap: str):
    """
    Full pipeline: Kafka → parse → enrich → MongoDB.
    """
    logger.info(f"[Traffic] Starting pipeline. Topic: {TOPIC} → Collection: {COLLECTION}")

    stream_df  = build_traffic_stream(spark, kafka_bootstrap)
    enriched   = enrich_traffic(stream_df)
    write_fn   = make_mongo_writer(COLLECTION)

    query = (
        enriched
        .writeStream
        .foreachBatch(write_fn)
        .outputMode("append")
        .trigger(processingTime="10 seconds")
        .option("checkpointLocation", CHECKPOINT)
        .start()
    )

    logger.info(f"[Traffic] Pipeline running. Query ID: {query.id}")
    return query