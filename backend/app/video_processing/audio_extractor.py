"""Extracts a mono 16kHz PCM waveform from a video's audio track via ffmpeg."""
from __future__ import annotations

import subprocess
import tempfile
from pathlib import Path

import numpy as np
from scipy.io import wavfile


def extract_audio_waveform(video_path: Path) -> tuple[int, np.ndarray] | None:
    """Returns (sample_rate, mono_float32_samples), or None if the video has no audio track."""
    with tempfile.TemporaryDirectory() as tmp:
        wav_path = Path(tmp) / "audio.wav"
        cmd = [
            "ffmpeg", "-y", "-i", str(video_path),
            "-vn", "-acodec", "pcm_s16le", "-ar", "16000", "-ac", "1",
            str(wav_path),
        ]
        try:
            result = subprocess.run(cmd, capture_output=True, timeout=120)
        except (subprocess.TimeoutExpired, FileNotFoundError):
            return None

        if result.returncode != 0 or not wav_path.exists() or wav_path.stat().st_size < 44:
            return None

        sample_rate, samples = wavfile.read(wav_path)
        if samples.dtype.kind == "i":
            samples = samples.astype(np.float32) / np.iinfo(samples.dtype).max
        return sample_rate, samples.astype(np.float32)
