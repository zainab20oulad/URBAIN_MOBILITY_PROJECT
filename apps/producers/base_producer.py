import json
import logging
import time
import uuid
from datetime import datetime
from typing import Dict, Any, Optional

from kafka import KafkaProducer
from kafka.errors import KafkaError
from apps.utils.logging_config import logger
from config.kafka_config import KAFKA_CONFIG

class BaseKafkaProducer:
    def __init__(self, topic: str):
        self.topic = topic
        self.producer = self._create_producer()
        self.message_count = 0
        self.error_count = 0

    def _create_producer(self) -> KafkaProducer:
        return KafkaProducer(
            bootstrap_servers=KAFKA_CONFIG.bootstrap_servers,
            client_id=KAFKA_CONFIG.client_id,
            value_serializer=lambda v: json.dumps(v, default=str).encode("utf-8"),
            acks=KAFKA_CONFIG.acks,
            retries=KAFKA_CONFIG.retries,
            batch_size=KAFKA_CONFIG.batch_size,
            linger_ms=KAFKA_CONFIG.linger_ms,
            buffer_memory=KAFKA_CONFIG.buffer_memory,
            compression_type=KAFKA_CONFIG.compression_type,
            max_block_ms=KAFKA_CONFIG.max_block_ms,
        )

    def _make_event(self, event_type: str, data: Dict[str, Any]) -> Dict[str, Any]:
        return {
            "event_id": str(uuid.uuid4()),
            "event_type": event_type,
            "timestamp": datetime.utcnow().isoformat(),
            "producer": self.__class__.__name__,
            **data,
        }

    def send_event(self, event_type: str, data: Dict[str, Any], key: Optional[str] = None) -> bool:
        event = self._make_event(event_type, data)
        key_bytes = key.encode("utf-8") if key is not None else None
        try:
            self.producer.send(
                topic=self.topic,
                key=key_bytes,
                value=event,
            )
            self.message_count += 1
            if self.message_count % 100 == 0:
                logger.info(f"[{self.topic}] Sent {self.message_count} events")
            return True
        except KafkaError as e:
            logger.error(f"[{self.topic}] Kafka error: {e}")
            self.error_count += 1
            return False
        except Exception as e:
            logger.exception(f"[{self.topic}] Unexpected error: {e}")
            self.error_count += 1
            return False

    def flush(self, timeout: float = 10.0):
        try:
            self.producer.flush(timeout=timeout)
        except Exception as e:
            logger.warning(f"[{self.topic}] flush timeout or error: {e}")

    def close(self):
        self.flush()
        self.producer.close()
        logger.info(f"[{self.topic}] Producer closed")