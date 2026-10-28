"""Video metadata and frame extraction utilities built on OpenCV + ffprobe."""
from __future__ import annotations

import json
import subprocess
from dataclasses import dataclass
from pathlib import Path

import cv2
import numpy as np

from app.config import settings
from app.models.schemas import VideoMetadata


@dataclass
class ExtractedFrame:
    index: int
    timestamp: float
    image: np.ndarray


def probe_metadata(video_path: Path) -> VideoMetadata:
    """Read container/codec/encoder metadata via ffprobe, falling back to OpenCV."""
    try:
        cmd = [
            "ffprobe", "-v", "quiet", "-print_format", "json",
            "-show_format", "-show_streams", str(video_path),
        ]
        out = subprocess.run(cmd, capture_output=True, text=True, timeout=30, check=True)
        data = json.loads(out.stdout)
        vstream = next(s for s in data["streams"] if s["codec_type"] == "video")
        fmt = data.get("format", {})
        fps_raw = vstream.get("avg_frame_rate", "0/1")
        num, den = (fps_raw.split("/") + ["1"])[:2]
        fps = float(num) / float(den) if float(den) else 0.0
        bitrate = fmt.get("bit_rate")
        return VideoMetadata(
            duration_seconds=float(fmt.get("duration", 0.0)),
            width=int(vstream.get("width", 0)),
            height=int(vstream.get("height", 0)),
            fps=fps,
            codec=vstream.get("codec_name", "unknown"),
            bitrate_kbps=(float(bitrate) / 1000 if bitrate else None),
            container=fmt.get("format_name", "unknown"),
            encoder=fmt.get("tags", {}).get("encoder"),
            frame_count=int(vstream.get("nb_frames", 0) or 0),
        )
    except Exception:
        return _probe_metadata_opencv(video_path)


def _probe_metadata_opencv(video_path: Path) -> VideoMetadata:
    cap = cv2.VideoCapture(str(video_path))
    if not cap.isOpened():
        raise ValueError(f"Could not open video file: {video_path}")
    fps = cap.get(cv2.CAP_PROP_FPS) or 0.0
    frame_count = int(cap.get(cv2.CAP_PROP_FRAME_COUNT))
    width = int(cap.get(cv2.CAP_PROP_FRAME_WIDTH))
    height = int(cap.get(cv2.CAP_PROP_FRAME_HEIGHT))
    duration = frame_count / fps if fps else 0.0
    cap.release()
    return VideoMetadata(
        duration_seconds=duration, width=width, height=height, fps=fps,
        codec="unknown", bitrate_kbps=None, container=video_path.suffix.lstrip("."),
        encoder=None, frame_count=frame_count,
    )


def extract_frames(video_path: Path, max_frames: int | None = None) -> list[ExtractedFrame]:
    """Adaptively sample frames across the video, capped at max_frames."""
    max_frames = max_frames or settings.max_frames_per_video
    cap = cv2.VideoCapture(str(video_path))
    if not cap.isOpened():
        raise ValueError(f"Could not open video file: {video_path}")

    fps = cap.get(cv2.CAP_PROP_FPS) or 25.0
    total_frames = int(cap.get(cv2.CAP_PROP_FRAME_COUNT))
    if total_frames <= 0:
        total_frames = max_frames

    sample_count = min(max_frames, total_frames) or 1
    indices = np.linspace(0, max(total_frames - 1, 0), sample_count, dtype=int)

    frames: list[ExtractedFrame] = []
    for idx in indices:
        cap.set(cv2.CAP_PROP_POS_FRAMES, int(idx))
        ok, frame = cap.read()
        if not ok:
            continue
        frames.append(ExtractedFrame(index=int(idx), timestamp=idx / fps, image=frame))
    cap.release()
    return frames


def detect_scene_changes(frames: list[ExtractedFrame], threshold: float = 30.0) -> list[int]:
    """Return indices of frames (within the sampled list) with large histogram deltas."""
    changes: list[int] = []
    prev_hist = None
    for i, f in enumerate(frames):
        hist = cv2.calcHist([f.image], [0, 1, 2], None, [8, 8, 8], [0, 256] * 3)
        hist = cv2.normalize(hist, hist).flatten()
        if prev_hist is not None:
            diff = cv2.compareHist(prev_hist, hist, cv2.HISTCMP_CHISQR)
            if diff > threshold:
                changes.append(i)
        prev_hist = hist
    return changes
