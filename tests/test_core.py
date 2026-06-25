"""Tests for core models and configuration."""

from mainbrain.core.models import Detection, GeoLocation, IQSample, SignalType, ThreatLevel


def test_detection_defaults():
    d = Detection(
        center_freq_hz=433e6,
        bandwidth_hz=1e6,
        power_dbm=-40.0,
    )
    assert d.signal_type == SignalType.UNKNOWN
    assert d.threat_level == ThreatLevel.NONE
    assert d.confidence == 0.0
    assert d.id is not None
    assert d.timestamp > 0


def test_detection_with_location():
    loc = GeoLocation(latitude=39.9, longitude=32.8)
    d = Detection(
        center_freq_hz=1090e6,
        bandwidth_hz=2e6,
        power_dbm=-50.0,
        signal_type=SignalType.ADSB,
        location=loc,
    )
    assert d.location is not None
    assert d.location.latitude == 39.9


def test_iq_sample_model():
    sample = IQSample(
        center_freq_hz=433_000_000,
        sample_rate_hz=2_000_000,
        num_samples=65536,
    )
    assert sample.dtype == "complex64"
    assert sample.source_device == ""


def test_signal_types():
    assert SignalType.WIFI.value == "wifi"
    assert SignalType.ADSB.value == "adsb"
    assert SignalType.FPV.value == "fpv"
