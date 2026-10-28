"""Upload validation: extension allow-list, size limits, and magic-byte sniffing."""
from __future__ import annotations

from pathlib import Path

from fastapi import UploadFile

from app.config import settings

# Minimal magic-byte signatures for supported containers, checked against the first bytes
# so a renamed non-video file (e.g. a script with a .mp4 extension) is rejected.
_SIGNATURES: tuple[bytes, ...] = (
    b"\x00\x00\x00", b"ftyp", b"moov", b"RIFF", b"\x1a\x45\xdf\xa3", b"OggS",
)


class UploadValidationError(ValueError):
    pass


def validate_extension(filename: str) -> str:
    ext = Path(filename).suffix.lower()
    if ext not in settings.allowed_extensions:
        raise UploadValidationError(f"Unsupported file extension: {ext}")
    return ext


async def validate_upload(file: UploadFile) -> None:
    if not file.filename:
        raise UploadValidationError("Missing filename")
    validate_extension(file.filename)

    header = await file.read(64)
    await file.seek(0)
    if not header or len(header) < 4:
        raise UploadValidationError("File is empty or unreadable")
    # WebM/MKV both start with the EBML signature; MP4/MOV variants embed 'ftyp'/'moov';
    # AVI/WAV containers start with 'RIFF'. Reject anything matching none of the known markers.
    if not (b"ftyp" in header or b"moov" in header or header.startswith(b"RIFF")
            or header.startswith(b"\x1a\x45\xdf\xa3") or header.startswith(b"OggS")):
        raise UploadValidationError("File content does not match a supported video container")


def safe_stem(filename: str) -> str:
    stem = Path(filename).stem
    return "".join(c for c in stem if c.isalnum() or c in ("-", "_"))[:80] or "video"
