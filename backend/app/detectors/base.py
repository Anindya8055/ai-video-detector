"""Shared interface every detector module implements."""
from __future__ import annotations

from abc import ABC, abstractmethod
from pathlib import Path

from app.models.schemas import DetectorResult
from app.video_processing.extractor import ExtractedFrame
from app.models.schemas import VideoMetadata


class BaseDetector(ABC):
    """A detector consumes sampled frames (+ metadata, + raw file path) and produces an independent AI-score."""

    name: str = "base"

    @abstractmethod
    def analyze(
        self, frames: list[ExtractedFrame], metadata: VideoMetadata, video_path: Path
    ) -> DetectorResult:
        raise NotImplementedError
