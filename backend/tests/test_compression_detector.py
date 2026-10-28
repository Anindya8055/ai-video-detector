from app.detectors.compression_detector import CompressionDetector


def test_noisy_frames_score_lower_than_smooth(noisy_frames, smooth_frames, video_metadata):
    detector = CompressionDetector()
    noisy_result = detector.analyze(noisy_frames, video_metadata, None)
    smooth_result = detector.analyze(smooth_frames, video_metadata, None)
    assert noisy_result.ai_score <= smooth_result.ai_score


def test_empty_frames_returns_zero_confidence(video_metadata):
    result = CompressionDetector().analyze([], video_metadata, None)
    assert result.confidence == 0.0
