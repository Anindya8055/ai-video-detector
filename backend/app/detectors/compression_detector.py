"""Compression forensics: JPEG/H.264 blockiness and cross-frame sensor-noise consistency.

Real camera footage carries sensor noise that is spatially uniform in statistics but never
perfectly periodic; heavy compression (or re-encoding synthetic output) introduces regular
8x8 block-boundary discontinuities. AI-rendered or over-denoised frames also show a
suspiciously *low* and *uniform* noise residual compared to genuine sensor noise.
"""
from __future__ import annotations

from pathlib import Path

import cv2
import numpy as np

from app.detectors.base import BaseDetector
from app.models.schemas import DetectorResult, VideoMetadata
from app.video_processing.extractor import ExtractedFrame

BLOCK_SIZE = 8


def _blockiness_score(gray: np.ndarray) -> float:
    """Ratio of gradient energy concentrated exactly at 8px block boundaries vs. elsewhere."""
    gray = gray.astype(np.float32)
    h, w = gray.shape
    h -= h % BLOCK_SIZE
    w -= w % BLOCK_SIZE
    gray = gray[:h, :w]

    dx = np.abs(np.diff(gray, axis=1))
    boundary_cols = np.arange(BLOCK_SIZE - 1, w - 1, BLOCK_SIZE)
    boundary_energy = dx[:, boundary_cols].mean() if len(boundary_cols) else 0.0
    overall_energy = dx.mean() + 1e-8
    return float(boundary_energy / overall_energy)


def _noise_residual(gray: np.ndarray) -> np.ndarray:
    blurred = cv2.GaussianBlur(gray, (3, 3), 0)
    return gray.astype(np.float32) - blurred.astype(np.float32)


class CompressionDetector(BaseDetector):
    name = "compression_analysis"

    def analyze(self, frames: list[ExtractedFrame], metadata: VideoMetadata, video_path: Path = None) -> DetectorResult:
        if not frames:
            return DetectorResult(name=self.name, ai_score=0.0, confidence=0.0, summary="No frames to analyze")

        blockiness_scores = []
        noise_stds = []

        for f in frames:
            gray = cv2.cvtColor(f.image, cv2.COLOR_BGR2GRAY)
            blockiness_scores.append(_blockiness_score(gray))
            residual = _noise_residual(gray)
            noise_stds.append(float(residual.std()))

        mean_blockiness = float(np.mean(blockiness_scores))
        mean_noise_std = float(np.mean(noise_stds))
        noise_consistency = float(np.std(noise_stds) / (mean_noise_std + 1e-6))

        indicators = []
        score = 0.0

        if mean_blockiness > 1.8:
            indicators.append("Strong periodic block-boundary artifacts (heavy/double compression)")
            score += 0.3

        # Real sensor noise sits in a moderate, fairly consistent range; over-clean AI frames
        # collapse toward near-zero, while heavily re-encoded/denoised footage is also very low.
        if mean_noise_std < 1.2:
            indicators.append("Noise residual is unusually low, consistent with AI rendering or heavy denoising")
            score += 0.35

        if noise_consistency < 0.15 and mean_noise_std < 3.0:
            indicators.append("Noise pattern is suspiciously uniform across frames (synthetic noise / GAN residual)")
            score += 0.2

        score = min(score, 1.0)
        return DetectorResult(
            name=self.name, ai_score=score, confidence=0.6,
            summary="Compression/noise artifacts consistent with synthetic rendering" if score > 0.3
                     else "Compression and noise characteristics look natural",
            indicators=indicators,
            details={
                "mean_blockiness": mean_blockiness,
                "mean_noise_std": mean_noise_std,
                "noise_consistency": noise_consistency,
            },
        )
