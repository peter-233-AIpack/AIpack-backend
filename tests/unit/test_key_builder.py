import re
from datetime import UTC, datetime

import pytest

from app.core.enums import FileVisibility
from app.core.exceptions import AIPackException, StatusCode
from app.storage.key_builder import build_object_key, validate_filename


@pytest.mark.parametrize(
    "filename",
    [
        "report.pdf",
        "2026_Q4_项目复盘.PDF",
        "my photo 01.png",
        "README",
        "archive.tar.gz",
    ],
)
def test_validate_filename_accepts_valid_names(filename: str) -> None:
    assert validate_filename(filename) == filename.strip()


@pytest.mark.parametrize(
    "bad_filename",
    [
        "",
        "   ",
        "../secret.txt",
        "dir/file.txt",
        r"dir\file.txt",
        "bad:name.pdf",
        "what?.txt",
        "CON.txt",
        "NUL",
        "a" * 256,
    ],
)
def test_validate_filename_rejects_invalid_names(bad_filename: str) -> None:
    with pytest.raises(AIPackException) as exc_info:
        validate_filename(bad_filename)
    assert exc_info.value.status_code == StatusCode.INVALID_FILENAME


def test_build_object_key_private_format() -> None:
    fixed_now = datetime(2026, 12, 8, 1, 2, 3, tzinfo=UTC)
    key = build_object_key(
        visibility=FileVisibility.PRIVATE,
        user_id=10042,
        filename="Interview_Notes.PDF",
        now=fixed_now,
    )
    assert re.fullmatch(r"10042/2026/12/20261208010203-[0-9a-f]{32}\.pdf", key)


def test_build_object_key_public_format() -> None:
    fixed_now = datetime(2026, 12, 8, 1, 2, 3, tzinfo=UTC)
    key = build_object_key(
        visibility=FileVisibility.PUBLIC,
        user_id=10042,
        filename="banner.PNG",
        now=fixed_now,
    )
    assert re.fullmatch(r"2026/12/20261208010203-[0-9a-f]{32}\.png", key)
