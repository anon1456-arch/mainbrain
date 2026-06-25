"""DSP utilities: FFT, PSD, peak detection, and spectrogram."""

from __future__ import annotations

import numpy as np
from numpy.typing import NDArray
from scipy.signal import find_peaks, spectrogram, welch


def compute_psd(
    iq_samples: NDArray[np.complex64],
    sample_rate_hz: int,
    nperseg: int = 1024,
) -> tuple[NDArray[np.float64], NDArray[np.float64]]:
    """Compute power spectral density via Welch's method.

    Returns (frequencies_hz, power_db).
    """
    freqs, psd = welch(iq_samples, fs=sample_rate_hz, nperseg=nperseg, return_onesided=False)
    power_db = 10 * np.log10(np.maximum(psd, 1e-20))
    sorted_idx = np.argsort(freqs)
    return freqs[sorted_idx], power_db[sorted_idx]


def detect_peaks(
    power_db: NDArray[np.float64],
    freqs: NDArray[np.float64],
    prominence: float = 10.0,
    distance: int = 20,
) -> list[dict[str, float]]:
    """Detect spectral peaks above noise floor.

    Returns list of dicts with 'freq_hz', 'power_db', 'prominence'.
    """
    indices, properties = find_peaks(power_db, prominence=prominence, distance=distance)
    peaks = []
    for i, idx in enumerate(indices):
        peaks.append(
            {
                "freq_hz": float(freqs[idx]),
                "power_db": float(power_db[idx]),
                "prominence": float(properties["prominences"][i]),
            }
        )
    return peaks


def compute_spectrogram(
    iq_samples: NDArray[np.complex64],
    sample_rate_hz: int,
    nperseg: int = 256,
    noverlap: int = 128,
) -> tuple[NDArray[np.float64], NDArray[np.float64], NDArray[np.float64]]:
    """Compute spectrogram (time-frequency representation).

    Returns (frequencies, times, power_db).
    """
    freqs, times, sxx = spectrogram(
        iq_samples,
        fs=sample_rate_hz,
        nperseg=nperseg,
        noverlap=noverlap,
        return_onesided=False,
    )
    power_db = 10 * np.log10(np.maximum(sxx, 1e-20))
    return freqs, times, power_db
