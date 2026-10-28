"""Frequency-domain analysis: FFT spectra to surface GAN/diffusion fingerprints.

GAN upsampling (transposed conv / pixel-shuffle) leaves periodic grid artifacts
in the frequency spectrum; diffusion models tend to under-represent high-frequency
energy relative to camera sensor noise. We quantify both signatures.
"""
from __future__ import annotations

import cv2
import numpy as np

from app.detectors.base import BaseDetector
from app.models.schemas import DetectorResult, VideoMetadata
from app.video_processing.extractor import ExtractedFrame


def _fft_magnitude(gray: np.ndarray) -> np.ndarray:
    f = np.fft.fft2(gray)
    fshift = np.fft.fftshift(f)
    return np.log(np.abs(fshift) + 1e-8)


def _high_freq_energy_ratio(mag: np.ndarray) -> float:
    h, w = mag.shape
    cy, cx = h // 2, w // 2
    radius = min(h, w) // 6
    y, x = np.ogrid[:h, :w]
    mask_low = (x - cx) ** 2 + (y - cy) ** 2 <= radius ** 2
    low_energy = mag[mask_low].sum()
    total_energy = mag.sum() + 1e-8
    return float(1.0 - low_energy / total_energy)


def _periodicity_score(mag: np.ndarray) -> float:
    """Detect strong, regularly-spaced spectral peaks typical of GAN upsampling grids."""
    norm = (mag - mag.min()) / (np.ptp(mag) + 1e-8)
    thresh = norm > 0.85
    peak_ratio = thresh.sum() / thresh.size
    return float(min(peak_ratio * 20, 1.0))


class FrequencyDetector(BaseDetector):
    name = "frequency"

    def analyze(self, frames: list[ExtractedFrame], metadata: VideoMetadata, video_path=None) -> DetectorResult:
        if not frames:
            return DetectorResult(name=self.name, ai_score=0.0, confidence=0.0, summary="No frames to analyze")

        hf_ratios, periodicities = [], []
        for f in frames:
            gray = cv2.cvtColor(f.image, cv2.COLOR_BGR2GRAY)
            gray = cv2.resize(gray, (256, 256))
            mag = _fft_magnitude(gray)
            hf_ratios.append(_high_freq_energy_ratio(mag))
            periodicities.append(_periodicity_score(mag))

        mean_hf = float(np.mean(hf_ratios))
        mean_periodicity = float(np.mean(periodicities))

        # Real camera footage: rich high-frequency sensor noise -> higher hf ratio.
        # AI-generated: smoother / over-clean spectra (low hf) OR strong periodic grid artifacts.
        low_hf_signal = max(0.0, 0.35 - mean_hf) / 0.35
        score = min(1.0, 0.6 * low_hf_signal + 0.6 * mean_periodicity)

        indicators = []
        if low_hf_signal > 0.3:
            indicators.append("Unusually smooth high-frequency spectrum (denoised/synthetic look)")
        if mean_periodicity > 0.3:
            indicators.append("Periodic spectral peaks consistent with GAN upsampling artifacts")

        return DetectorResult(
            name=self.name, ai_score=score, confidence=0.75,
            summary="Frequency spectrum shows generative artifacts" if score > 0.4 else "Frequency spectrum looks natural",
            indicators=indicators,
            details={"mean_high_freq_ratio": mean_hf, "mean_periodicity": mean_periodicity},
        )
