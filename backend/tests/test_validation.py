import pytest

from app.utils.validation import UploadValidationError, safe_stem, validate_extension


def test_accepts_supported_extensions():
    for ext in (".mp4", ".mov", ".avi", ".mkv", ".webm", ".mpeg", ".flv", ".m4v"):
        assert validate_extension(f"video{ext}") == ext


def test_rejects_unsupported_extension():
    with pytest.raises(UploadValidationError):
        validate_extension("script.exe")


def test_rejects_missing_extension():
    with pytest.raises(UploadValidationError):
        validate_extension("noextension")


def test_safe_stem_strips_unsafe_characters():
    assert safe_stem("../../etc/passwd.mp4") == "passwd"
    assert safe_stem("my video (final)!!.mov") == "myvideofinal"


def test_safe_stem_never_empty():
    assert safe_stem("....mp4") != ""
