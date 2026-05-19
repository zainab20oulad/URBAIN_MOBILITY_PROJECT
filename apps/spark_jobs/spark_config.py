
"""
Spark Configuration Module
Centralized SparkSession creation for all streaming jobs.
Auto-detects Kafka bootstrap and MongoDB URI based on Docker network.
"""
from pyspark.sql import SparkSession
import os
import socket
from typing import Dict


def _get_kafka_bootstrap() -> str:
    try:
        socket.getaddrinfo("kafka1", 29092)
        return "kafka1:29092,kafka2:29092,kafka3:29092"
    except socket.gaierror:
        pass
    try:
        socket.getaddrinfo("kafka", 29092)
        return "kafka:29092"
    except socket.gaierror:
        pass
    return os.getenv("KAFKA_BOOTSTRAP_DOCKER", "kafka:29092")


def _build_mongo_uri(db: str) -> str:
    user = os.getenv("MONGO_USERNAME", "admin")
    pwd  = os.getenv("MONGO_PASSWORD", "admin123")
    port = os.getenv("MONGO_PORT", "27017")
    try:
        socket.getaddrinfo("mongodb-primary", 27017)
        return (
            f"mongodb://{user}:{pwd}@"
            f"mongodb-primary:{port},mongodb-secondary1:{port},mongodb-secondary2:{port}"
            f"/{db}?ssl=false&authSource=admin&replicaSet=rs0"
        )
    except socket.gaierror:
        return f"mongodb://{user}:{pwd}@mongodb:{port}/{db}?ssl=false&authSource=admin"


def create_spark_session(app_name: str = "UrbanMobilityPipeline") -> SparkSession:
    mongo_db  = os.getenv("MONGO_DB_NAME", "urban_mobility")
    mongo_uri = _build_mongo_uri(mongo_db)

    spark = (
        SparkSession.builder
        .appName(app_name)
        .master("spark://spark-master:7077")
        .config("spark.jars.packages",
                "org.apache.spark:spark-sql-kafka-0-10_2.12:3.5.0,"
                "org.mongodb.spark:mongo-spark-connector_2.12:10.3.0")
        .config("spark.mongodb.read.connection.uri",  mongo_uri)
        .config("spark.mongodb.write.connection.uri", mongo_uri)
        .config("spark.sql.streaming.checkpointLocation", "/tmp/spark-checkpoint")
        .config("spark.executor.memory", "2g")
        .config("spark.driver.memory",   "1g")
        .config("spark.serializer", "org.apache.spark.serializer.KryoSerializer")
        .config("spark.sql.shuffle.partitions", "4")
        .getOrCreate()
    )
    spark.sparkContext.setLogLevel("WARN")
    return spark


def get_kafka_config() -> dict:
    return {
        "kafka.bootstrap.servers": _get_kafka_bootstrap(),
        "subscribe":       None,
        "startingOffsets": "earliest",
        "failOnDataLoss":  "false"
    }


def get_mongodb_config(
    database_name:   str = "urban_mobility",
    collection_name: str = "traffic_data_test"
) -> Dict[str, str]:
    mongo_db = os.getenv("MONGO_DB_NAME", database_name)
    uri = _build_mongo_uri(mongo_db)
    r_uri = uri.replace("?ssl=false", "?readPreference=primary&ssl=false")
    return {
        "spark.mongodb.read.connection.uri":  r_uri,
        "spark.mongodb.write.connection.uri": uri,
        "checkpointLocation": f"/tmp/spark-checkpoint/{collection_name}",
        "forceDeleteTempCheckpointLocation": "true"
    }