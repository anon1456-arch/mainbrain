"""Signal processing pipeline: capture → analyze → classify → emit."""

from __future__ import annotations

import asyncio
import logging
from collections.abc import Callable

from mainbrain.classification.classifier import SignalClassifier
from mainbrain.classification.spectrum_analyzer import compute_psd, detect_peaks
from mainbrain.core.config import settings
from mainbrain.core.models import Detection
from mainbrain.hardware.base import SDRDevice
from mainbrain.hardware.factory import create_device

logger = logging.getLogger(__name__)


class SignalPipeline:
    """Main processing pipeline: SDR capture → FFT → peaks → classify → callback."""

    def __init__(self, device: SDRDevice | None = None) -> None:
        self._device = device or create_device()
        self._classifier = SignalClassifier()
        self._running = False
        self._callbacks: list[Callable[[Detection], None]] = []

    def on_detection(self, callback: Callable[[Detection], None]) -> None:
        self._callbacks.append(callback)

    async def start(self) -> None:
        await self._device.open()
        await self._device.set_frequency(settings.sdr.center_freq_hz)
        await self._device.set_sample_rate(settings.sdr.sample_rate_hz)
        await self._device.set_gain(settings.sdr.gain_db)
        self._running = True
        logger.info("Pipeline started: freq=%d Hz, rate=%d Hz", settings.sdr.center_freq_hz, settings.sdr.sample_rate_hz)  # noqa: E501

    async def stop(self) -> None:
        self._running = False
        await self._device.close()
        logger.info("Pipeline stopped")

    async def run(self, chunk_size: int = 65536) -> None:
        """Main processing loop."""
        while self._running:
            try:
                samples = await self._device.read_samples(chunk_size)
                freqs, power_db = compute_psd(samples, settings.sdr.sample_rate_hz)
                peaks = detect_peaks(power_db, freqs)

                if peaks:
                    detection = self._classifier.classify(samples)
                    detection.metadata["peaks"] = peaks[:5]
                    self._emit(detection)
                else:
                    await asyncio.sleep(0.01)
            except Exception as exc:
                logger.error("Pipeline error: %s", exc)
                await asyncio.sleep(0.1)

    def _emit(self, detection: Detection) -> None:
        for cb in self._callbacks:
            try:
                cb(detection)
            except Exception as exc:
                logger.error("Callback error: %s", exc)
