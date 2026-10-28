"""Persistent job/history store backed by SQLite via SQLModel."""
from __future__ import annotations

from datetime import datetime, timezone

from sqlmodel import Field, Session, SQLModel, create_engine, select

from app.config import settings
from app.models.schemas import AnalysisResult, JobRecord, JobStatus


class JobRow(SQLModel, table=True):
    job_id: str = Field(primary_key=True)
    filename: str
    status: str
    progress: float = 0.0
    stage: str = "queued"
    eta_seconds: float | None = None
    error: str | None = None
    created_at: datetime
    result_json: str | None = None


_engine = create_engine(f"sqlite:///{settings.db_path}", connect_args={"check_same_thread": False})
SQLModel.metadata.create_all(_engine)


def create_job(job_id: str, filename: str) -> JobRecord:
    record = JobRecord(job_id=job_id, filename=filename, status=JobStatus.QUEUED, created_at=datetime.now(timezone.utc))
    with Session(_engine) as session:
        session.add(JobRow(
            job_id=record.job_id, filename=record.filename, status=record.status.value,
            progress=0.0, stage="queued", created_at=record.created_at,
        ))
        session.commit()
    return record


def update_progress(job_id: str, progress: float, stage: str, eta_seconds: float | None = None) -> None:
    with Session(_engine) as session:
        row = session.get(JobRow, job_id)
        if not row:
            return
        row.progress = progress
        row.stage = stage
        row.status = JobStatus.PROCESSING.value
        row.eta_seconds = eta_seconds
        session.add(row)
        session.commit()


def mark_done(job_id: str, result: AnalysisResult) -> None:
    with Session(_engine) as session:
        row = session.get(JobRow, job_id)
        if not row:
            return
        row.status = JobStatus.DONE.value
        row.progress = 1.0
        row.stage = "complete"
        row.result_json = result.model_dump_json()
        session.add(row)
        session.commit()


def mark_failed(job_id: str, error: str) -> None:
    with Session(_engine) as session:
        row = session.get(JobRow, job_id)
        if not row:
            return
        row.status = JobStatus.FAILED.value
        row.error = error
        session.add(row)
        session.commit()


def _row_to_record(row: JobRow) -> JobRecord:
    result = AnalysisResult.model_validate_json(row.result_json) if row.result_json else None
    return JobRecord(
        job_id=row.job_id, filename=row.filename, status=JobStatus(row.status),
        progress=row.progress, stage=row.stage, eta_seconds=row.eta_seconds,
        error=row.error, created_at=row.created_at, result=result,
    )


def get_job(job_id: str) -> JobRecord | None:
    with Session(_engine) as session:
        row = session.get(JobRow, job_id)
        return _row_to_record(row) if row else None


def list_jobs(limit: int = 50) -> list[JobRecord]:
    with Session(_engine) as session:
        rows = session.exec(select(JobRow).order_by(JobRow.created_at.desc()).limit(limit)).all()
        return [_row_to_record(r) for r in rows]


def delete_job(job_id: str) -> bool:
    with Session(_engine) as session:
        row = session.get(JobRow, job_id)
        if not row:
            return False
        session.delete(row)
        session.commit()
        return True
