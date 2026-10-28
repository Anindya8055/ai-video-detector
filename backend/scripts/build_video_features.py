"""Extracts per-detector score feature rows for the known labeled videos from job history.

Reads /api/history (already populated by evaluate_known_videos.py's run), matches each
manifest entry to its most recent job result by filename, and writes one feature row per
video (8 detector scores + label) to video_features.csv for the calibration model to train on.
"""
from __future__ import annotations

import csv
import json
from pathlib import Path

import requests

DETECTOR_NAMES = [
    "metadata", "frequency", "temporal_consistency", "face_analysis",
    "compression_analysis", "audio_analysis", "deepfake_ensemble", "generative_artifact",
]


def main() -> None:
    manifest = json.loads((Path(__file__).parent / "known_videos_manifest.json").read_text())
    history = requests.get("http://127.0.0.1:8000/api/history", params={"limit": 200}, timeout=30).json()

    # Most recent job per filename.
    latest_by_filename: dict[str, dict] = {}
    for job in history:
        if job["status"] != "done" or not job.get("result"):
            continue
        fname = job["filename"]
        if fname not in latest_by_filename or job["created_at"] > latest_by_filename[fname]["created_at"]:
            latest_by_filename[fname] = job

    rows = []
    for entry in manifest["videos"]:
        job = latest_by_filename.get(entry["filename"])
        if not job:
            print(f"WARNING: no job history found for {entry['filename']}, skipping")
            continue
        detectors = {d["name"]: d["ai_score"] for d in job["result"]["detectors"]}
        row = {"source": "video", "label": entry["label"]}
        for name in DETECTOR_NAMES:
            row[name] = detectors.get(name, 0.0)
        rows.append(row)
        print(f"{entry['filename']}: {row}")

    out_path = Path(__file__).parent / "video_features.csv"
    with open(out_path, "w", newline="") as f:
        writer = csv.DictWriter(f, fieldnames=["source", "label"] + DETECTOR_NAMES)
        writer.writeheader()
        writer.writerows(rows)
    print(f"\nWrote {len(rows)} video feature rows to {out_path}")


if __name__ == "__main__":
    main()
