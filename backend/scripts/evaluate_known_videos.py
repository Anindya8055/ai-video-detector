"""Runs every video in known_videos_manifest.json through the real API and reports accuracy.

This is the regression harness for ensemble/detector tuning: instead of eyeballing whether a
single video's score "feels right" after a change, run this before and after and compare the
confusion matrix. Requires the backend API + a Celery worker to be running (this hits the real
HTTP endpoints end-to-end, exactly like a real user upload).

Usage:
    python scripts/evaluate_known_videos.py --video-dir "C:/Users/Lenovo/Downloads"

Add new failure cases to known_videos_manifest.json as they're found — the manifest is the
source of truth; this script only measures against it.
"""
from __future__ import annotations

import argparse
import json
import sys
import time
from datetime import datetime, timezone
from pathlib import Path

import requests

THRESHOLD = 0.5  # ai_probability >= THRESHOLD counts as a predicted "ai" label


def upload_and_wait(api_base: str, video_path: Path, poll_interval: float = 3.0, timeout: float = 400.0) -> dict:
    with open(video_path, "rb") as f:
        resp = requests.post(f"{api_base}/api/analyze", files={"file": (video_path.name, f, "video/mp4")})
    resp.raise_for_status()
    job_id = resp.json()["job_id"]

    start = time.time()
    while time.time() - start < timeout:
        status_resp = requests.get(f"{api_base}/api/status/{job_id}", timeout=15)
        status_resp.raise_for_status()
        data = status_resp.json()
        if data["status"] == "done":
            return data
        if data["status"] == "failed":
            raise RuntimeError(f"Analysis failed for {video_path.name}: {data.get('error')}")
        time.sleep(poll_interval)
    raise TimeoutError(f"Analysis for {video_path.name} did not finish within {timeout}s")


def main() -> int:
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--video-dir", required=True, help="Directory containing the manifest's video files")
    parser.add_argument("--manifest", default=str(Path(__file__).parent / "known_videos_manifest.json"))
    parser.add_argument("--api-base", default="http://127.0.0.1:8000")
    parser.add_argument("--output", default=None, help="Optional path to write a JSON report")
    args = parser.parse_args()

    manifest = json.loads(Path(args.manifest).read_text())
    video_dir = Path(args.video_dir)

    results = []
    for entry in manifest["videos"]:
        video_path = video_dir / entry["filename"]
        if not video_path.is_file():
            print(f"SKIP (not found): {entry['filename']}")
            continue

        print(f"Analyzing: {entry['filename']} (ground truth: {entry['label']}) ...", flush=True)
        try:
            job = upload_and_wait(args.api_base, video_path)
        except Exception as exc:
            print(f"  ERROR: {exc}")
            results.append({**entry, "error": str(exc)})
            continue

        result = job["result"]
        ai_probability = result["ai_probability"]
        predicted = "ai" if ai_probability >= THRESHOLD else "real"
        correct = predicted == entry["label"]

        results.append({
            **entry,
            "predicted_label": predicted,
            "ai_probability": ai_probability,
            "verdict": result["verdict"],
            "detectors_flagged": result["detectors_flagged"],
            "detectors_total": result["detectors_total"],
            "flagged_detector_names": result["flagged_detector_names"],
            "correct": correct,
        })
        mark = "OK" if correct else "MISCLASSIFIED"
        print(f"  -> {result['verdict']} ({ai_probability * 100:.1f}%) predicted={predicted} {mark}")

    _print_summary(results)

    report = {
        "generated_at": datetime.now(timezone.utc).isoformat(),
        "threshold": THRESHOLD,
        "results": results,
    }
    if args.output:
        Path(args.output).write_text(json.dumps(report, indent=2))
        print(f"\nReport written to {args.output}")

    any_evaluated = any("predicted_label" in r for r in results)
    any_wrong = any(r.get("correct") is False for r in results)
    if not any_evaluated:
        return 2
    return 1 if any_wrong else 0


def _print_summary(results: list[dict]) -> None:
    evaluated = [r for r in results if "predicted_label" in r]
    if not evaluated:
        print("\nNo videos were evaluated (none found on disk).")
        return

    tp = sum(1 for r in evaluated if r["label"] == "ai" and r["predicted_label"] == "ai")
    fn = sum(1 for r in evaluated if r["label"] == "ai" and r["predicted_label"] == "real")
    fp = sum(1 for r in evaluated if r["label"] == "real" and r["predicted_label"] == "ai")
    tn = sum(1 for r in evaluated if r["label"] == "real" and r["predicted_label"] == "real")

    total = len(evaluated)
    accuracy = (tp + tn) / total if total else 0.0
    precision = tp / (tp + fp) if (tp + fp) else float("nan")
    recall = tp / (tp + fn) if (tp + fn) else float("nan")

    print("\n" + "=" * 60)
    print(f"Evaluated {total} video(s)")
    print(f"Confusion matrix:  TP={tp}  FN={fn}  FP={fp}  TN={tn}")
    print(f"Accuracy:  {accuracy * 100:.1f}%")
    print(f"Precision: {precision * 100:.1f}%  (of videos flagged 'ai', how many really were)")
    print(f"Recall:    {recall * 100:.1f}%  (of real AI videos, how many were caught)")
    print("=" * 60)

    misclassified = [r for r in evaluated if not r["correct"]]
    if misclassified:
        print("\nMisclassified:")
        for r in misclassified:
            print(f"  - {r['filename']} (true={r['label']}, predicted={r['predicted_label']}, "
                  f"{r['ai_probability'] * 100:.1f}%, flagged by {r['flagged_detector_names']})")


if __name__ == "__main__":
    sys.exit(main())
