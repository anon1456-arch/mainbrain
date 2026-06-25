"""KrakenSDR Direction of Arrival (DoA) passive monitoring."""

from __future__ import annotations

import asyncio
from collections.abc import AsyncIterator

import httpx
import numpy as np


class KrakenSDRMonitor:
    """Reads DoA bearings from KrakenSDR web interface (passive DF only)."""

    def __init__(self, base_url: str = "http://localhost:8042") -> None:
        self._base_url = base_url.rstrip("/")
        self._client: httpx.AsyncClient | None = None
        self._running = False

    async def start(self) -> None:
        self._client = httpx.AsyncClient(timeout=10.0)
        self._running = True

    async def stop(self) -> None:
        self._running = False
        if self._client:
            await self._client.aclose()
            self._client = None

    async def stream_bearings(self, poll_interval: float = 0.5) -> AsyncIterator[dict]:  # type: ignore[type-arg]
        """Poll KrakenSDR for DoA bearing estimates."""
        while self._running and self._client:
            try:
                resp = await self._client.get(f"{self._base_url}/doa_data")
                if resp.status_code == 200:
                    data = resp.json()
                    bearing = self._parse_bearing(data)
                    if bearing:
                        yield bearing
            except (httpx.HTTPError, Exception):
                pass
            await asyncio.sleep(poll_interval)

    @staticmethod
    def _parse_bearing(data: dict) -> dict | None:  # type: ignore[type-arg]
        """Parse DoA bearing from KrakenSDR response."""
        doa_angle = data.get("doa_result_deg")
        if doa_angle is None:
            return None
        return {
            "bearing_deg": float(doa_angle),
            "confidence": data.get("confidence", 0.0),
            "frequency_hz": data.get("center_freq", 0),
            "power_db": data.get("power_db", -100),
        }


def triangulate(
    bearings: list[dict],  # type: ignore[type-arg]
) -> tuple[float, float] | None:
    """Estimate emitter location from multiple bearing observations.

    Each bearing dict must have: 'lat', 'lon', 'bearing_deg'.
    Returns (estimated_lat, estimated_lon) or None if insufficient data.
    """
    if len(bearings) < 2:
        return None

    rows_a = []
    rows_b = []
    for b in bearings:
        lat = np.radians(b["lat"])
        lon = np.radians(b["lon"])
        theta = np.radians(b["bearing_deg"])
        rows_a.append([np.sin(theta), -np.cos(theta)])
        rows_b.append(np.sin(theta) * lon - np.cos(theta) * lat)

    a_matrix = np.array(rows_a)
    b_vector = np.array(rows_b)

    try:
        result, _, _, _ = np.linalg.lstsq(a_matrix, b_vector, rcond=None)
        est_lon = np.degrees(result[0])
        est_lat = np.degrees(result[1])
        return (float(est_lat), float(est_lon))
    except np.linalg.LinAlgError:
        return None
