"""File-based IQ replay source for testing without hardware."""

from __future__ import annotations

import asyncio
from pathlib import Path

import numpy as np
from numpy.typing import NDArray

from .base import SDRDevice


class FileSourceDevice(SDRDevice):
    """Replays IQ samples from a binary complex64 file."""

    def __init__(self, file_path: str, sample_rate_hz: int = 2_000_000) -> None:
        self._file_path = Path(file_path)
        self._sample_rate_hz = sample_rate_hz
        self._data: NDArray[np.complex64] | None = None
        self._position: int = 0

    async def open(self) -> None:
        if not self._file_path.exists():
            raise FileNotFoundError(f"IQ file not found: {self._file_path}")
        self._data = np.fromfile(str(self._file_path), dtype=np.complex64)
        self._position = 0

    async def close(self) -> None:
        self._data = None
        self._position = 0

    async def set_frequency(self, freq_hz: int) -> None:
        pass

    async def set_sample_rate(self, rate_hz: int) -> None:
        self._sample_rate_hz = rate_hz

    async def set_gain(self, gain_db: float) -> None:
        pass

    async def read_samples(self, num_samples: int) -> NDArray[np.complex64]:
        if self._data is None:
            raise RuntimeError("File source not opened")
        end = self._position + num_samples
        if end <= len(self._data):
            chunk = self._data[self._position : end]
        else:
            remainder = end - len(self._data)
            chunk = np.concatenate([self._data[self._position :], self._data[:remainder]])
        if len(self._data) == 0:
            raise RuntimeError("IQ file is empty")
        self._position = end % len(self._data)
        delay = num_samples / self._sample_rate_hz
        await asyncio.sleep(delay)
        return chunk
