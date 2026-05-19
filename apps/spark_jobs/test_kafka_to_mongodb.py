"""
Test: Kafka → Spark → MongoDB streaming pipeline
Reads from smart-mobility-traffic and writes documents to MongoDB.
"""
from pyspark.sql.functions import col, from_json
from pyspark.sql.types import StructType, StringType, LongType, FloatType
from spark_jobs.spark_config import create_spark_session, get_kafka_config, get_mongodb_config


def main():
    spark = create_spark_session("TestKafkaToMongoDB")

    # Kafka configuration
    kafka_options = get_kafka_config()
    kafka_options["subscribe"] = "smart-mobility-traffic"
    kafka_options["startingOffsets"] = "earliest"
    del kafka_options["subscribe"]  # already set above, avoid duplicate key
    # (get_kafka_config sets subscribe to None — we override it)

    # Read from Kafka
    df = (
        spark
        .readStream
        .format("kafka")
        .option("kafka.bootstrap.servers", kafka_options["kafka.bootstrap.servers"])
        .option("subscribe", "smart-mobility-traffic")
        .option("startingOffsets", "earliest")
        .option("failOnDataLoss", "false")
        .load()
    )

    # Parse Kafka value as JSON
    json_schema = (
        StructType()
        .add("event_id", StringType())
        .add("event_type", StringType())
        .add("timestamp", StringType())
        .add("zone_id", LongType())
        .add("traffic_volume", LongType())
        .add("avg_speed_kmh", FloatType())
        .add("jam_factor", FloatType())
    )

    parsed_df = (
        df.select(
            col("key").cast("string"),
            col("value").cast("string"),
            col("timestamp").alias("kafka_timestamp")
        )
        .withColumn("json", from_json(col("value"), json_schema))
        .select(
            col("key"),
            col("json.*"),
            col("kafka_timestamp")
        )
    )

    # MongoDB config
    mongodb_options = get_mongodb_config("urban_mobility", "traffic_data_test")
    write_uri = mongodb_options["spark.mongodb.write.connection.uri"]

    def write_to_mongo(batch_df, batch_id):
        if batch_df.count() == 0:
            print(f"Batch {batch_id}: empty, skipping.")
            return
        print(f"Batch {batch_id}: writing {batch_df.count()} rows to MongoDB.")
        (
            batch_df.write
            .format("mongodb")
            .option("uri", write_uri)
            .option("database", "urban_mobility")
            .option("collection", "traffic_data_test")
            .mode("append")
            .save()
        )

    # Start streaming
    query = (
        parsed_df
        .writeStream
        .foreachBatch(write_to_mongo)
        .outputMode("append")
        .trigger(processingTime="10 seconds")
        .option("checkpointLocation", "/tmp/spark-checkpoint/traffic_test")
        .start()
    )

    print("Streaming started. Waiting up to 60 seconds for data...")
    query.awaitTermination(timeout=60)
    print("Done.")


if __name__ == "__main__":
    main()