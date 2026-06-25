"""Shared domain models for the MAINBRAIN platform."""

from __future__ import annotations

import time
import uuid
from enum import Enum
from typing import Any

from pydantic import BaseModel, Field


class SignalType(str, Enum):
    UNKNOWN = "unknown"
    WIFI = "wifi"
    BLUETOOTH = "bluetooth"
    GSM = "gsm"
    LTE = "lte"
    FIVEG = "5g"
    RADAR = "radar"
    ADSB = "adsb"
    GPS = "gps"
    ISM = "ism"
    FPV = "fpv"
    TELEMETRY = "telemetry"
    BROADCAST_FM = "broadcast_fm"
    DAB = "dab"
    SATELLITE = "satellite"
    CUSTOM = "custom"


class ThreatLevel(str, Enum):
    NONE = "none"
    LOW = "low"
    MEDIUM = "medium"
    HIGH = "high"
    CRITICAL = "critical"


class GeoLocation(BaseModel):
    latitude: float
    longitude: float
    altitude_m: float | None = None
    accuracy_m: float | None = None


class IQSample(BaseModel):
    """A chunk of IQ samples with metadata."""

    id: str = Field(default_factory=lambda: str(uuid.uuid4()))
    timestamp: float = Field(default_factory=time.time)
    center_freq_hz: int
    sample_rate_hz: int
    num_samples: int
    dtype: str = "complex64"
    source_device: str = ""
    data_uri: str = ""


class Detection(BaseModel):
    """A detected signal in the spectrum."""

    id: str = Field(default_factory=lambda: str(uuid.uuid4()))
    timestamp: float = Field(default_factory=time.time)
    center_freq_hz: float
    bandwidth_hz: float
    power_dbm: float
    signal_type: SignalType = SignalType.UNKNOWN
    confidence: float = 0.0
    location: GeoLocation | None = None
    threat_level: ThreatLevel = ThreatLevel.NONE
    metadata: dict[str, Any] = Field(default_factory=dict)


class SensorStatus(BaseModel):
    """Status of an SDR sensor node."""

    sensor_id: str
    device_type: str
    is_online: bool = True
    center_freq_hz: int = 0
    sample_rate_hz: int = 0
    location: GeoLocation | None = None
    last_seen: float = Field(default_factory=time.time)
