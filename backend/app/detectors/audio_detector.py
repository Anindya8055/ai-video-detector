"""Audio forensics: flags synthetic-speech and voice-cloning indicators from the audio track.

TTS/voice-cloning systems tend to produce unnaturally uniform pitch contours, unnaturally
consistent spectral flatness, and near-silent noise floors (no real-room ambience). None of
these alone is conclusive, but combined they corroborate the visual signals.
"""
from __future__ import annotations

from pathlib import Path

import numpy as np

from app.detectors.base import BaseDetector
from app.models.schemas import DetectorResult, VideoMetadata
from app.video_processing.audio_extractor import extract_audio_waveform
from app.video_processing.extractor import ExtractedFrame

FRAME_MS = 32


def _frame_signal(samples: np.ndarray, sample_rate: int, frame_ms: int = FRAME_MS) -> np.ndarray:
    frame_len = int(sample_rate * frame_ms / 1000)
    n_frames = len(samples) // frame_len
    if n_frames == 0:
        return np.empty((0, frame_len))
    return samples[: n_frames * frame_len].reshape(n_frames, frame_len)


def _spectral_flatness(frame: np.ndarray) -> float:
    spectrum = np.abs(np.fft.rfft(frame)) + 1e-10
    geo_mean = np.exp(np.mean(np.log(spectrum)))
    arith_mean = np.mean(spectrum)
    return float(geo_mean / arith_mean)


def _estimate_pitch(frame: np.ndarray, sample_rate: int) -> float:
    """Simple autocorrelation-based pitch estimate; returns 0 if unvoiced/silent."""
    frame = frame - frame.mean()
    if np.max(np.abs(frame)) < 1e-4:
        return 0.0
    corr = np.correlate(frame, frame, mode="full")[len(frame) - 1 :]
    min_lag, max_lag = sample_rate // 400, sample_rate // 60  # 60Hz-400Hz voice range
    if max_lag >= len(corr):
        return 0.0
    segment = corr[min_lag:max_lag]
    if len(segment) == 0 or segment.max() <= 0:
        return 0.0
    peak_lag = min_lag + int(np.argmax(segment))
    return float(sample_rate / peak_lag)


class AudioDetector(BaseDetector):
    name = "audio_analysis"

    def analyze(self, frames: list[ExtractedFrame], metadata: VideoMetadata, video_path: Path) -> DetectorResult:
        audio = extract_audio_waveform(video_path)
        if audio is None:
            return DetectorResult(
                name=self.name, ai_score=0.0, confidence=0.0,
                summary="No audio track detected; audio analysis skipped",
            )

        sample_rate, samples = audio
        frames_arr = _frame_signal(samples, sample_rate)
        if len(frames_arr) < 10:
            return DetectorResult(
                name=self.name, ai_score=0.0, confidence=0.0,
                summary="Audio track too short for reliable analysis",
            )

        flatness = np.array([_spectral_flatness(f) for f in frames_arr])
        pitches = np.array([_estimate_pitch(f, sample_rate) for f in frames_arr])
        voiced_pitches = pitches[pitches > 0]

        noise_floor = float(np.percentile(np.abs(samples), 5))
        flatness_std = float(np.std(flatness))
        pitch_cv = float(np.std(voiced_pitches) / (np.mean(voiced_pitches) + 1e-6)) if len(voiced_pitches) > 20 else None

        indicators = []
        score = 0.0

        if flatness_std < 0.02:
            indicators.append("Unusually uniform spectral flatness across the track (synthetic-speech signature)")
            score += 0.35

        if noise_floor < 1e-4:
            indicators.append("Near-zero noise floor — missing natural room ambience/microphone noise")
            score += 0.25

        if pitch_cv is not None and pitch_cv < 0.08:
            indicators.append("Pitch contour is unnaturally flat/monotone (possible TTS or voice conversion)")
            score += 0.3

        score = min(score, 1.0)
        confidence = 0.6 if pitch_cv is not None else 0.4

        return DetectorResult(
            name=self.name, ai_score=score, confidence=confidence,
            summary="Audio track shows synthetic-speech indicators" if score > 0.3 else "Audio track sounds natural",
            indicators=indicators,
            details={
                "flatness_std": flatness_std,
                "noise_floor": noise_floor,
                "pitch_coefficient_of_variation": pitch_cv,
            },
        )
