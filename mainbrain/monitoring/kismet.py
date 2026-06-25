"""Kismet passive WiFi/Bluetooth monitoring integration."""

from __future__ import annotations

import asyncio
from collections.abc import AsyncIterator

import httpx

from mainbrain.core.models import Detection, SignalType, ThreatLevel


class KismetMonitor:
    """Connects to Kismet REST API for passive wireless device monitoring."""

    def __init__(self, base_url: str = "http://localhost:2501", api_key: str = "") -> None:
        self._base_url = base_url.rstrip("/")
        self._api_key = api_key
        self._client: httpx.AsyncClient | None = None
        self._running = False

    async def start(self) -> None:
        headers = {}
        if self._api_key:
            headers["KISMET"] = self._api_key
        self._client = httpx.AsyncClient(timeout=10.0, headers=headers)
        self._running = True

    async def stop(self) -> None:
        self._running = False
        if self._client:
            await self._client.aclose()
            self._client = None

    async def stream_devices(self, poll_interval: float = 2.0) -> AsyncIterator[Detection]:
        """Poll Kismet for recently active devices."""
        while self._running and self._client:
            try:
                resp = await self._client.get(
                    f"{self._base_url}/devices/last-time/-5/devices.json",
                )
                if resp.status_code == 200:
                    devices = resp.json()
                    for dev in devices:
                        detection = self._device_to_detection(dev)
                        if detection:
                            yield detection
            except (httpx.HTTPError, Exception):
                pass
            await asyncio.sleep(poll_interval)

    @staticmethod
    def _device_to_detection(dev: dict) -> Detection | None:  # type: ignore[type-arg]
        """Convert Kismet device JSON to Detection."""
        mac = dev.get("kismet.device.base.macaddr", "")
        if not mac:
            return None
        dev_type = dev.get("kismet.device.base.type", "").lower()
        if "wi-fi" in dev_type or "802.11" in dev_type:
            signal_type = SignalType.WIFI
        elif "bluetooth" in dev_type or "btle" in dev_type:
            signal_type = SignalType.BLUETOOTH
        else:
            signal_type = SignalType.UNKNOWN
        channel = dev.get("kismet.device.base.channel", "")
        freq_hz = KismetMonitor._channel_to_freq(channel) if channel else 2_412_000_000
        signal_dbm = dev.get("kismet.device.base.signal", {}).get("kismet.common.signal.last_signal", -80)
        return Detection(
            center_freq_hz=freq_hz,
            bandwidth_hz=20_000_000,
            power_dbm=float(signal_dbm),
            signal_type=signal_type,
            confidence=0.9,
            threat_level=ThreatLevel.NONE,
            metadata={
                "mac": mac,
                "name": dev.get("kismet.device.base.commonname", ""),
                "channel": channel,
                "manufacturer": dev.get("kismet.device.base.manuf", ""),
            },
        )

    @staticmethod
    def _channel_to_freq(channel: str) -> float:
        """Convert Wi-Fi channel number to center frequency in Hz."""
        try:
            ch = int(channel)
        except (ValueError, TypeError):
            return 2_412_000_000
        if 1 <= ch <= 13:
            return (2_407 + ch * 5) * 1_000_000
        elif ch == 14:
            return 2_484_000_000
        elif 36 <= ch <= 177:
            return (5_000 + ch * 5) * 1_000_000
        return 2_412_000_000
