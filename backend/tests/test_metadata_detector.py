from app.detectors.metadata_detector import MetadataDetector


def test_flags_known_ai_encoder(ai_generated_metadata):
    result = MetadataDetector().analyze([], ai_generated_metadata, None)
    assert result.ai_score > 0.5
    assert any("encoder" in i.lower() for i in result.indicators)


def test_natural_camera_metadata_scores_low(video_metadata):
    result = MetadataDetector().analyze([], video_metadata, None)
    assert result.ai_score < 0.3


def test_typical_ai_fps_adds_signal(video_metadata):
    natural = MetadataDetector().analyze([], video_metadata, None)
    ai_fps_metadata = video_metadata.model_copy(update={"fps": 24.0})
    ai_fps = MetadataDetector().analyze([], ai_fps_metadata, None)
    assert ai_fps.ai_score >= natural.ai_score


def test_google_encoder_tag_is_not_flagged(video_metadata):
    """Regression: real YouTube uploads are also stamped 'Google' by YouTube's own
    transcoding pipeline, so this token was removed as an unreliable, confounded signal
    (see SUSPICIOUS_ENCODER_TOKENS comment) — verify it no longer triggers."""
    google_metadata = video_metadata.model_copy(update={"encoder": "Google"})
    result = MetadataDetector().analyze([], google_metadata, None)
    assert not any("encoder" in i.lower() for i in result.indicators)
