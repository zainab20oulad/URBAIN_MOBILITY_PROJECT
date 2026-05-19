import json
import logging
from typing import Dict, Any, Optional
from dataclasses import dataclass

from kafka import KafkaConsumer
from config.kafka_config import KAFKA_CONFIG
from apps.utils.logging_config import logger

@dataclass
class ConsumerConfig:
    bootstrap_servers: str = KAFKA_CONFIG.bootstrap_servers
    group_id: str = f"{KAFKA_CONFIG.consumer_group_prefix}_default"
    auto_offset_reset: str = KAFKA_CONFIG.auto_offset_reset
    enable_auto_commit: bool = KAFKA_CONFIG.enable_auto_commit
    max_poll_records: int = KAFKA_CONFIG.max_poll_records
    max_poll_interval_ms: int = KAFKA_CONFIG.max_poll_interval_ms

class BaseKafkaConsumer:
    def __init__(
        self,
        topic: str,
        group_id: Optional[str] = None,
        value_deserializer=None,
    ):
        self.topic = topic
        self.group_id = group_id or f"smart-mobility-{topic}"

        self.config = ConsumerConfig(
            group_id=self.group_id,
            bootstrap_servers=KAFKA_CONFIG.bootstrap_servers,
            auto_offset_reset=KAFKA_CONFIG.auto_offset_reset,
            enable_auto_commit=KAFKA_CONFIG.enable_auto_commit,
            max_poll_records=KAFKA_CONFIG.max_poll_records,
            max_poll_interval_ms=KAFKA_CONFIG.max_poll_interval_ms,
        )

        self.deserializer = value_deserializer or (lambda v: json.loads(v.decode("utf-8")))

        self.consumer = self._create_consumer()
        self.message_count = 0
        self.error_count = 0

    def _create_consumer(self) -> KafkaConsumer:
        consumer = KafkaConsumer(
            self.topic,
            bootstrap_servers=self.config.bootstrap_servers,
            group_id=self.config.group_id,
            auto_offset_reset=self.config.auto_offset_reset,
            enable_auto_commit=self.config.enable_auto_commit,
            max_poll_records=self.config.max_poll_records,
            max_poll_interval_ms=self.config.max_poll_interval_ms,
            session_timeout_ms=KAFKA_CONFIG.session_timeout_ms,
            value_deserializer=self.deserializer,
        )
        logger.info(f"Kafka consumer subscribed to topic: {self.topic} [group_id={self.group_id}]")
        return consumer

    def _process_event(self, event: Dict[str, Any]) -> None:
        """Overridden by subclasses for domain‑specific processing."""
        print(json.dumps(event, indent=2, default=str))

    def validate_event(self, event: Dict[str, Any]) -> bool:
        """Stub: can be overridden by subclasses for schema validation."""
        required = {"event_type", "timestamp"}
        return all(k in event for k in required)

    def consume(self, max_messages: Optional[int] = None):
        try:
            consumed = 0
            for raw in self.consumer:
                try:
                    event: Dict[str, Any] = raw.value
                    self.message_count += 1

                    if not self.validate_event(event):
                        logger.warning(f"Invalid event skipped: {event}")
                        self.error_count += 1
                        continue

                    self._process_event(event)

                    consumed += 1
                    if max_messages and consumed >= max_messages:
                        logger.info(f"Reached max_messages={max_messages}, stopping consumer")
                        break

                except Exception as e:
                    logger.error(f"Event processing error: {e} on message {raw}")
                    self.error_count += 1

        except Exception as e:
            logger.error(f"Consumer error: {e}")

        finally:
            self.close()
            logger.info(
                f"Consumer stats [{self.topic}]: {self.message_count} messages, "
                f"{self.error_count} errors"
            )

    def close(self):
        try:
            self.consumer.close()
            logger.info(f"Kafka consumer closed for topic {self.topic}")
        except Exception as e:
            logger.error(f"Error closing consumer: {e}")