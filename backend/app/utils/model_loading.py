"""Shared helper for loading HuggingFace pipelines.

Offline mode (HF_HUB_OFFLINE / TRANSFORMERS_OFFLINE) is enforced process-wide at the Celery
worker's entry point (see celery_app.py) — huggingface_hub reads that env var once into a
module-level constant at import time, so it can't be reliably toggled per-call afterwards. With
offline mode already active, a cached model loads instantly and an uncached one fails fast
(raises immediately instead of retrying against the network) — the caller's except block
handles that by skipping the detector gracefully.
"""
from __future__ import annotations

import logging

logger = logging.getLogger(__name__)


def load_pipeline_offline_first(task: str, model: str, device: int):
    from transformers import pipeline

    pipe = pipeline(task, model=model, device=device)
    logger.info("Loaded %s (%s)", task, model)
    return pipe
