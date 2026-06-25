"""Tests for the FastAPI application."""

import pytest
from httpx import ASGITransport, AsyncClient

from mainbrain.visualization.api import app


@pytest.fixture
async def client():
    transport = ASGITransport(app=app)
    async with AsyncClient(transport=transport, base_url="http://test") as ac:
        yield ac


@pytest.mark.asyncio
async def test_health(client):
    resp = await client.get("/api/health")
    assert resp.status_code == 200
    data = resp.json()
    assert data["status"] == "ok"
    assert data["app"] == "MAINBRAIN"


@pytest.mark.asyncio
async def test_get_detections_empty(client):
    resp = await client.get("/api/detections")
    assert resp.status_code == 200
    assert isinstance(resp.json(), list)


@pytest.mark.asyncio
async def test_create_detection(client):
    detection_data = {
        "center_freq_hz": 433000000,
        "bandwidth_hz": 1000000,
        "power_dbm": -40.0,
        "signal_type": "wifi",
        "confidence": 0.85,
    }
    resp = await client.post("/api/detections", json=detection_data)
    assert resp.status_code == 200
    data = resp.json()
    assert data["center_freq_hz"] == 433000000
    assert data["signal_type"] == "wifi"


@pytest.mark.asyncio
async def test_get_spectrum_config(client):
    resp = await client.get("/api/spectrum")
    assert resp.status_code == 200
    data = resp.json()
    assert "center_freq_hz" in data
    assert "sample_rate_hz" in data


@pytest.mark.asyncio
async def test_get_sensors(client):
    resp = await client.get("/api/sensors")
    assert resp.status_code == 200
    assert isinstance(resp.json(), list)
