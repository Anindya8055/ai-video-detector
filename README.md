# AI Video Detector

![AI Video Detector](docs/cover.jpg)


Multi-signal AI/deepfake video detection platform: FastAPI + PyTorch/OpenCV backend, Next.js 15 frontend.

## Screenshots

**Start screen**

![Start screen](docs/screenshots/start.jpg)

**Analysis result**

![Analysis result](docs/screenshots/result.jpg)

## What's implemented

- **Real pipeline, no mocked results.** Every score comes from actual analysis of the uploaded video.
- **Seven independent detectors**, each producing its own score/confidence/indicators, combined by a weighted ensemble:
  - `metadata` — encoder/codec/bitrate/fps heuristics against known AI-generation tooling signatures.
  - `frequency` — FFT-based high-frequency energy and periodicity (GAN grid artifact) analysis.
  - `temporal_consistency` — optical flow smoothness + brightness flicker across sampled frames.
  - `face_analysis` — OpenCV face detection with position/count stability checks across frames.
  - `compression_analysis` — block-boundary artifact and cross-frame sensor-noise consistency analysis.
  - `audio_analysis` — spectral flatness, pitch-contour variance, and noise-floor checks on the extracted audio track (synthetic-speech/TTS indicators); gracefully skipped if the video has no audio.
  - `deepfake_ensemble` — pretrained HuggingFace image-classification model (`prithivMLmods/deepfake-detector-model-v1`), run per-frame and averaged. Runs on GPU automatically if CUDA is available; degrades gracefully (skipped, not faked) if the model can't be downloaded.
- Weighted ensemble aggregation (`app/services/ensemble.py`) → AI probability, human probability, confidence, manipulation score, verdict.
- **Async processing via Celery + Redis** — `/analyze` enqueues a real background job (`app/tasks/analysis_task.py`) picked up by one or more Celery worker processes, with live progress/stage tracking persisted to a SQLite job store (also serves as scan history). Scales horizontally by running more workers; not limited to one in-process worker.
- **Report export**: JSON (raw result), PDF (formatted report via reportlab), and CSV.
- **Suspicious frame thumbnails**: the top 6 most-flagged sampled frames are saved as JPEGs (`storage/frames/{job_id}/`) and served via `/api/frames/{job_id}/{frame_index}` — the frontend timeline shows the actual frame images (click to enlarge), not just scores. Cleaned up automatically when a job is deleted from history.
- Full upload → analyze → poll → dashboard flow in the frontend, with a real landing page, drag-and-drop uploader, animated confidence rings, detector breakdown cards, metadata grid, and suspicious-frame timeline.
- History page (list + delete).
- **No authentication** — deliberately left open; every job is globally visible/manageable via `/api/*`. Add auth in front of it if this becomes multi-tenant.
- Docker Compose with an nginx reverse proxy (build not yet verified against the current dependency pins, and does not yet include Redis/Celery services — see "Known gaps").
- **Test suite**: 21 backend unit tests (per-detector + ensemble + validation logic) + 3 integration tests (full API flow: upload → poll → result → thumbnail retrieval → PDF/CSV export → history → delete, Celery run in eager/synchronous mode so no broker is needed to run tests) + 7 frontend unit tests.

## Not yet built

Authentication, batch analysis, YouTube/TikTok URL ingestion, and live webcam detection are deferred — the architecture (independent `BaseDetector` subclasses + ensemble weights) is built so each new detector is a drop-in addition without touching the API layer.

## Known gaps

- **Docker build is unverified** against the current `requirements.txt` pins (numpy/torch versions were bumped for Python 3.13 compatibility during local testing; the Docker base image's Python version hasn't been checked against them). `docker-compose.yml` also doesn't yet define `redis`/`celery-worker` services — it still assumes in-process background processing.
- **No auth** — anyone who can reach the API can see/delete anyone else's jobs.
- **Celery worker on Windows requires `--pool=solo`** (the default `prefork` pool isn't supported on Windows) — see run instructions below. On Linux/Docker, the default pool works fine.
- **Detector accuracy is unvalidated at scale.** `backend/scripts/known_videos_manifest.json` + `evaluate_known_videos.py` give a real (if small, n=12) regression baseline: **83.3% accuracy / 60% precision / 100% recall** as of the last run (2026-08-05; grew from n=7 → n=10 → n=12 by adding public-domain videos from archive.org spanning vintage commercials, NASA talking-head/wildlife segments, and a classic hand-drawn cartoon). A logistic-regression calibration model trained on a public 120-image real-vs-AI dataset (`train_calibration_model.py`) was tried as a data-driven replacement for the hand-tuned ensemble weights — **it scored only 61.4% on leave-one-out cross-validation, worse than the hand-tuned ensemble, and was not deployed.** Root cause: that dataset (CC12M photos vs. MidJourney art) is the wrong domain — it doesn't transfer to video frames from AI video generators (Gemini/Veo/PixVerse) vs. real camera/phone footage. The pipeline (`build_video_features.py`, `build_image_features.py`, `train_calibration_model.py`) is reusable the moment there's an actual labeled *video*-frame dataset — a generic AI-image dataset isn't a substitute for one.
- **`deepfake_ensemble` and `generative_artifact` still false-positive on 2 of 12 real videos** — a heavily-edited/multi-face YouTube short (94.7%) and an old film-grain commercial (60.3%). Notably, a highly stylized hand-drawn cartoon and several other diverse real clips (NASA wildlife/talking-head footage) all passed clean, so it's not simply "unusual visual style confuses it" — the failure mode is narrower than that and not yet fully characterized. Precision (60%) is the weak metric to watch; recall has stayed at 100% across every recalibration so far.

## Architecture

```
backend/app/
  api/routes.py          # /analyze /status/{id} /result/{id} /report/{id}/pdf|csv /history endpoints
  celery_app.py           # Celery app config (Redis broker + result backend)
  tasks/analysis_task.py  # the Celery task that runs the pipeline on a worker process
  config.py               # env-driven settings
  models/schemas.py       # pydantic request/response models
  video_processing/       # ffprobe + OpenCV frame extraction, ffmpeg audio extraction
  detectors/               # one independent module per signal (BaseDetector subclasses)
  services/
    analysis_service.py   # orchestrates extraction -> detectors -> aggregation
    ensemble.py            # weighted score aggregation + verdict mapping
    job_store.py            # SQLite-backed job/history persistence
    report_export.py        # PDF/CSV report rendering
  utils/validation.py      # upload extension/magic-byte/size validation

backend/tests/            # pytest: per-detector unit tests + full-flow integration test

frontend/
  app/                     # Next.js App Router pages (landing, /result/[id], /history)
  components/              # UploadZone, Nav, landing sections, result dashboard widgets
  hooks/useJobPolling.ts   # polls /status/{id} until done/failed
  lib/api.ts, lib/utils.ts # typed API client + helpers (each with a .test.ts alongside it)
  store/                   # zustand store
```

## Local development

### Backend

Requires a running Redis instance (Celery's broker + result backend) — e.g. `redis-server`, [Memurai](https://www.memurai.com/) on Windows, or `docker run -p 6379:6379 redis`. Point `AIVD_REDIS_URL` at it if it's not on `localhost:6379`.

```bash
cd backend
python -m venv .venv && .venv/Scripts/activate
pip install -r requirements.txt

# Terminal 1 — the API server
uvicorn app.main:app --reload --port 8000

# Terminal 2 — a Celery worker to actually process uploaded videos
# (--pool=solo is required on Windows; omit it on Linux/macOS/Docker)
celery -A app.celery_app worker --pool=solo --loglevel=info
```

Both must be running — the API only enqueues jobs; the worker does the analysis. `/api/status/{id}` will sit at `queued` forever if no worker is running.

Requires `ffmpeg` on PATH (metadata probing, audio extraction; OpenCV frame extraction works without it as a fallback).
First run downloads the deepfake classifier model from HuggingFace (~300MB) — requires internet access once; cached afterward.

**Note on dependency pins**: `requirements.txt` currently pins `numpy==2.1.3`, `torch==2.6.0`, `torchvision==0.21.0`, `transformers==4.48.0` — these were bumped from the originally-planned versions because Python 3.13 (used in local dev/testing) has no wheels for the older pins. If you deploy on an older Python (3.10-3.12), you can revert to lighter/older versions if desired, but the current pins are verified working.

### Frontend

```bash
cd frontend
npm install
cp .env.local.example .env.local   # point NEXT_PUBLIC_API_URL at your backend
npm run dev
```

### Tests

```bash
# backend — unit + integration (spawns real ffmpeg-generated test videos)
cd backend
pip install -r requirements-dev.txt
pytest -v

# frontend — pure-function unit tests
cd frontend
npm run test
```

## Docker Compose

```bash
docker compose up --build
```

Serves the full stack behind nginx on `http://localhost`. Uncomment the GPU `deploy` block in `docker-compose.yml` if `nvidia-container-toolkit` is installed on the host. **Not yet verified end-to-end** — see "Known gaps".

## API

| Method | Path | Description |
|---|---|---|
| POST | `/api/analyze` | Upload a video (multipart `file`), returns a `JobRecord` immediately |
| GET | `/api/status/{id}` | Poll job progress/stage |
| GET | `/api/result/{id}` | Full result once `status=done` |
| GET | `/api/report/{id}/pdf` | Download a formatted PDF report |
| GET | `/api/report/{id}/csv` | Download a CSV report |
| GET | `/api/history` | List past jobs |
| DELETE | `/api/history/{id}` | Delete a job/result |

## Environment variables (backend)

All prefixed `AIVD_`, see `app/config.py` — e.g. `AIVD_MAX_UPLOAD_BYTES`, `AIVD_CORS_ORIGINS`, `AIVD_MAX_FRAMES_PER_VIDEO`, `AIVD_REDIS_URL`.

## Next steps

1. Verify the Docker build against current dependency pins; add `redis` and `celery-worker` services to `docker-compose.yml`.
2. Add auth (JWT or otherwise) in front of `/api/*` if this becomes multi-tenant — deliberately not built.
3. Future features from the original spec: batch analysis, YouTube/TikTok URL ingestion, live webcam detection.
