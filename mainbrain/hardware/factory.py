"""Factory function for creating SDR device instances."""

from __future__ import annotations

from mainbrain.core.config import settings

from .base import SDRDevice
from .file_source import FileSourceDevice
from .hackrf import HackRFDevice
from .limesdr import LimeSDRDevice
from .rtlsdr import RTLSDRDevice


def create_device(device_type: str | None = None) -> SDRDevice:
    """Create an SDR device based on type string."""
    dtype = (device_type or settings.sdr.device_type).lower()
    if dtype == "hackrf":
        return HackRFDevice()
    elif dtype == "lime" or dtype == "limesdr":
        return LimeSDRDevice()
    elif dtype == "rtlsdr" or dtype == "rtl-sdr":
        return RTLSDRDevice()
    elif dtype == "file":
        return FileSourceDevice(settings.sdr.iq_file_path, settings.sdr.sample_rate_hz)
    else:
        raise ValueError(f"Unknown SDR device type: {dtype}")
