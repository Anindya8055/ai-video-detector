"""HTTP API surface: upload/analyze, job status, results, and history."""
import re
import uuid
from pathlib import Path

import aiofiles
from fastapi import APIRouter, HTTPException, Request, UploadFile
from fastapi.responses import FileResponse, Response
from slowapi import Limiter
from slowapi.util import get_remote_address

from app.config import settings
from app.models.schemas import JobRecord
from app.services import job_store
from app.services.report_export import build_csv, build_pdf
from app.tasks.analysis_task import analyze_video_task
from app.utils.validation import UploadValidationError, safe_stem, validate_upload

_JOB_ID_RE = re.compile(r"^[0-9a-f]{32}$")

router = APIRouter()
limiter = Limiter(key_func=get_remote_address)


@router.post("/analyze", response_model=JobRecord)
@limiter.limit(settings.rate_limit)
async def analyze_video(request: Request, file: UploadFile) -> JobRecord:
    try:
        await validate_upload(file)
    except UploadValidationError as exc:
        raise HTTPException(status_code=400, detail=str(exc)) from exc

    job_id = uuid.uuid4().hex
    dest = settings.upload_dir / f"{job_id}_{safe_stem(file.filename)}{Path(file.filename).suffix.lower()}"

    size = 0
    async with aiofiles.open(dest, "wb") as out:
        while chunk := await file.read(1024 * 1024):
            size += len(chunk)
            if size > settings.max_upload_bytes:
                await out.close()
                dest.unlink(missing_ok=True)
                raise HTTPException(status_code=413, detail="File exceeds 2GB upload limit")
            await out.write(chunk)

    record = job_store.create_job(job_id, file.filename)
    analyze_video_task.delay(job_id, str(dest), file.filename)
    return record


@router.get("/status/{job_id}", response_model=JobRecord)
async def get_status(job_id: str) -> JobRecord:
    record = job_store.get_job(job_id)
    if not record:
        raise HTTPException(status_code=404, detail="Job not found")
    return record


@router.get("/result/{job_id}", response_model=JobRecord)
async def get_result(job_id: str) -> JobRecord:
    record = job_store.get_job(job_id)
    if not record:
        raise HTTPException(status_code=404, detail="Job not found")
    if record.status != "done":
        raise HTTPException(status_code=409, detail=f"Job is not complete (status={record.status})")
    return record


@router.get("/report/{job_id}/pdf")
async def get_report_pdf(job_id: str) -> Response:
    record = job_store.get_job(job_id)
    if not record or not record.result:
        raise HTTPException(status_code=404, detail="Result not found")
    pdf_bytes = build_pdf(record.result)
    return Response(
        content=pdf_bytes, media_type="application/pdf",
        headers={"Content-Disposition": f'attachment; filename="report-{job_id}.pdf"'},
    )


@router.get("/report/{job_id}/csv")
async def get_report_csv(job_id: str) -> Response:
    record = job_store.get_job(job_id)
    if not record or not record.result:
        raise HTTPException(status_code=404, detail="Result not found")
    csv_text = build_csv(record.result)
    return Response(
        content=csv_text, media_type="text/csv",
        headers={"Content-Disposition": f'attachment; filename="report-{job_id}.csv"'},
    )


@router.get("/frames/{job_id}/{frame_index}")
async def get_frame_thumbnail(job_id: str, frame_index: int) -> FileResponse:
    if not _JOB_ID_RE.match(job_id):
        raise HTTPException(status_code=404, detail="Not found")
    thumb_path = settings.frames_dir / job_id / f"frame_{frame_index}.jpg"
    if not thumb_path.is_file():
        raise HTTPException(status_code=404, detail="Thumbnail not found")
    return FileResponse(thumb_path, media_type="image/jpeg")


@router.get("/history", response_model=list[JobRecord])
async def get_history(limit: int = 50) -> list[JobRecord]:
    return job_store.list_jobs(limit=limit)


@router.delete("/history/{job_id}")
async def delete_history_item(job_id: str) -> dict:
    ok = job_store.delete_job(job_id)
    if not ok:
        raise HTTPException(status_code=404, detail="Job not found")
    frames_dir = settings.frames_dir / job_id
    if frames_dir.is_dir():
        for f in frames_dir.glob("*.jpg"):
            f.unlink(missing_ok=True)
        frames_dir.rmdir()
    return {"deleted": job_id}
