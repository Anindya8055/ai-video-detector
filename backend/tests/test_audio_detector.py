from pathlib import Path

from app.detectors.audio_detector import AudioDetector


def test_missing_audio_track_is_skipped_gracefully(video_metadata, tmp_path):
    nonexistent = tmp_path / "no_such_file.mp4"
    result = AudioDetector().analyze([], video_metadata, nonexistent)
    assert result.confidence == 0.0
    assert result.ai_score == 0.0
    assert "no audio" in result.summary.lower() or "too short" in result.summary.lower()
