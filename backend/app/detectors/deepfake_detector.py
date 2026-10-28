"""Deepfake / AI-generation classifier backed by a pretrained image-classification model.

Uses a HuggingFace Vision Transformer fine-tuned for deepfake detection, run per-sampled-frame
and averaged. Falls back gracefully (score=0, low confidence) if the model cannot be loaded
(e.g. no internet access on first run) so the rest of the pipeline still functions.
"""
from __future__ import annotations

import logging

import numpy as np
import torch
from PIL import Image

from app.config import settings
from app.detectors.base import BaseDetector
from app.models.schemas import DetectorResult, VideoMetadata
from app.utils.model_loading import load_pipeline_offline_first
from app.video_processing.extractor import ExtractedFrame

logger = logging.getLogger(__name__)

MODEL_ID = "prithivMLmods/deepfake-detector-model-v1"


class DeepfakeDetector(BaseDetector):
    name = "deepfake_ensemble"
    _pipeline = None
    _load_failed = False

    def _get_pipeline(self):
        if self._pipeline is not None or DeepfakeDetector._load_failed:
            return self._pipeline
        try:
            device = 0 if torch.cuda.is_available() else -1
            DeepfakeDetector._pipeline = load_pipeline_offline_first(
                "image-classification", MODEL_ID, device,
            )
        except Exception as exc:  # model download/network failure, etc.
            logger.warning("Deepfake model unavailable, skipping ensemble model: %s", exc)
            DeepfakeDetector._load_failed = True
            DeepfakeDetector._pipeline = None
        return DeepfakeDetector._pipeline

    def analyze(self, frames: list[ExtractedFrame], metadata: VideoMetadata, video_path=None) -> DetectorResult:
        clf = self._get_pipeline()
        if clf is None or not frames:
            return DetectorResult(
                name=self.name, ai_score=0.0, confidence=0.0,
                summary="Deepfake classifier model unavailable (offline) — relying on other detectors",
            )

        step = max(1, len(frames) // 8)  # cap inference to ~8 frames for speed on CPU
        sampled = frames[::step][:8]
        images = [Image.fromarray(f.image[:, :, ::-1]) for f in sampled]  # BGR -> RGB

        # Batch all frames into a single pipeline call instead of one-at-a-time — cuts
        # per-call overhead substantially on CPU, with identical per-frame results.
        batch_preds = clf(images, top_k=None) if images else []

        scores = []
        for preds in batch_preds:
            fake_prob = 0.0
            for p in preds:
                label = p["label"].lower()
                if any(t in label for t in ("fake", "ai", "synthetic", "gan", "deepfake")):
                    fake_prob = max(fake_prob, p["score"])
            scores.append(fake_prob)

        mean_score = float(np.mean(scores)) if scores else 0.0
        std_score = float(np.std(scores)) if scores else 0.0
        confidence = max(0.4, 1.0 - std_score)

        return DetectorResult(
            name=self.name, ai_score=mean_score, confidence=confidence,
            summary="Deepfake model flags this content as likely AI-generated" if mean_score > 0.5
                     else "Deepfake model finds content consistent with authentic footage",
            indicators=["Pretrained deepfake classifier score above threshold"] if mean_score > 0.5 else [],
            details={"per_frame_scores": scores, "model": MODEL_ID},
        )
