"""Redis-based pub/sub and caching transport."""

from __future__ import annotations

import json
from collections.abc import AsyncIterator
from typing import Any

import redis.asyncio as aioredis


class RedisTransport:
    """Async Redis client for pub/sub and state caching."""

    def __init__(self, host: str = "localhost", port: int = 6379, db: int = 0) -> None:
        self._host = host
        self._port = port
        self._db = db
        self._client: aioredis.Redis | None = None

    async def connect(self) -> None:
        self._client = aioredis.Redis(host=self._host, port=self._port, db=self._db)

    async def disconnect(self) -> None:
        if self._client:
            await self._client.close()
            self._client = None

    async def publish(self, channel: str, data: dict[str, Any]) -> None:
        if self._client:
            await self._client.publish(channel, json.dumps(data))

    async def subscribe(self, channel: str) -> AsyncIterator[dict[str, Any]]:
        if not self._client:
            raise RuntimeError("Redis not connected")
        pubsub = self._client.pubsub()
        await pubsub.subscribe(channel)
        async for message in pubsub.listen():
            if message["type"] == "message":
                try:
                    yield json.loads(message["data"])
                except (json.JSONDecodeError, TypeError):
                    continue

    async def cache_set(self, key: str, value: Any, expire_s: int = 300) -> None:
        if self._client:
            await self._client.set(key, json.dumps(value), ex=expire_s)

    async def cache_get(self, key: str) -> Any | None:
        if not self._client:
            return None
        raw = await self._client.get(key)
        if raw:
            return json.loads(raw)
        return None
