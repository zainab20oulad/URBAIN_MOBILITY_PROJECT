"""
Bike Pipeline
Reads from smart-mobility-bikes → parses JSON → labels availability → writes to MongoDB.

Label logic (matches ML training labels):
    available_bikes / capacity <= 0.2  → "saturée"     (nearly empty)
    available_bikes / capacity >  0.2  → "disponible"
"""

import logging
from pyspark.sql import DataFrame
from pyspark.sql.functions import col, from_json, when, current_timestamp

from spark_jobs.schema_definitions import BIKE_SCHEMA
from spark_jobs.mongodb_writer import make_mongo_writer

logger = logging.getLogger(__name__)

TOPIC      = "smart-mobility-bikes"
COLLECTION = "bike_data"
CHECKPOINT = "/tmp/spark-checkpoint/bikes"


def build_bike_stream(spark, kafka_bootstrap: str) -> DataFrame:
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
            from_json(col("value").cast("string"), BIKE_SCHEMA).alias("data")
        )
        .select(
            col("kafka_key"),
            col("kafka_timestamp"),
            col("data.*")
        )
    )

    return parsed


def enrich_bikes(df: DataFrame) -> DataFrame:
    """
    Add availability ratio, ML label, and ingestion timestamp.

    Label:
        available_bikes / capacity <= 0.2 → "saturée"
        available_bikes / capacity >  0.2 → "disponible"
    """
    return (
        df
        .withColumn(
            "availability_ratio",
            (col("available_bikes") / col("capacity"))
        )
        .withColumn(
            "label",
            when(
                (col("available_bikes") / col("capacity")) <= 0.5
                , "saturée"
            ).otherwise("disponible")
        )
        .withColumn("ingested_at", current_timestamp())
    )


def run_bike_pipeline(spark, kafka_bootstrap: str):
    """
    Full pipeline: Kafka → parse → enrich → MongoDB.
    """
    logger.info(f"[Bikes] Starting pipeline. Topic: {TOPIC} → Collection: {COLLECTION}")

    stream_df = build_bike_stream(spark, kafka_bootstrap)
    enriched  = enrich_bikes(stream_df)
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

    logger.info(f"[Bikes] Pipeline running. Query ID: {query.id}")
    return query