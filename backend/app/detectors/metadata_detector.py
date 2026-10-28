"""Flags metadata patterns commonly associated with AI-generation / editing pipelines."""
from __future__ import annotations

from app.detectors.base import BaseDetector
from app.models.schemas import DetectorResult, VideoMetadata
from app.video_processing.extractor import ExtractedFrame

# Encoders/tags frequently emitted by AI video generation & editing tools.
#
# Deliberately narrow: only distinctive product names, not generic infrastructure tags.
# "lavf" (ffmpeg libavformat) and "google" were removed after real-world testing showed
# both appear on ordinary re-encoded/YouTube-hosted video — YouTube's own transcoding
# pipeline is Google infrastructure and stamps "Google" on every upload regardless of
# content, so that token was pure noise, not signal.
SUSPICIOUS_ENCODER_TOKENS = (
    "runwayml", "pika", "stable-diffusion", "sora", "synthesia",
    "gen-2", "gen-3", "kling", "hailuo", "luma", "animatediff",
)
# Frame rates commonly emitted by diffusion/video-gen pipelines (8/12/24 exactly, no drift).
AI_TYPICAL_FPS = {8.0, 12.0, 16.0, 24.0}


class MetadataDetector(BaseDetector):
    name = "metadata"

    def analyze(self, frames: list[ExtractedFrame], metadata: VideoMetadata, video_path=None) -> DetectorResult:
        indicators: list[str] = []
        score = 0.0

        encoder = (metadata.encoder or "").lower()
        if any(tok in encoder for tok in SUSPICIOUS_ENCODER_TOKENS):
            indicators.append(f"Encoder tag '{metadata.encoder}' matches known AI-generation tooling")
            score += 0.5

        if metadata.fps in AI_TYPICAL_FPS:
            indicators.append(f"Exact {metadata.fps:g} FPS is common in AI video generation output")
            score += 0.15

        if metadata.bitrate_kbps is not None and metadata.width and metadata.height:
            expected_min_kbps = (metadata.width * metadata.height) / 5000
            if metadata.bitrate_kbps < expected_min_kbps * 0.3:
                indicators.append("Bitrate is unusually low relative to resolution")
                score += 0.1

        if not metadata.encoder:
            indicators.append("No encoder/software metadata present (stripped or synthetic)")
            score += 0.1

        score = min(score, 1.0)
        confidence = 0.9 if indicators else 0.6
        summary = (
            "Metadata shows indicators consistent with AI-generation tooling"
            if score > 0.3 else "No strong metadata anomalies detected"
        )
        return DetectorResult(
            name=self.name, ai_score=score, confidence=confidence,
            summary=summary, indicators=indicators,
            details={"encoder": metadata.encoder, "fps": metadata.fps, "bitrate_kbps": metadata.bitrate_kbps},
        )
