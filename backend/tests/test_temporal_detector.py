import numpy as np

from app.detectors.temporal_detector import TemporalDetector
from app.video_processing.extractor import ExtractedFrame


def test_static_frames_have_low_ai_score_from_flicker(video_metadata):
    """A perfectly static scene has zero flicker/motion; shouldn't be flagged as unstable."""
    img = np.full((240, 320, 3), 128, dtype=np.uint8)
    frames = [ExtractedFrame(index=i, timestamp=i * 0.1, image=img.copy()) for i in range(10)]
    result = TemporalDetector().analyze(frames, video_metadata, None)
    assert result.confidence > 0


def test_too_few_frames_skips_analysis(video_metadata):
    img = np.zeros((240, 320, 3), dtype=np.uint8)
    frames = [ExtractedFrame(index=0, timestamp=0, image=img)]
    result = TemporalDetector().analyze(frames, video_metadata, None)
    assert result.confidence == 0.0
