"""Node-RED HTTP integration for flow-based automation."""

from __future__ import annotations

import logging
from typing import Any

import httpx

from mainbrain.core.models import Detection

logger = logging.getLogger(__name__)


class NodeREDClient:
    """Push detections and alerts to Node-RED HTTP input nodes."""

    def __init__(self, base_url: str = "http://localhost:1880") -> None:
        self._base_url = base_url.rstrip("/")
        self._client: httpx.AsyncClient | None = None

    async def start(self) -> None:
        self._client = httpx.AsyncClient(timeout=5.0)

    async def stop(self) -> None:
        if self._client:
            await self._client.aclose()
            self._client = None

    async def send_detection(self, detection: Detection) -> bool:
        """Post a detection to Node-RED flow."""
        if not self._client:
            return False
        try:
            resp = await self._client.post(
                f"{self._base_url}/mainbrain/detection",
                json=detection.model_dump(mode="json"),
            )
            return resp.status_code == 200
        except httpx.HTTPError as exc:
            logger.debug("Node-RED send failed: %s", exc)
            return False

    async def send_alert(self, alert: dict[str, Any]) -> bool:
        """Post an alert to Node-RED flow."""
        if not self._client:
            return False
        try:
            resp = await self._client.post(
                f"{self._base_url}/mainbrain/alert",
                json=alert,
            )
            return resp.status_code == 200
        except httpx.HTTPError as exc:
            logger.debug("Node-RED alert failed: %s", exc)
            return False

    async def get_flow_status(self) -> dict[str, Any]:
        """Check Node-RED runtime status."""
        if not self._client:
            return {"status": "disconnected"}
        try:
            resp = await self._client.get(f"{self._base_url}/flows")
            return {"status": "connected", "flows": resp.status_code}
        except httpx.HTTPError:
            return {"status": "unreachable"}
