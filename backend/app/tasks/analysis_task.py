"""Celery task wrapper around the analysis pipeline, run on worker processes."""
from __future__ import annotations

import logging
from pathlib import Path

from app.celery_app import celery_app
from app.services import job_store
from app.services.analysis_service import run_analysis

logger = logging.getLogger(__name__)


@celery_app.task(name="app.tasks.analyze_video_task", bind=True)
def analyze_video_task(self, job_id: str, video_path_str: str, filename: str) -> str:
    video_path = Path(video_path_str)
    try:
        result = run_analysis(job_id, video_path, filename)
        job_store.mark_done(job_id, result)
    except Exception as exc:
        logger.exception("Analysis task failed for job %s", job_id)
        job_store.mark_failed(job_id, str(exc))
        raise
    finally:
        try:
            video_path.unlink(missing_ok=True)
        except OSError:
            pass
    return job_id
