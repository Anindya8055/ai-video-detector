from app.detectors.generative_artifact_detector import GenerativeArtifactDetector


def test_skips_gracefully_when_model_unavailable(monkeypatch, video_metadata, noisy_frames):
    monkeypatch.setattr(GenerativeArtifactDetector, "_get_pipeline", lambda self: None)
    result = GenerativeArtifactDetector().analyze(noisy_frames, video_metadata, None)
    assert result.ai_score == 0.0
    assert result.confidence == 0.0
    assert "unavailable" in result.summary.lower()


def test_empty_frames_skips_gracefully(monkeypatch, video_metadata):
    monkeypatch.setattr(GenerativeArtifactDetector, "_get_pipeline", lambda self: object())
    result = GenerativeArtifactDetector().analyze([], video_metadata, None)
    assert result.ai_score == 0.0
    assert result.confidence == 0.0


def test_uses_artificial_label_score(monkeypatch, video_metadata, noisy_frames):
    """The pipeline is called once with a batch of images and returns one prediction
    list per image — verify batched calling convention and per-frame score extraction."""
    fake_pipeline_calls = []

    def fake_pipeline(images, top_k=None):
        fake_pipeline_calls.append(images)
        return [[{"label": "artificial", "score": 0.9}, {"label": "human", "score": 0.1}] for _ in images]

    monkeypatch.setattr(GenerativeArtifactDetector, "_get_pipeline", lambda self: fake_pipeline)
    result = GenerativeArtifactDetector().analyze(noisy_frames, video_metadata, None)
    assert result.ai_score > 0.8
    assert len(fake_pipeline_calls) == 1  # batched into a single call, not one per frame
    assert "Generative-artifact classifier score above threshold" in result.indicators
