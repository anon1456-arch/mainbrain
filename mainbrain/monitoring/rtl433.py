"""rtl_433 ISM band device monitoring via JSON TCP stream."""

from __future__ import annotations

import asyncio
import json
from collections.abc import AsyncIterator
from typing import Any


class RTL433Monitor:
    """Reads decoded ISM band events from rtl_433 JSON output stream."""

    def __init__(self, host: str = "localhost", port: int = 8433) -> None:
        self._host = host
        self._port = port
        self._reader: asyncio.StreamReader | None = None
        self._writer: asyncio.StreamWriter | None = None
        self._running = False

    async def start(self) -> None:
        self._reader, self._writer = await asyncio.open_connection(self._host, self._port)
        self._running = True

    async def stop(self) -> None:
        self._running = False
        if self._writer:
            self._writer.close()
            await self._writer.wait_closed()
            self._writer = None
            self._reader = None

    async def stream_events(self) -> AsyncIterator[dict[str, Any]]:
        """Yield decoded ISM band events as dicts."""
        if not self._reader:
            raise RuntimeError("RTL433 monitor not started")
        while self._running:
            try:
                line = await self._reader.readline()
                if not line:
                    await asyncio.sleep(0.1)
                    continue
                event = json.loads(line.decode().strip())
                yield self._normalize_event(event)
            except (json.JSONDecodeError, ConnectionError):
                await asyncio.sleep(0.5)

    @staticmethod
    def _normalize_event(event: dict[str, Any]) -> dict[str, Any]:
        """Normalize rtl_433 event to standard format."""
        return {
            "model": event.get("model", "unknown"),
            "id": event.get("id"),
            "channel": event.get("channel"),
            "frequency_mhz": event.get("freq", 433.92),
            "temperature_c": event.get("temperature_C"),
            "humidity": event.get("humidity"),
            "battery_ok": event.get("battery_ok"),
            "raw": event,
        }
