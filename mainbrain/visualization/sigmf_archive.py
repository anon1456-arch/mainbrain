"""SigMF archiver for saving and loading IQ recordings."""

from __future__ import annotations

import json
import time
from pathlib import Path

import numpy as np
from numpy.typing import NDArray


class SigMFArchiver:
    """Archives IQ samples in SigMF format (metadata JSON + binary data)."""

    def __init__(self, archive_dir: str = "data/sigmf") -> None:
        self._archive_dir = Path(archive_dir)
        self._archive_dir.mkdir(parents=True, exist_ok=True)

    def save_recording(
        self,
        iq_samples: NDArray[np.complex64],
        center_freq_hz: int,
        sample_rate_hz: int,
        description: str = "",
    ) -> str:
        """Save IQ samples with SigMF metadata. Returns recording ID."""
        recording_id = f"recording_{int(time.time() * 1000)}"
        data_path = self._archive_dir / f"{recording_id}.sigmf-data"
        meta_path = self._archive_dir / f"{recording_id}.sigmf-meta"

        iq_samples.tofile(str(data_path))

        metadata = {
            "global": {
                "core:datatype": "cf32_le",
                "core:sample_rate": sample_rate_hz,
                "core:version": "1.0.0",
                "core:description": description,
                "core:recorder": "MAINBRAIN",
            },
            "captures": [
                {
                    "core:sample_start": 0,
                    "core:frequency": center_freq_hz,
                    "core:datetime": time.strftime("%Y-%m-%dT%H:%M:%SZ", time.gmtime()),
                }
            ],
            "annotations": [],
        }

        meta_path.write_text(json.dumps(metadata, indent=2))
        return recording_id

    def load_recording(self, recording_id: str) -> tuple[NDArray[np.complex64], dict]:  # type: ignore[type-arg]
        """Load IQ samples and metadata by recording ID."""
        data_path = self._archive_dir / f"{recording_id}.sigmf-data"
        meta_path = self._archive_dir / f"{recording_id}.sigmf-meta"

        if not data_path.exists() or not meta_path.exists():
            raise FileNotFoundError(f"Recording not found: {recording_id}")

        iq_samples = np.fromfile(str(data_path), dtype=np.complex64)
        metadata = json.loads(meta_path.read_text())
        return iq_samples, metadata

    def list_recordings(self) -> list[dict[str, str]]:
        """List all available recordings."""
        recordings = []
        for meta_file in sorted(self._archive_dir.glob("*.sigmf-meta")):
            rec_id = meta_file.stem
            try:
                meta = json.loads(meta_file.read_text())
                desc = meta.get("global", {}).get("core:description", "")
            except (json.JSONDecodeError, KeyError):
                desc = ""
            recordings.append({"id": rec_id, "description": desc})
        return recordings
