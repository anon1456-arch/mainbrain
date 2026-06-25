"""ADS-B monitoring via readsb/dump1090 REST API (passive receive-only)."""

from __future__ import annotations

import asyncio
from collections.abc import AsyncIterator

import httpx

from mainbrain.core.models import Detection, GeoLocation, SignalType, ThreatLevel


class ADSBMonitor:
    """Polls readsb/dump1090 aircraft.json for ADS-B detections."""

    def __init__(self, base_url: str = "http://localhost:8080") -> None:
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

    async def stream_aircraft(self, poll_interval: float = 1.0) -> AsyncIterator[Detection]:
        """Continuously poll for aircraft and yield detections."""
        while self._running and self._client:
            try:
                resp = await self._client.get(f"{self._base_url}/data/aircraft.json")
                if resp.status_code == 200:
                    data = resp.json()
                    for ac in data.get("aircraft", []):
                        detection = self._aircraft_to_detection(ac)
                        if detection:
                            yield detection
            except (httpx.HTTPError, Exception):
                pass
            await asyncio.sleep(poll_interval)

    @staticmethod
    def _aircraft_to_detection(ac: dict) -> Detection | None:  # type: ignore[type-arg]
        """Convert aircraft JSON to Detection model."""
        hex_code = ac.get("hex", "")
        if not hex_code:
            return None
        lat = ac.get("lat")
        lon = ac.get("lon")
        location = GeoLocation(latitude=lat, longitude=lon, altitude_m=ac.get("alt_baro")) if lat and lon else None
        return Detection(
            center_freq_hz=1090e6,
            bandwidth_hz=2e6,
            power_dbm=ac.get("rssi", -50.0),
            signal_type=SignalType.ADSB,
            confidence=1.0,
            location=location,
            threat_level=ThreatLevel.NONE,
            metadata={
                "icao": hex_code,
                "flight": ac.get("flight", "").strip(),
                "squawk": ac.get("squawk", ""),
                "altitude_ft": ac.get("alt_baro"),
                "speed_kts": ac.get("gs"),
                "heading": ac.get("track"),
            },
        )
