"""Shared fixtures: synthetic frames/metadata so detector tests don't need real video files."""
from __future__ import annotations

import numpy as np
import pytest

from app.celery_app import celery_app
from app.models.schemas import VideoMetadata
from app.video_processing.extractor import ExtractedFrame

# Run Celery tasks synchronously in-process during tests — no Redis/worker required.
celery_app.conf.update(task_always_eager=True, task_eager_propagates=True)


@pytest.fixture
def video_metadata() -> VideoMetadata:
    return VideoMetadata(
        duration_seconds=5.0, width=320, height=240, fps=30.0,
        codec="h264", bitrate_kbps=2000.0, container="mp4",
        encoder="HandBrake 1.7", frame_count=150,
    )


@pytest.fixture
def ai_generated_metadata() -> VideoMetadata:
    return VideoMetadata(
        duration_seconds=5.0, width=512, height=512, fps=24.0,
        codec="h264", bitrate_kbps=50.0, container="mp4",
        encoder="stable-diffusion-video", frame_count=120,
    )


def _noisy_frames(n: int = 8, size: tuple[int, int] = (240, 320), seed: int = 0) -> list[ExtractedFrame]:
    rng = np.random.default_rng(seed)
    frames = []
    for i in range(n):
        base = rng.integers(0, 255, (size[0], size[1], 3), dtype=np.uint8)
        frames.append(ExtractedFrame(index=i * 5, timestamp=i * 0.5, image=base))
    return frames


def _smooth_frames(n: int = 8, size: tuple[int, int] = (240, 320)) -> list[ExtractedFrame]:
    """Frames with a slowly-shifting gradient and no per-pixel noise (denoised/synthetic look)."""
    frames = []
    for i in range(n):
        gradient = np.linspace(0, 255, size[1], dtype=np.uint8)
        img = np.tile(gradient, (size[0], 1))
        shift = i * 3
        img = np.roll(img, shift, axis=1)
        rgb = np.stack([img, img, img], axis=-1)
        frames.append(ExtractedFrame(index=i * 5, timestamp=i * 0.5, image=rgb))
    return frames


@pytest.fixture
def noisy_frames() -> list[ExtractedFrame]:
    return _noisy_frames()


@pytest.fixture
def smooth_frames() -> list[ExtractedFrame]:
    return _smooth_frames()
