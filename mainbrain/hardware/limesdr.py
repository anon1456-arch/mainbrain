"""LimeSDR-USB receive-only driver wrapper via SoapySDR."""

from __future__ import annotations

import numpy as np
from numpy.typing import NDArray

from .base import SDRDevice


class LimeSDRDevice(SDRDevice):
    """Receive-only interface to LimeSDR-USB via SoapySDR."""

    def __init__(self, serial: str = "") -> None:
        self._serial = serial
        self._device: object | None = None
        self._stream: object | None = None
        self._freq_hz: int = 433_000_000
        self._rate_hz: int = 2_000_000
        self._gain_db: float = 40.0

    async def open(self) -> None:
        try:
            import SoapySDR  # type: ignore[import-untyped]

            args = {"driver": "lime"}
            if self._serial:
                args["serial"] = self._serial
            self._device = SoapySDR.Device(args)
            self._device.setSampleRate(SoapySDR.SOAPY_SDR_RX, 0, self._rate_hz)
            self._device.setFrequency(SoapySDR.SOAPY_SDR_RX, 0, self._freq_hz)
            self._device.setGain(SoapySDR.SOAPY_SDR_RX, 0, self._gain_db)
            self._stream = self._device.setupStream(SoapySDR.SOAPY_SDR_RX, SoapySDR.SOAPY_SDR_CF32)
            self._device.activateStream(self._stream)
        except ImportError:
            raise RuntimeError("SoapySDR Python bindings not installed")

    async def close(self) -> None:
        if self._device and self._stream:
            self._device.deactivateStream(self._stream)
            self._device.closeStream(self._stream)
            self._stream = None
            self._device = None

    async def set_frequency(self, freq_hz: int) -> None:
        self._freq_hz = freq_hz
        if self._device:
            import SoapySDR  # type: ignore[import-untyped]

            self._device.setFrequency(SoapySDR.SOAPY_SDR_RX, 0, freq_hz)

    async def set_sample_rate(self, rate_hz: int) -> None:
        self._rate_hz = rate_hz
        if self._device:
            import SoapySDR  # type: ignore[import-untyped]

            self._device.setSampleRate(SoapySDR.SOAPY_SDR_RX, 0, rate_hz)

    async def set_gain(self, gain_db: float) -> None:
        self._gain_db = gain_db
        if self._device:
            import SoapySDR  # type: ignore[import-untyped]

            self._device.setGain(SoapySDR.SOAPY_SDR_RX, 0, gain_db)

    async def read_samples(self, num_samples: int) -> NDArray[np.complex64]:
        if not self._device or not self._stream:
            raise RuntimeError("Device not opened")

        buf = np.zeros(num_samples, dtype=np.complex64)
        sr = self._device.readStream(self._stream, [buf], num_samples)
        if sr.ret < 0:
            raise RuntimeError(f"LimeSDR read error: {sr.ret}")
        return buf[: sr.ret]
