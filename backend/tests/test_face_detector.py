import numpy as np

from app.detectors.face_detector import FaceDetector, detect_faces
from app.video_processing.extractor import ExtractedFrame


def test_blank_image_has_no_faces():
    blank = np.zeros((240, 320, 3), dtype=np.uint8)
    assert detect_faces(blank) == []


def test_detector_handles_no_faces_gracefully(video_metadata):
    blank = np.zeros((240, 320, 3), dtype=np.uint8)
    frames = [ExtractedFrame(index=i, timestamp=i * 0.1, image=blank) for i in range(5)]
    result = FaceDetector().analyze(frames, video_metadata, None)
    assert result.ai_score == 0.0
    assert result.details["max_faces"] == 0
