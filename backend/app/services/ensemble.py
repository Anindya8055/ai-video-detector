"""Aggregates independent detector outputs into a single verdict + probabilities.

Combines detectors via a noisy-OR (probabilistic union of evidence) rather than a plain
weighted average, by deliberate choice: this tool is tuned to favor catching AI-generated
content over avoiding false positives on real content. A weighted average dilutes a single
very confident detector down with several unrelated heuristics that have nothing to say about
a given video; noisy-OR lets one trustworthy, high-confidence signal drive the score up sharply
instead.

KNOWN TRADE-OFF (validated against real test videos, not theoretical): the pretrained per-frame
classifiers this relies on (`generative_artifact`, `deepfake_ensemble`) are not perfectly
calibrated. `generative_artifact` in particular is a still-image AI-art detector and can score
90%+ on heavily-filtered/stylized real footage (documented failure mode: these classifiers
overrely on global stylistic artifacts like sharpness and color grading rather than genuine
forensic signal). With this aggregation, that means some real videos — especially heavily
edited/filtered short-form content — will be flagged as "Possibly/Likely AI" too. That's an
accepted cost here in exchange for reliably catching genuine AI-generated video (verified: a
real Gemini/Veo-generated clip scores ~99% under this scheme vs. ~34% under a plain weighted
average). If false positives on real content become the bigger problem in practice, switch back
to a confidence-weighted average (see git history) — that direction was tried and reverted for
the opposite reason.

`deepfake_ensemble` SPECIFICALLY DEMOTED (2026-08-04): across every real test video run through
this tool, its raw score (44-70%) was consistently *higher* than on the one confirmed
true-positive AI video (40.5%) — i.e. its score does not correlate with ground truth in this
sample. It looks for face-swap/reenactment artifacts (FaceForensics++-era training) and appears
to false-fire on ordinary real footage with faces. Demoted to the same trust tier as the weakest
heuristics so it can still corroborate other signals but can no longer single-handedly drive a
verdict up the way `generative_artifact` (which at least showed real separation on the Gemini
case) still can.
"""
from __future__ import annotations

from app.models.schemas import DetectorResult, Verdict

# Relative trust weight per detector — used to scale how much of a detector's own
# score/confidence we take at face value in the noisy-OR combination below, not as a share
# of a weighted average.
DETECTOR_WEIGHTS = {
    "deepfake_ensemble": 0.08,
    "generative_artifact": 0.22,
    "frequency": 0.12,
    "temporal_consistency": 0.12,
    "face_analysis": 0.06,
    "metadata": 0.12,
    "compression_analysis": 0.08,
    "audio_analysis": 0.06,
}

_MAX_WEIGHT = max(DETECTOR_WEIGHTS.values())


def aggregate(results: list[DetectorResult]) -> tuple[float, float, float, Verdict]:
    """Returns (ai_probability, confidence, manipulation_score, verdict)."""
    effective_scores = []
    confidences = []

    for r in results:
        if r.confidence <= 0:
            continue
        weight = DETECTOR_WEIGHTS.get(r.name, 0.1)
        trust = weight / _MAX_WEIGHT
        effective_scores.append(r.ai_score * r.confidence * trust)
        confidences.append(r.confidence)

    ai_probability = 1.0
    for effective in effective_scores:
        ai_probability *= (1.0 - max(0.0, min(1.0, effective)))
    ai_probability = 1.0 - ai_probability
    ai_probability = max(0.0, min(1.0, ai_probability))

    confidence = sum(confidences) / len(confidences) if confidences else 0.0
    manipulation_score = max((r.ai_score for r in results if r.name != "metadata"), default=0.0)

    verdict = _verdict_for(ai_probability)
    return ai_probability, confidence, manipulation_score, verdict


def _verdict_for(ai_probability: float) -> Verdict:
    if ai_probability >= 0.8:
        return Verdict.LIKELY_AI
    if ai_probability >= 0.6:
        return Verdict.POSSIBLY_AI
    if ai_probability >= 0.4:
        return Verdict.UNCERTAIN
    if ai_probability >= 0.2:
        return Verdict.POSSIBLY_REAL
    return Verdict.LIKELY_REAL
