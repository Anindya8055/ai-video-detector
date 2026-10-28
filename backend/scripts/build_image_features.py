"""Scores each image in the RealOrAI dataset through our detectors and writes feature rows.

Each detector's `analyze()` takes a list of ExtractedFrame + a VideoMetadata + a video_path.
A static image is treated as a single-frame "video": metadata_detector still runs (with a
neutral placeholder VideoMetadata, so its contribution is a constant offset that doesn't bias
the label), temporal_consistency/audio_analysis correctly no-op on <3 frames / no video file
(existing graceful-degradation paths — no special-casing needed here), and the rest
(frequency, face_analysis, compression_analysis, deepfake_ensemble, generative_artifact) run
for real on the single image, exactly as they would on any one video frame.
"""
from __future__ import annotations

import os

# Must be set before transformers/huggingface_hub is imported anywhere in this process —
# see app/celery_app.py for the full explanation. This script is its own process, so it
# needs its own copy of this guard.
os.environ.setdefault("HF_HUB_OFFLINE", "1")
os.environ.setdefault("TRANSFORMERS_OFFLINE", "1")

import csv
import sys
from pathlib import Path

import cv2

sys.path.insert(0, str(Path(__file__).resolve().parent.parent))

from app.detectors.audio_detector import AudioDetector
from app.detectors.compression_detector import CompressionDetector
from app.detectors.deepfake_detector import DeepfakeDetector
from app.detectors.face_detector import FaceDetector
from app.detectors.frequency_detector import FrequencyDetector
from app.detectors.generative_artifact_detector import GenerativeArtifactDetector
from app.detectors.metadata_detector import MetadataDetector
from app.detectors.temporal_detector import TemporalDetector
from app.models.schemas import VideoMetadata
from app.video_processing.extractor import ExtractedFrame

DATASET_DIR = Path(__file__).parent / "datasets" / "RealOrAI-dataset-main"
IMAGES_DIR = DATASET_DIR / "data"
LABELS_CSV = DATASET_DIR / "label.csv"

_DETECTORS = [
    MetadataDetector(), FrequencyDetector(), TemporalDetector(), FaceDetector(),
    CompressionDetector(), AudioDetector(), DeepfakeDetector(), GenerativeArtifactDetector(),
]

_PLACEHOLDER_METADATA = VideoMetadata(
    duration_seconds=0.0, width=0, height=0, fps=0.0, codec="unknown",
    bitrate_kbps=None, container="image", encoder=None, frame_count=1,
)


def score_image(image_path: Path) -> dict[str, float]:
    img = cv2.imread(str(image_path))
    if img is None:
        raise ValueError(f"Could not read image: {image_path}")
    frames = [ExtractedFrame(index=0, timestamp=0.0, image=img)]

    scores: dict[str, float] = {}
    for detector in _DETECTORS:
        try:
            result = detector.analyze(frames, _PLACEHOLDER_METADATA, None)
            scores[detector.name] = result.ai_score
        except Exception as exc:
            print(f"  detector {detector.name} failed on {image_path.name}: {exc}")
            scores[detector.name] = 0.0
    return scores


def main() -> None:
    with open(LABELS_CSV) as f:
        labels = {row["filename"]: row["class"] for row in csv.DictReader(f)}

    rows = []
    filenames = sorted(labels.keys())
    for i, filename in enumerate(filenames, 1):
        image_path = IMAGES_DIR / filename
        if not image_path.is_file():
            print(f"SKIP (missing): {filename}")
            continue
        label = "ai" if labels[filename] == "1" else "real"
        print(f"[{i}/{len(filenames)}] {filename} (label={label}) ...", flush=True)
        scores = score_image(image_path)
        rows.append({"source": "image", "label": label, **scores})

    detector_names = [d.name for d in _DETECTORS]
    out_path = Path(__file__).parent / "image_features.csv"
    with open(out_path, "w", newline="") as f:
        writer = csv.DictWriter(f, fieldnames=["source", "label"] + detector_names)
        writer.writeheader()
        writer.writerows(rows)
    print(f"\nWrote {len(rows)} image feature rows to {out_path}")


if __name__ == "__main__":
    main()
