"""
Kafka connection and tuning for producers/consumers.
Shared by apps/producers/ and apps/consumers/ and tests/.
"""

import os
from dataclasses import dataclass
from dotenv import load_dotenv

load_dotenv()

@dataclass
class KafkaConfig:
    bootstrap_servers: str = os.getenv("KAFKA_BOOTSTRAP_SERVERS", "localhost:9092")
    security_protocol: str = os.getenv("KAFKA_SECURITY_PROTOCOL", "PLAINTEXT")
    client_id: str = "smart-mobility-app"

    # Producer
    acks: str = "all"
    retries: int = 3
    max_block_ms: int = 30_000
    batch_size: int = 16_384
    linger_ms: int = 50
    buffer_memory: int = 33_554_432
    compression_type: str = "lz4"
    enable_idempotence: bool = True

    # Consumer
    enable_auto_commit: bool = True
    auto_offset_reset: str = "earliest"
    consumer_group_prefix: str = os.getenv("KAFKA_CONSUMER_GROUP_PREFIX", "smart-mobility-consumer")
    max_poll_records: int = 1_000
    max_poll_interval_ms: int = 300_000
    session_timeout_ms: int = 45_000


KAFKA_CONFIG = KafkaConfig()