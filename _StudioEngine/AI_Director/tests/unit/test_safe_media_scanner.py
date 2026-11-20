"""Unit tests for SafeMediaScanner in FRAME Studio."""

import sqlite3
import tempfile
from pathlib import Path

import pytest
from PIL import Image

from aidirector.studio.db import init_studio_db
from aidirector.studio.media_scanner import SafeMediaScanner


@pytest.fixture
def test_db(tmp_path: Path) -> Path:
    db_file = tmp_path / "test_memory.sqlite3"
    conn = sqlite3.connect(str(db_file))
    init_studio_db(conn)
    conn.close()
    return db_file


def test_partial_hash_consistency(tmp_path: Path, test_db: Path) -> None:
    scanner = SafeMediaScanner(db_path=test_db)
    f1 = tmp_path / "file1.mp4"
    f2 = tmp_path / "file2.mp4"
    f3 = tmp_path / "different.mp4"

    content_a = b"X" * 150000 + b"Y" * 150000
    content_b = b"Z" * 300000

    f1.write_bytes(content_a)
    f2.write_bytes(content_a)
    f3.write_bytes(content_b)

    h1 = scanner.compute_partial_hash(f1)
    h2 = scanner.compute_partial_hash(f2)
    h3 = scanner.compute_partial_hash(f3)

    assert h1 == h2
    assert h1 != h3


def test_exclusion_rules_strict(tmp_path: Path, test_db: Path) -> None:
    """Ensure _StudioEngine, .venv, .git, and models are completely ignored."""
    scanner = SafeMediaScanner(db_path=test_db, thumbnail_cache_dir=tmp_path / "thumbs")

    # Valid media
    media_dir = tmp_path / "user_footage"
    media_dir.mkdir()
    valid_img = media_dir / "sunset.jpg"
    with Image.new("RGB", (640, 480), color="blue") as img:
        img.save(valid_img, "JPEG")

    # Excluded directories
    studio_dir = tmp_path / "_StudioEngine" / "models" / "diffusion"
    studio_dir.mkdir(parents=True)
    (studio_dir / "fake_model.safetensors").write_bytes(b"MODEL_WEIGHTS" * 1000)
    (studio_dir / "sample.mp4").write_bytes(b"INTERNAL_VIDEO" * 500)

    venv_dir = tmp_path / ".venv" / "Lib"
    venv_dir.mkdir(parents=True)
    (venv_dir / "lib_sample.png").write_bytes(b"VENV_IMAGE" * 200)

    git_dir = tmp_path / ".git" / "objects"
    git_dir.mkdir(parents=True)
    (git_dir / "git_blob.jpg").write_bytes(b"GIT_BLOB" * 100)

    temp_dir = tmp_path / "temp"
    temp_dir.mkdir()
    (temp_dir / "cached.mp4").write_bytes(b"TEMP" * 100)

    # Perform scan
    summary = scanner.scan_directory(tmp_path, generate_thumbnails=False)

    assert summary.total_indexed == 1
    assert summary.total_images == 1
    assert summary.total_videos == 0
    assert summary.total_excluded_items > 0

    # Query DB
    inv = scanner.query_inventory(test_db)
    assert inv["total_count"] == 1
    assert inv["items"][0]["file_name"] == "sunset.jpg"


def test_duplicate_detection_preserves_files(tmp_path: Path, test_db: Path) -> None:
    """Duplicates must be flagged in database without deleting or modifying any file."""
    scanner = SafeMediaScanner(db_path=test_db, thumbnail_cache_dir=tmp_path / "thumbs")

    folder_a = tmp_path / "folder_a"
    folder_b = tmp_path / "folder_b"
    folder_a.mkdir()
    folder_b.mkdir()

    file_a = folder_a / "clip_orig.mp4"
    file_b = folder_b / "clip_copy.mp4"
    data = b"HEADER_MOCK_DATA" * 5000 + b"FOOTER_MOCK_DATA" * 5000
    file_a.write_bytes(data)
    file_b.write_bytes(data)

    summary = scanner.scan_directory(tmp_path, generate_thumbnails=False)

    assert summary.total_indexed == 2
    assert summary.total_duplicates == 1
    assert file_a.is_file()  # Original file intact
    assert file_b.is_file()  # Duplicate file intact
    assert file_a.stat().st_size == len(data)
    assert file_b.stat().st_size == len(data)

    dups = scanner.query_duplicate_groups(test_db)
    assert len(dups) == 1
    assert dups[0]["file_count"] == 2


def test_inventory_query_and_search(tmp_path: Path, test_db: Path) -> None:
    scanner = SafeMediaScanner(db_path=test_db, thumbnail_cache_dir=tmp_path / "thumbs")

    # Create dummy images
    for i in range(5):
        p = tmp_path / f"vacation_shot_{i:02d}.png"
        with Image.new("RGB", (320, 240), color="red") as img:
            img.save(p, "PNG")

    for i in range(3):
        p = tmp_path / f"office_document_{i:02d}.jpg"
        with Image.new("RGB", (320, 240), color="green") as img:
            img.save(p, "JPEG")

    scanner.scan_directory(tmp_path, generate_thumbnails=False)

    # Search query
    res = scanner.query_inventory(test_db, search="vacation")
    assert res["total_count"] == 5

    res_office = scanner.query_inventory(test_db, search="office")
    assert res_office["total_count"] == 3

    # Limit and offset
    res_paginated = scanner.query_inventory(test_db, limit=2, offset=0)
    assert len(res_paginated["items"]) == 2
    assert res_paginated["total_count"] == 8
