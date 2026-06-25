"""Tests for spectrum analysis utilities."""

import numpy as np
import pytest

from mainbrain.classification.spectrum_analyzer import compute_psd, compute_spectrogram, detect_peaks


@pytest.fixture
def sample_signal():
    """Generate a test signal with a known tone."""
    sample_rate = 2_000_000
    duration = 0.01  # 10ms
    t = np.arange(int(sample_rate * duration)) / sample_rate
    # 100 kHz tone
    signal = np.exp(2j * np.pi * 100_000 * t).astype(np.complex64)
    # Add noise
    noise = (np.random.randn(len(t)) + 1j * np.random.randn(len(t))).astype(np.complex64) * 0.01
    return signal + noise, sample_rate


def test_compute_psd(sample_signal):
    samples, rate = sample_signal
    freqs, power_db = compute_psd(samples, rate, nperseg=1024)
    assert len(freqs) == len(power_db)
    # Peak should be near 100 kHz
    peak_idx = np.argmax(power_db)
    peak_freq = freqs[peak_idx]
    assert abs(peak_freq - 100_000) < 5000  # within 5 kHz


def test_detect_peaks(sample_signal):
    samples, rate = sample_signal
    freqs, power_db = compute_psd(samples, rate, nperseg=1024)
    peaks = detect_peaks(power_db, freqs, prominence=5.0)
    assert len(peaks) >= 1
    assert "freq_hz" in peaks[0]
    assert "power_db" in peaks[0]
    assert "prominence" in peaks[0]


def test_compute_spectrogram(sample_signal):
    samples, rate = sample_signal
    freqs, times, power_db = compute_spectrogram(samples, rate, nperseg=256, noverlap=128)
    assert power_db.ndim == 2
    assert len(times) > 0
    assert len(freqs) > 0
