"""AI-generated visual artifact classifier, complementing the face-swap-oriented deepfake model.

`deepfake_ensemble` (prithivMLmods/deepfake-detector-model-v1) is trained on classic
face-swap/reenactment deepfake datasets (FaceForensics++-era) — it looks for identity-blend
artifacts around faces. Modern text-to-video diffusion output (Sora/Veo/Gen-3 class) fails in
a completely different way: texture/color/frequency signatures characteristic of diffusion
image synthesis, with or without a face in frame. Organika/sdxl-detector is fine-tuned
specifically on modern (SDXL-era) diffusion output and is a much closer match for that failure
mode, run here per-sampled-frame exactly like the deepfake model.
"""
from __future__ import annotations

import logging

import numpy as np
import torch
from PIL import Image

from app.detectors.base import BaseDetector
from app.models.schemas import DetectorResult, VideoMetadata
from app.utils.model_loading import load_pipeline_offline_first
from app.video_processing.extractor import ExtractedFrame

logger = logging.getLogger(__name__)

MODEL_ID = "Organika/sdxl-detector"


class GenerativeArtifactDetector(BaseDetector):
    name = "generative_artifact"
    _pipeline = None
    _load_failed = False

    def _get_pipeline(self):
        if self._pipeline is not None or GenerativeArtifactDetector._load_failed:
            return self._pipeline
        try:
            device = 0 if torch.cuda.is_available() else -1
            GenerativeArtifactDetector._pipeline = load_pipeline_offline_first(
                "image-classification", MODEL_ID, device,
            )
        except Exception as exc:  # model download/network failure, etc.
            logger.warning("Generative-artifact model unavailable, skipping: %s", exc)
            GenerativeArtifactDetector._load_failed = True
            GenerativeArtifactDetector._pipeline = None
        return GenerativeArtifactDetector._pipeline

    def analyze(self, frames: list[ExtractedFrame], metadata: VideoMetadata, video_path=None) -> DetectorResult:
        clf = self._get_pipeline()
        if clf is None or not frames:
            return DetectorResult(
                name=self.name, ai_score=0.0, confidence=0.0,
                summary="Generative-artifact classifier model unavailable (offline) — relying on other detectors",
            )

        step = max(1, len(frames) // 8)  # cap inference to ~8 frames for speed on CPU
        sampled = frames[::step][:8]
        images = [Image.fromarray(f.image[:, :, ::-1]) for f in sampled]  # BGR -> RGB

        # Batch all frames into a single pipeline call instead of one-at-a-time — cuts
        # per-call overhead substantially on CPU, with identical per-frame results.
        batch_preds = clf(images, top_k=None) if images else []

        scores = []
        for preds in batch_preds:
            artificial_prob = next((p["score"] for p in preds if p["label"].lower() == "artificial"), 0.0)
            scores.append(artificial_prob)

        mean_score = float(np.mean(scores)) if scores else 0.0
        std_score = float(np.std(scores)) if scores else 0.0
        confidence = max(0.4, 1.0 - std_score)

        return DetectorResult(
            name=self.name, ai_score=mean_score, confidence=confidence,
            summary="Frames show diffusion-model visual artifacts consistent with AI generation" if mean_score > 0.5
                     else "Frames do not show typical diffusion-model visual artifacts",
            indicators=["Generative-artifact classifier score above threshold"] if mean_score > 0.5 else [],
            details={"per_frame_scores": scores, "model": MODEL_ID},
        )
