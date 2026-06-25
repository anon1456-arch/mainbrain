"""Signal classifier — TorchSig ML inference with energy fallback."""

from __future__ import annotations

import logging
from pathlib import Path

import numpy as np
from numpy.typing import NDArray

from mainbrain.core.config import settings
from mainbrain.core.models import Detection, SignalType, ThreatLevel

logger = logging.getLogger(__name__)

MODULATION_MAP: dict[int, SignalType] = {
    0: SignalType.UNKNOWN,
    1: SignalType.WIFI,
    2: SignalType.BLUETOOTH,
    3: SignalType.GSM,
    4: SignalType.LTE,
    5: SignalType.RADAR,
    6: SignalType.ADSB,
    7: SignalType.GPS,
    8: SignalType.ISM,
    9: SignalType.FPV,
    10: SignalType.TELEMETRY,
    11: SignalType.BROADCAST_FM,
    12: SignalType.SATELLITE,
}

THREAT_MAP: dict[SignalType, ThreatLevel] = {
    SignalType.FPV: ThreatLevel.HIGH,
    SignalType.TELEMETRY: ThreatLevel.MEDIUM,
    SignalType.RADAR: ThreatLevel.MEDIUM,
    SignalType.UNKNOWN: ThreatLevel.LOW,
}


class SignalClassifier:
    """Classifies IQ samples into signal types with optional ML inference."""

    def __init__(self) -> None:
        self._model: object | None = None
        self._load_model()

    def _load_model(self) -> None:
        model_path = Path(settings.classifier.model_path)
        if not model_path.exists():
            logger.warning("Model file not found at %s — using energy-based fallback", model_path)
            return
        try:
            import torch

            self._model = torch.jit.load(str(model_path), map_location=settings.classifier.device)
            self._model.eval()  # type: ignore[union-attr]
            logger.info("Loaded TorchSig classifier from %s", model_path)
        except Exception as exc:
            logger.warning("Failed to load model: %s — using fallback", exc)
            self._model = None

    def classify(self, iq_samples: NDArray[np.complex64]) -> Detection:
        """Classify IQ samples into a Detection."""
        if self._model is not None:
            return self._classify_ml(iq_samples)
        return self._classify_energy(iq_samples)

    def _classify_ml(self, iq_samples: NDArray[np.complex64]) -> Detection:
        """Classify using TorchSig deep learning model."""
        import torch

        iq_tensor = torch.tensor(np.stack([iq_samples.real, iq_samples.imag]), dtype=torch.float32).unsqueeze(0)
        with torch.no_grad():
            logits = self._model(iq_tensor)  # type: ignore[misc]
        probs = torch.softmax(logits, dim=-1)
        confidence, class_idx = probs.max(dim=-1)
        conf = confidence.item()
        idx = class_idx.item()
        signal_type = MODULATION_MAP.get(idx, SignalType.UNKNOWN)
        threat_level = self._assess_threat(signal_type, conf)
        power_dbm = self._compute_power(iq_samples)
        return Detection(
            center_freq_hz=settings.sdr.center_freq_hz,
            bandwidth_hz=settings.sdr.sample_rate_hz / 4,
            power_dbm=power_dbm,
            signal_type=signal_type,
            confidence=conf,
            threat_level=threat_level,
        )

    def _classify_energy(self, iq_samples: NDArray[np.complex64]) -> Detection:
        """Fallback: classify based on energy/power thresholds."""
        power_dbm = self._compute_power(iq_samples)
        if power_dbm > -20:
            threat_level = ThreatLevel.MEDIUM
        elif power_dbm > -40:
            threat_level = ThreatLevel.LOW
        else:
            threat_level = ThreatLevel.NONE
        return Detection(
            center_freq_hz=settings.sdr.center_freq_hz,
            bandwidth_hz=settings.sdr.sample_rate_hz / 4,
            power_dbm=power_dbm,
            signal_type=SignalType.UNKNOWN,
            confidence=0.0,
            threat_level=threat_level,
        )

    @staticmethod
    def _compute_power(iq_samples: NDArray[np.complex64]) -> float:
        """Compute average power in dBm."""
        power_linear = np.mean(np.abs(iq_samples) ** 2)
        if power_linear <= 0:
            return -100.0
        return float(10 * np.log10(power_linear) + 30)

    @staticmethod
    def _assess_threat(signal_type: SignalType, confidence: float) -> ThreatLevel:
        """Determine threat level based on signal type and confidence."""
        if confidence < settings.classifier.confidence_threshold:
            return ThreatLevel.LOW
        return THREAT_MAP.get(signal_type, ThreatLevel.NONE)
