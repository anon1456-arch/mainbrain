"""Kafka-based event streaming for detections and classifications."""

from __future__ import annotations

import json
from collections.abc import AsyncIterator
from typing import Any

from confluent_kafka import Consumer, Producer


class KafkaEventProducer:
    """Publishes structured detection events to Kafka topics."""

    def __init__(self, bootstrap_servers: str = "localhost:9092") -> None:
        self._config = {"bootstrap.servers": bootstrap_servers}
        self._producer: Producer | None = None

    def start(self) -> None:
        self._producer = Producer(self._config)

    def stop(self) -> None:
        if self._producer:
            self._producer.flush()
            self._producer = None

    def produce(self, topic: str, event: dict[str, Any]) -> None:
        if self._producer:
            payload = json.dumps(event).encode()
            self._producer.produce(topic, value=payload)
            self._producer.poll(0)


class KafkaEventConsumer:
    """Consumes structured events from Kafka topics."""

    def __init__(
        self,
        bootstrap_servers: str = "localhost:9092",
        group_id: str = "mainbrain-consumer",
        topics: list[str] | None = None,
    ) -> None:
        self._config = {
            "bootstrap.servers": bootstrap_servers,
            "group.id": group_id,
            "auto.offset.reset": "latest",
        }
        self._topics = topics or ["mainbrain.detections"]
        self._consumer: Consumer | None = None
        self._running = False

    def start(self) -> None:
        self._consumer = Consumer(self._config)
        self._consumer.subscribe(self._topics)
        self._running = True

    def stop(self) -> None:
        self._running = False
        if self._consumer:
            self._consumer.close()
            self._consumer = None

    async def stream(self) -> AsyncIterator[dict[str, Any]]:
        if not self._consumer:
            raise RuntimeError("Consumer not started")
        import asyncio

        while self._running:
            msg = self._consumer.poll(0.1)
            if msg is None:
                await asyncio.sleep(0.01)
                continue
            if msg.error():
                continue
            try:
                event = json.loads(msg.value().decode())
                yield event
            except (json.JSONDecodeError, AttributeError):
                continue
