"""Temporal consistency: optical flow smoothness, flicker, and inter-frame stability."""
from __future__ import annotations

import cv2
import numpy as np

from app.detectors.base import BaseDetector
from app.models.schemas import DetectorResult, VideoMetadata
from app.video_processing.extractor import ExtractedFrame


class TemporalDetector(BaseDetector):
    name = "temporal_consistency"

    def analyze(self, frames: list[ExtractedFrame], metadata: VideoMetadata, video_path=None) -> DetectorResult:
        if len(frames) < 3:
            return DetectorResult(name=self.name, ai_score=0.0, confidence=0.0, summary="Not enough frames for temporal analysis")

        grays = [cv2.cvtColor(cv2.resize(f.image, (320, 180)), cv2.COLOR_BGR2GRAY) for f in frames]

        flow_magnitudes: list[float] = []
        brightness_deltas: list[float] = []
        flow_variances: list[float] = []

        for i in range(1, len(grays)):
            flow = cv2.calcOpticalFlowFarneback(grays[i - 1], grays[i], None, 0.5, 3, 15, 3, 5, 1.2, 0)
            mag, _ = cv2.cartToPolar(flow[..., 0], flow[..., 1])
            flow_magnitudes.append(float(mag.mean()))
            flow_variances.append(float(mag.std()))
            brightness_deltas.append(float(abs(grays[i].mean() - grays[i - 1].mean())))

        flicker_score = float(np.std(brightness_deltas) / (np.mean(brightness_deltas) + 1e-6))
        flicker_score = min(flicker_score / 3.0, 1.0)

        # Unnaturally uniform optical flow (near-zero variance) suggests frame
        # interpolation / diffusion temporal smoothing rather than real camera motion.
        mean_flow_var = float(np.mean(flow_variances))
        smoothness_signal = max(0.0, 1.0 - mean_flow_var / 2.0)

        score = min(1.0, 0.5 * flicker_score + 0.5 * smoothness_signal)

        indicators = []
        if flicker_score > 0.4:
            indicators.append("Elevated brightness flicker between consecutive frames")
        if smoothness_signal > 0.5:
            indicators.append("Optical flow is unnaturally uniform, suggesting synthetic frame interpolation")

        return DetectorResult(
            name=self.name, ai_score=score, confidence=0.7,
            summary="Temporal instability detected" if score > 0.4 else "Temporal consistency looks natural",
            indicators=indicators,
            details={"flicker_score": flicker_score, "mean_flow_variance": mean_flow_var},
        )
