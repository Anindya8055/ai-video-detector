"""Face detection + basic landmark stability using OpenCV's built-in DNN face detector."""
from __future__ import annotations

import cv2
import numpy as np

from app.detectors.base import BaseDetector
from app.models.schemas import DetectorResult, VideoMetadata
from app.video_processing.extractor import ExtractedFrame

_face_cascade = cv2.CascadeClassifier(cv2.data.haarcascades + "haarcascade_frontalface_default.xml")


def detect_faces(image: np.ndarray) -> list[tuple[int, int, int, int]]:
    gray = cv2.cvtColor(image, cv2.COLOR_BGR2GRAY)
    faces = _face_cascade.detectMultiScale(gray, scaleFactor=1.1, minNeighbors=5, minSize=(40, 40))
    return [tuple(map(int, f)) for f in faces]


class FaceDetector(BaseDetector):
    name = "face_analysis"

    def analyze(self, frames: list[ExtractedFrame], metadata: VideoMetadata, video_path=None) -> DetectorResult:
        per_frame_counts = []
        centers_by_frame: list[list[tuple[float, float]]] = []

        for f in frames:
            boxes = detect_faces(f.image)
            per_frame_counts.append(len(boxes))
            centers_by_frame.append([(x + w / 2, y + h / 2) for x, y, w, h in boxes])

        max_faces = max(per_frame_counts) if per_frame_counts else 0
        indicators = []
        score = 0.0

        if max_faces > 0:
            present_counts = [c for c in per_frame_counts if c is not None]
            variability = float(np.std(present_counts))
            if variability > 0.8:
                indicators.append("Face count is unstable across frames (possible swap/re-enactment glitches)")
                score += 0.3

            jitter_scores = []
            for i in range(1, len(centers_by_frame)):
                prev, curr = centers_by_frame[i - 1], centers_by_frame[i]
                if prev and curr:
                    d = np.hypot(curr[0][0] - prev[0][0], curr[0][1] - prev[0][1])
                    jitter_scores.append(d)
            if jitter_scores and float(np.mean(jitter_scores)) > 40:
                indicators.append("Face position jitter exceeds natural head-motion range")
                score += 0.2

        score = min(score, 1.0)
        return DetectorResult(
            name=self.name, ai_score=score, confidence=0.65 if max_faces else 0.3,
            summary=f"Detected up to {max_faces} face(s); " + ("instability found" if indicators else "stable across frames"),
            indicators=indicators,
            details={"max_faces": max_faces, "per_frame_counts": per_frame_counts},
        )
