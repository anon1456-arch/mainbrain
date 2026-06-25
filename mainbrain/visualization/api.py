"""FastAPI application with REST endpoints and WebSocket streaming."""

from __future__ import annotations

import asyncio
from collections.abc import AsyncIterator
from contextlib import asynccontextmanager

from fastapi import FastAPI, WebSocket, WebSocketDisconnect
from fastapi.middleware.cors import CORSMiddleware
from pydantic import BaseModel

from mainbrain.core.config import settings
from mainbrain.core.models import Detection, SensorStatus, SignalType

_detections: list[Detection] = []
_sensors: list[SensorStatus] = []
_ws_clients: set[WebSocket] = set()


@asynccontextmanager
async def lifespan(app: FastAPI) -> AsyncIterator[None]:
    """Application lifespan: startup and shutdown."""
    yield
    _ws_clients.clear()


app = FastAPI(
    title=settings.app_name,
    description="Passive RF Situational Awareness Platform",
    version="0.1.0",
    lifespan=lifespan,
)

app.add_middleware(
    CORSMiddleware,
    allow_origins=["*"],
    allow_credentials=True,
    allow_methods=["*"],
    allow_headers=["*"],
)


class SpectrumConfig(BaseModel):
    center_freq_hz: int = settings.sdr.center_freq_hz
    sample_rate_hz: int = settings.sdr.sample_rate_hz
    gain_db: int = settings.sdr.gain_db


@app.get("/api/health")
async def health() -> dict[str, str]:
    return {"status": "ok", "app": settings.app_name}


@app.get("/api/detections", response_model=list[Detection])
async def get_detections(limit: int = 100, signal_type: SignalType | None = None) -> list[Detection]:
    results = _detections
    if signal_type:
        results = [d for d in results if d.signal_type == signal_type]
    return results[-limit:]


@app.post("/api/detections", response_model=Detection)
async def add_detection(detection: Detection) -> Detection:
    _detections.append(detection)
    if len(_detections) > 10000:
        _detections.pop(0)
    payload = {"type": "detection", "data": detection.model_dump(mode="json")}
    asyncio.create_task(_broadcast(payload))
    return detection


@app.get("/api/sensors", response_model=list[SensorStatus])
async def get_sensors() -> list[SensorStatus]:
    return _sensors


@app.get("/api/spectrum")
async def get_spectrum_config() -> SpectrumConfig:
    return SpectrumConfig()


@app.websocket("/ws/stream")
async def ws_stream(websocket: WebSocket) -> None:
    await websocket.accept()
    _ws_clients.add(websocket)
    try:
        while True:
            await websocket.receive_text()
    except (WebSocketDisconnect, Exception):
        pass
    finally:
        _ws_clients.discard(websocket)


async def _broadcast(data: dict) -> None:  # type: ignore[type-arg]
    """Send data to all connected WebSocket clients."""
    disconnected: set[WebSocket] = set()
    for ws in list(_ws_clients):
        try:
            await ws.send_json(data)
        except Exception:
            disconnected.add(ws)
    _ws_clients.difference_update(disconnected)
