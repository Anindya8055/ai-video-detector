"""Trains a logistic regression calibration model on detector scores, replacing hand-tuned
ensemble weights with weights actually fit on labeled data.

Combines video_features.csv (7 real labeled videos, from build_video_features.py) and
image_features.csv (120 RealOrAI images, from build_image_features.py) into one training set,
fits a regularized LogisticRegression with cross-validation, and serializes the model to
app/data/calibration_model.joblib for ensemble.py to load at runtime.

HONEST CAVEAT: ~127 examples is a small dataset. Cross-validated metrics here are the most
truthful accuracy signal this project currently has, but they still carry wide confidence
intervals — this is a first data-driven calibration, not a validated production-grade model.
Re-run this script as more labeled videos are added to known_videos_manifest.json.
"""
from __future__ import annotations

import csv
import json
from pathlib import Path

import joblib
import numpy as np
from sklearn.linear_model import LogisticRegression
from sklearn.model_selection import LeaveOneOut, cross_val_predict
from sklearn.metrics import accuracy_score, precision_score, recall_score, confusion_matrix

DETECTOR_NAMES = [
    "metadata", "frequency", "temporal_consistency", "face_analysis",
    "compression_analysis", "audio_analysis", "deepfake_ensemble", "generative_artifact",
]

SCRIPT_DIR = Path(__file__).parent
MODEL_OUT_PATH = SCRIPT_DIR.parent / "app" / "data" / "calibration_model.joblib"


def load_rows(csv_path: Path) -> list[dict]:
    if not csv_path.is_file():
        return []
    with open(csv_path, newline="") as f:
        return list(csv.DictReader(f))


def main() -> None:
    rows = load_rows(SCRIPT_DIR / "video_features.csv") + load_rows(SCRIPT_DIR / "image_features.csv")
    if len(rows) < 10:
        raise SystemExit(f"Only {len(rows)} labeled rows found — run build_video_features.py and "
                          f"build_image_features.py first.")

    X = np.array([[float(r[name]) for name in DETECTOR_NAMES] for r in rows])
    y = np.array([1 if r["label"] == "ai" else 0 for r in rows])
    sources = [r["source"] for r in rows]

    print(f"Training on {len(rows)} rows ({sources.count('video')} video, {sources.count('image')} image)")
    print(f"Class balance: {int(y.sum())} ai / {int((1 - y).sum())} real")

    # L2-regularized logistic regression — simple, interpretable coefficients, hard to
    # overfit badly even with a small dataset given the regularization.
    model = LogisticRegression(C=1.0, max_iter=1000, class_weight="balanced")

    # Leave-one-out CV: with only ~127 examples, this gives the least biased estimate of
    # real-world accuracy (every prediction is made by a model that never saw that example).
    cv = LeaveOneOut()
    y_pred = cross_val_predict(model, X, y, cv=cv)

    acc = accuracy_score(y, y_pred)
    prec = precision_score(y, y_pred, zero_division=0)
    rec = recall_score(y, y_pred, zero_division=0)
    cm = confusion_matrix(y, y_pred)

    print("\n" + "=" * 60)
    print("Leave-one-out cross-validated performance (honest estimate):")
    print(f"  Accuracy:  {acc * 100:.1f}%")
    print(f"  Precision: {prec * 100:.1f}%")
    print(f"  Recall:    {rec * 100:.1f}%")
    print(f"  Confusion matrix [[TN FP] [FN TP]]:\n{cm}")
    print("=" * 60)

    # Fit the final model on ALL data (the CV loop above was only for honest evaluation).
    model.fit(X, y)
    print("\nLearned coefficients (higher = more weight toward 'ai'):")
    for name, coef in sorted(zip(DETECTOR_NAMES, model.coef_[0]), key=lambda t: -t[1]):
        print(f"  {name:22s} {coef:+.3f}")
    print(f"  intercept: {model.intercept_[0]:+.3f}")

    MODEL_OUT_PATH.parent.mkdir(parents=True, exist_ok=True)
    joblib.dump({"model": model, "detector_names": DETECTOR_NAMES}, MODEL_OUT_PATH)
    print(f"\nSaved calibration model to {MODEL_OUT_PATH}")

    metrics_path = SCRIPT_DIR / "calibration_model_metrics.json"
    metrics_path.write_text(json.dumps({
        "n_rows": len(rows),
        "n_video_rows": sources.count("video"),
        "n_image_rows": sources.count("image"),
        "loo_cv_accuracy": acc,
        "loo_cv_precision": prec,
        "loo_cv_recall": rec,
        "confusion_matrix": cm.tolist(),
        "coefficients": dict(zip(DETECTOR_NAMES, model.coef_[0].tolist())),
        "intercept": float(model.intercept_[0]),
    }, indent=2))
    print(f"Saved metrics to {metrics_path}")


if __name__ == "__main__":
    main()
