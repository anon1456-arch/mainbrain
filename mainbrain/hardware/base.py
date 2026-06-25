"""Abstract base class for SDR device drivers."""

from __future__ import annotations

from abc import ABC, abstractmethod
from collections.abc import AsyncIterator

import numpy as np
from numpy.typing import NDArray


class SDRDevice(ABC):
    """Abstract receive-only SDR device interface."""

    @abstractmethod
    async def open(self) -> None:
        """Initialize and open the device."""

    @abstractmethod
    async def close(self) -> None:
        """Release device resources."""

    @abstractmethod
    async def set_frequency(self, freq_hz: int) -> None:
        """Tune to center frequency."""

    @abstractmethod
    async def set_sample_rate(self, rate_hz: int) -> None:
        """Set the sample rate."""

    @abstractmethod
    async def set_gain(self, gain_db: float) -> None:
        """Set receiver gain."""

    @abstractmethod
    async def read_samples(self, num_samples: int) -> NDArray[np.complex64]:
        """Read a block of IQ samples."""

    async def stream_samples(self, chunk_size: int = 65536) -> AsyncIterator[NDArray[np.complex64]]:
        """Continuously stream IQ sample chunks."""
        while True:
            yield await self.read_samples(chunk_size)

    async def __aenter__(self) -> SDRDevice:
        await self.open()
        return self

    async def __aexit__(self, *_: object) -> None:
        await self.close()
