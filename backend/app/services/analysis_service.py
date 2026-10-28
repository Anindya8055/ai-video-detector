"""Orchestrates the full detection pipeline for a single uploaded video."""
from __future__ import annotations

import logging
import time
from datetime import datetime, timezone
from pathlib import Path

import cv2

from app.config import settings
from app.detectors.audio_detector import AudioDetector
from app.detectors.compression_detector import CompressionDetector
from app.detectors.deepfake_detector import DeepfakeDetector
from app.detectors.face_detector import FaceDetector
from app.detectors.frequency_detector import FrequencyDetector
from app.detectors.generative_artifact_detector import GenerativeArtifactDetector
from app.detectors.metadata_detector import MetadataDetector
from app.detectors.temporal_detector import TemporalDetector
from app.models.schemas import AnalysisResult, SuspiciousFrame
from app.services import job_store
from app.services.ensemble import aggregate
from app.video_processing.extractor import extract_frames, probe_metadata

logger = logging.getLogger(__name__)

_DETECTORS = [
    MetadataDetector(), FrequencyDetector(), TemporalDetector(), FaceDetector(),
    CompressionDetector(), AudioDetector(), DeepfakeDetector(), GenerativeArtifactDetector(),
]


def run_analysis(job_id: str, video_path: Path, filename: str) -> AnalysisResult:
    start = time.time()

    job_store.update_progress(job_id, 0.05, "metadata")
    metadata = probe_metadata(video_path)

    job_store.update_progress(job_id, 0.15, "frame_extraction")
    frames = extract_frames(video_path)

    results = []
    n = len(_DETECTORS)
    for i, detector in enumerate(_DETECTORS):
        job_store.update_progress(job_id, 0.2 + 0.65 * (i / n), detector.name)
        try:
            results.append(detector.analyze(frames, metadata, video_path))
        except Exception as exc:
            logger.exception("Detector %s failed", detector.name)
            from app.models.schemas import DetectorResult
            results.append(DetectorResult(name=detector.name, ai_score=0.0, confidence=0.0, summary=f"Detector failed: {exc}"))

    job_store.update_progress(job_id, 0.9, "aggregation")
    ai_probability, confidence, manipulation_score, verdict = aggregate(results)

    faces_detected = max((r.details.get("max_faces", 0) for r in results if r.name == "face_analysis"), default=0)

    # Detectors that actually ran (confidence>0 — excludes ones skipped due to no audio
    # track, offline model, etc.) and flagged this video, so the UI can show how many
    # independent signals actually agree rather than only a single blended percentage.
    available = [r for r in results if r.confidence > 0]
    flagged = [r for r in available if r.ai_score > 0.4]

    suspicious_frames = _pick_suspicious_frames(job_id, frames, results)

    result = AnalysisResult(
        job_id=job_id,
        filename=filename,
        metadata=metadata,
        ai_probability=ai_probability,
        human_probability=1 - ai_probability,
        confidence=confidence,
        manipulation_score=manipulation_score,
        verdict=verdict,
        detectors=results,
        detectors_flagged=len(flagged),
        detectors_total=len(available),
        flagged_detector_names=[r.name for r in flagged],
        suspicious_frames=suspicious_frames,
        faces_detected=faces_detected,
        created_at=datetime.now(timezone.utc),
    )

    logger.info("Analysis for %s completed in %.1fs (ai_probability=%.2f)", job_id, time.time() - start, ai_probability)
    return result


def _pick_suspicious_frames(job_id: str, frames, results, top_k: int = 6) -> list[SuspiciousFrame]:
    """Surface the frames most likely to contain visible manipulation (highest local anomaly).

    Saves each selected frame as a JPEG thumbnail so the frontend can render the actual
    image, not just its score — the source video is deleted after analysis, so this is
    the only place these pixels survive.
    """
    if not frames:
        return []

    deepfake_result = next((r for r in results if r.name == "deepfake_ensemble"), None)
    generative_result = next((r for r in results if r.name == "generative_artifact"), None)
    deepfake_scores = deepfake_result.details.get("per_frame_scores") if deepfake_result else None
    generative_scores = generative_result.details.get("per_frame_scores") if generative_result else None

    # Merge both models' per-frame scores (they sample the same stride), keeping whichever
    # model flagged a given frame more strongly and crediting it in the reason text.
    per_frame_scores: list[tuple[float, str]] | None = None
    if deepfake_scores or generative_scores:
        length = len(deepfake_scores or generative_scores)
        per_frame_scores = []
        for i in range(length):
            df_score = deepfake_scores[i] if deepfake_scores and i < len(deepfake_scores) else 0.0
            ga_score = generative_scores[i] if generative_scores and i < len(generative_scores) else 0.0
            if ga_score >= df_score:
                per_frame_scores.append((ga_score, "generative-artifact"))
            else:
                per_frame_scores.append((df_score, "deepfake"))

    scored: list[tuple[int, float, str]] = []
    if per_frame_scores:
        step = max(1, len(frames) // len(per_frame_scores))
        for i, (score, source) in enumerate(per_frame_scores):
            idx = min(i * step, len(frames) - 1)
            scored.append((idx, score, source))
    else:
        scored = [(i, 0.0, "none") for i in range(len(frames))]

    scored.sort(key=lambda t: t[1], reverse=True)
    top = scored[:top_k]

    job_frames_dir = settings.frames_dir / job_id
    job_frames_dir.mkdir(parents=True, exist_ok=True)

    out = []
    for idx, score, source in top:
        f = frames[idx]
        if score > 0.5 and source == "generative-artifact":
            reason = "High generative-artifact model score"
        elif score > 0.5 and source == "deepfake":
            reason = "High deepfake-model score"
        else:
            reason = "Sampled keyframe for review"

        thumb_path = job_frames_dir / f"frame_{f.index}.jpg"
        cv2.imwrite(str(thumb_path), f.image, [cv2.IMWRITE_JPEG_QUALITY, 85])
        thumbnail_url = f"{settings.api_prefix}/frames/{job_id}/{f.index}"

        out.append(SuspiciousFrame(
            frame_index=f.index, timestamp_seconds=f.timestamp, score=float(score),
            reason=reason, thumbnail_url=thumbnail_url,
        ))
    return out
