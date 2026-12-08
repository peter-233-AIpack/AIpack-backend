from datetime import UTC, datetime
from pathlib import PurePosixPath
from uuid import uuid4

from pathvalidate import ValidationError
from pathvalidate import validate_filename as _pv_validate_filename

from app.core.enums import FileVisibility
from app.core.exceptions import AIPackException, StatusCode

MAX_FILENAME_LENGTH = 255


def validate_filename(filename: str) -> str:
    """Validate filename against universal (Linux/macOS/Windows) rules."""
    cleaned = filename.strip()
    if not cleaned or len(cleaned) > MAX_FILENAME_LENGTH:
        raise AIPackException(StatusCode.INVALID_FILENAME)

    # Reject path separators explicitly before pathvalidate
    if "/" in cleaned or "\\" in cleaned:
        raise AIPackException(StatusCode.INVALID_FILENAME)

    try:
        _pv_validate_filename(cleaned, platform="universal")
    except ValidationError as exc:
        raise AIPackException(StatusCode.INVALID_FILENAME) from exc

    return cleaned


def extract_extension(filename: str) -> str:
    """Extract normalized lowercase file extension (e.g. '.pdf'), or '' if none."""
    suffix = PurePosixPath(filename).suffix.lower()
    if suffix == ".":
        return ""
    return suffix


def build_object_key(
    visibility: FileVisibility,
    user_id: int,
    filename: str,
    now: datetime | None = None,
) -> str:
    """
    Build a full object key relative to the bucket root:
    - PRIVATE: {user_id}/{yyyy}/{MM}/{yyyyMMddHHmmss}-{uuid}{ext}
    - PUBLIC:  {yyyy}/{MM}/{yyyyMMddHHmmss}-{uuid}{ext}
    """
    cleaned_name = validate_filename(filename)
    ext = extract_extension(cleaned_name)

    utc_now = (now or datetime.now(UTC)).astimezone(UTC)
    year = utc_now.strftime("%Y")
    month = utc_now.strftime("%m")
    timestamp = utc_now.strftime("%Y%m%d%H%M%S")
    leaf = f"{timestamp}-{uuid4().hex}{ext}"

    if visibility == FileVisibility.PRIVATE:
        return f"{user_id}/{year}/{month}/{leaf}"
    return f"{year}/{month}/{leaf}"
