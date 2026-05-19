#!/usr/bin/env bash

# Java Home
export JAVA_HOME=/usr/lib/jvm/java-11-openjdk-amd64

# Spark directories
export SPARK_HOME=/opt/bitnami/spark
export SPARK_CONF_DIR=/opt/bitnami/spark/conf
export SPARK_LOG_DIR=/opt/bitnami/spark/logs
export SPARK_WORKER_DIR=/opt/bitnami/spark/work

# Master settings
export SPARK_MASTER_HOST=spark-master
export SPARK_MASTER_PORT=7077
export SPARK_MASTER_WEBUI_PORT=8080

# Worker settings
export SPARK_WORKER_CORES=2
export SPARK_WORKER_MEMORY=2g
export SPARK_WORKER_PORT=7078
export SPARK_WORKER_WEBUI_PORT=8081

# Daemon memory
export SPARK_DAEMON_MEMORY=512m

# Local directories (for shuffle & temp files)
export SPARK_LOCAL_DIRS=/tmp/spark/local

# Python settings
export PYSPARK_PYTHON=/usr/bin/python3
export PYSPARK_DRIVER_PYTHON=/usr/bin/python3

# Encoding
export SPARK_DAEMON_JAVA_OPTS="-Dfile.encoding=UTF-8"