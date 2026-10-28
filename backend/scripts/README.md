# Evaluation & calibration scripts

## Regression testing (use this regularly)

- `known_videos_manifest.json` — ground-truth labels for real failure-case videos found during
  testing. **Add every new misclassification here** — this is the only thing standing between
  "accuracy" and a number someone made up.
- `evaluate_known_videos.py` — runs every manifest video through the live API and reports
  accuracy/precision/recall + a confusion matrix. Run before and after any ensemble/detector
  change instead of eyeballing a single video.

  ```bash
  python scripts/evaluate_known_videos.py --video-dir "C:/path/to/your/videos" --output report.json
  ```

  Requires the backend API + a Celery worker running (hits real HTTP endpoints end-to-end).

## Calibration model training (experimental, NOT currently deployed)

- `build_video_features.py` — pulls per-detector score vectors for the manifest videos from
  `/api/history` (run `evaluate_known_videos.py` first so the results exist).
- `build_image_features.py` — scores each image in `datasets/RealOrAI-dataset-main/` through
  the same 8 detectors (treated as single-frame "videos").
- `train_calibration_model.py` — combines both feature sets and fits a logistic regression to
  replace the hand-tuned ensemble weights, with leave-one-out cross-validated metrics.

**Current status: tried once (2026-08-04), rejected.** The RealOrAI image dataset (CC12M real
photos vs. MidJourney art) is the wrong domain for this problem — it doesn't represent frames
from AI *video* generators or real camera/phone footage, so the trained model only scored 61.4%
cross-validated accuracy, worse than the existing hand-tuned ensemble (85.7% on the video test
set). See `README.md`'s "Known gaps" section and `calibration_model_metrics.json` for the full
numbers. `app/data/calibration_model.joblib` is *not* loaded by the running app.

To retry this properly, the missing ingredient is a **labeled video-frame dataset** (real
camera/phone footage vs. AI video generator output), not just any AI-vs-real image dataset —
domain match matters more than raw example count.
