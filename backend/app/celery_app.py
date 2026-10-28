"""Celery application: runs video analysis on background workers via Redis."""
import os

# Must be set before `transformers`/`huggingface_hub` is imported anywhere in this process —
# huggingface_hub reads HF_HUB_OFFLINE once into a module-level constant at import time, so
# setting it later (e.g. inside a detector's model-loading function) does not reliably take
# effect if anything already imported transformers first. This is the process entry point for
# the worker, so it's the one place guaranteed to run before any transformers import.
#
# This assumes both pretrained models have already been downloaded once (they have been, on
# this deployment). On a genuinely fresh machine with no cache yet, unset this (or run once
# with it unset) so the first download can happen, then re-enable it.
os.environ.setdefault("HF_HUB_OFFLINE", "1")
os.environ.setdefault("TRANSFORMERS_OFFLINE", "1")

from celery import Celery

from app.config import settings

celery_app = Celery(
    "aivd",
    broker=settings.redis_url,
    backend=settings.redis_url,
)

celery_app.conf.update(
    task_serializer="json",
    accept_content=["json"],
    result_serializer="json",
    timezone="UTC",
    enable_utc=True,
    task_track_started=True,
    worker_prefetch_multiplier=1,  # one video at a time per worker; analysis is CPU/GPU heavy
    task_acks_late=True,
    broker_connection_retry_on_startup=True,
)

celery_app.autodiscover_tasks(["app"])
