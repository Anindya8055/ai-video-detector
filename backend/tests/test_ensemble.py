from app.models.schemas import DetectorResult, Verdict
from app.services.ensemble import aggregate


def _result(name: str, ai_score: float, confidence: float = 0.8) -> DetectorResult:
    return DetectorResult(name=name, ai_score=ai_score, confidence=confidence, summary="test")


def test_all_high_scores_yield_likely_ai():
    results = [_result(n, 0.95) for n in ("deepfake_ensemble", "frequency", "temporal_consistency", "metadata")]
    ai_prob, confidence, manipulation, verdict = aggregate(results)
    assert verdict == Verdict.LIKELY_AI
    assert ai_prob > 0.8


def test_all_low_scores_yield_likely_real():
    results = [_result(n, 0.05) for n in ("deepfake_ensemble", "frequency", "temporal_consistency", "metadata")]
    ai_prob, confidence, manipulation, verdict = aggregate(results)
    assert verdict == Verdict.LIKELY_REAL
    assert ai_prob < 0.2


def test_zero_confidence_detectors_are_excluded():
    results = [
        _result("generative_artifact", 0.9, confidence=0.9),
        _result("frequency", 0.1, confidence=0.0),  # should not drag the average down
    ]
    ai_prob, _, _, _ = aggregate(results)
    assert ai_prob > 0.5


def test_empty_results_returns_safe_defaults():
    ai_prob, confidence, manipulation, verdict = aggregate([])
    assert ai_prob == 0.0
    assert confidence == 0.0
    assert verdict == Verdict.LIKELY_REAL


def test_single_highly_confident_detector_drives_the_verdict():
    """Deliberate design choice (see ensemble.py module docstring): this tool favors catching
    AI-generated content over avoiding false positives, so one very confident, well-trusted
    detector (generative_artifact) can push the verdict to Likely/Possibly AI even when other
    unrelated heuristics see nothing wrong. Verified against a real Gemini-generated test video
    that a plain weighted average scored only ~34% (missed) but this scheme correctly scores
    ~99% (caught). Known accepted cost: some heavily-filtered real videos will also score high
    (see ensemble.py docstring and README "Known gaps")."""
    results = [
        _result("generative_artifact", 0.987, confidence=0.996),
        _result("metadata", 0.15, confidence=0.9),
        _result("deepfake_ensemble", 0.405, confidence=0.924),
        _result("temporal_consistency", 0.267, confidence=0.7),
        _result("face_analysis", 0.2, confidence=0.65),
        _result("frequency", 0.001, confidence=0.75),
        _result("compression_analysis", 0.0, confidence=0.6),
        _result("audio_analysis", 0.0, confidence=0.6),
    ]
    ai_prob, _, _, verdict = aggregate(results)
    assert ai_prob > 0.9
    assert verdict in (Verdict.LIKELY_AI, Verdict.POSSIBLY_AI)


def test_deepfake_ensemble_alone_cannot_convict():
    """Regression: deepfake_ensemble's raw score was found (via real-video testing) to be
    consistently HIGHER on real content (44-70%) than on the one confirmed true-positive AI
    video (40.5%) — it does not correlate with ground truth in that sample. Demoted to a low
    trust weight; a lone elevated score from it must not push the verdict past Uncertain."""
    results = [
        _result("deepfake_ensemble", 0.7, confidence=0.95),
        _result("metadata", 0.0, confidence=0.9),
        _result("generative_artifact", 0.1, confidence=0.7),
        _result("temporal_consistency", 0.1, confidence=0.7),
        _result("face_analysis", 0.1, confidence=0.65),
        _result("frequency", 0.0, confidence=0.75),
        _result("compression_analysis", 0.0, confidence=0.6),
        _result("audio_analysis", 0.0, confidence=0.6),
    ]
    ai_prob, _, _, verdict = aggregate(results)
    assert verdict not in (Verdict.LIKELY_AI, Verdict.POSSIBLY_AI)
