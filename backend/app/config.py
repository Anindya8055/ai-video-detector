"""Central application configuration, loaded from environment variables."""
from pathlib import Path

from pydantic_settings import BaseSettings


class Settings(BaseSettings):
    app_name: str = "AI Video Detector"
    api_prefix: str = "/api"

    max_upload_bytes: int = 2 * 1024 * 1024 * 1024  # 2GB
    allowed_extensions: tuple[str, ...] = (
        ".mp4", ".mov", ".avi", ".mkv", ".webm", ".mpeg", ".mpg", ".flv", ".m4v",
    )

    storage_dir: Path = Path(__file__).resolve().parent.parent / "storage"
    upload_dir: Path = storage_dir / "uploads"
    frames_dir: Path = storage_dir / "frames"
    db_path: Path = storage_dir / "history.db"

    max_frames_per_video: int = 64
    frame_sample_fps: float = 1.0

    device: str = "cuda"  # falls back to cpu automatically if unavailable

    rate_limit: str = "20/minute"

    cors_origins: list[str] = [
        "http://localhost:3000", "http://127.0.0.1:3000",
        "http://localhost:3001", "http://127.0.0.1:3001",
        "http://localhost:3002", "http://127.0.0.1:3002",
        "http://localhost:3005", "http://127.0.0.1:3005",
    ]

    redis_url: str = "redis://localhost:6379/0"

    class Config:
        env_prefix = "AIVD_"


settings = Settings()
for d in (settings.storage_dir, settings.upload_dir, settings.frames_dir):
    d.mkdir(parents=True, exist_ok=True)
