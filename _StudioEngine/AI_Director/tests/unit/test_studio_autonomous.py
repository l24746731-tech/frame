"""Comprehensive unit tests for FRAME Studio Autonomous Architecture."""

import json
import sqlite3
import tempfile
from pathlib import Path

import pytest

from aidirector.studio.cache_manager import AssetCacheManager
from aidirector.studio.creative_planner import CreativePlanner, ProductionBible, ShotBeat
from aidirector.studio.db import init_studio_db
from aidirector.studio.editing_director import AIEditingDirector
from aidirector.studio.gpu_manager import GPUResourceManager
from aidirector.studio.qc_worker import FFmpegAssemblyAndQCWorker
from aidirector.studio.resolve_integration import DaVinciResolveIntegration


@pytest.fixture
def memory_db():
    conn = sqlite3.connect(":memory:")
    conn.row_factory = sqlite3.Row
    init_studio_db(conn)
    yield conn
    conn.close()


def test_studio_db_initialization(memory_db):
    """Verify studio tables exist in SQLite database."""
    tables = memory_db.execute(
        "SELECT name FROM sqlite_master WHERE type='table'"
    ).fetchall()
    table_names = {r["name"] for r in tables}
    assert "studio_projects" in table_names
    assert "production_bibles" in table_names
    assert "storyboard_shots" in table_names
    assert "studio_jobs" in table_names
    assert "gpu_leases" in table_names
    assert "asset_cache" in table_names
    assert "qc_reports" in table_names


def test_gpu_resource_manager():
    """Verify GPU telemetry queries and lease lifecycle."""
    mgr = GPUResourceManager()
    status = mgr.get_status()
    assert "vram_total_mb" in status
    assert "vram_free_mb" in status
    assert "temperature_c" in status
    assert "RTX 5070" in status["hardware"]


@pytest.mark.asyncio
async def test_gpu_lease_acquisition():
    """Verify async GPU lease acquisition and release."""
    mgr = GPUResourceManager()
    async with mgr.acquire_lease("test_worker", "job_123", required_vram_mb=2048) as lease:
        assert lease["worker_type"] == "test_worker"
        assert lease["status"] == "active"
        status = mgr.get_status()
        assert status["active_lease"] is not None
        assert status["active_lease"]["job_id"] == "job_123"

    status = mgr.get_status()
    assert status["active_lease"] is None


def test_asset_cache_manager(memory_db):
    """Verify content-addressed hashing, caching, retrieval, and invalidation."""
    with tempfile.TemporaryDirectory() as tmpdir:
        cache_root = Path(tmpdir)
        cache_mgr = AssetCacheManager(memory_db, cache_root)

        params = {"prompt": "cinematic forest", "seed": 42}
        key = cache_mgr.compute_cache_key("visual_still", params)
        assert len(key) == 64

        test_file = cache_root / "sample.txt"
        test_file.write_text("dummy asset payload")

        saved_path = cache_mgr.put(key, "still", test_file, metadata=params)
        assert saved_path.is_file()

        retrieved = cache_mgr.get(key)
        assert retrieved is not None
        assert retrieved.is_file()

        cache_mgr.invalidate(key)
        assert cache_mgr.get(key) is None


def test_creative_planner_and_bible(memory_db):
    """Verify Production Bible creation and shot breakdown."""
    memory_db.execute(
        "INSERT INTO studio_projects (id, name, slug, brief) VALUES ('prj_test_01', 'Test', 'test', 'Brief')"
    )
    memory_db.commit()

    planner = CreativePlanner(memory_db)
    bible = planner.create_production_bible(
        project_id="prj_test_01",
        title="THE HIGHLAND WAY",
        brief="A documentary journey through mountain cloud passes.",
        target_duration=35.0,
    )
    assert bible.title == "THE HIGHLAND WAY"
    assert len(bible.color_palette) >= 3
    assert "Teal" in bible.color_palette[0]

    shots = planner.plan_cinematic_shots(bible)
    assert len(shots) >= 4

    methods = {s.visual_method for s in shots}
    assert "still_motion" in methods
    assert "ai_video" in methods
    assert "blender_3d" in methods


def test_ai_editing_director():
    """Verify timeline compilation, authored pacing, and audio ducking."""
    editor = AIEditingDirector(fps=24, resolution="1920x1080")
    dummy_shots = [
        {"title": "Opening Title", "visual_method": "blender_3d", "duration": 5.0, "narration": "Welcome"},
        {"title": "Misty Hills", "visual_method": "still_motion", "duration": 6.0, "narration": None},
        {"title": "River Stream", "visual_method": "ai_video", "duration": 5.5, "narration": "The river flows"},
    ]
    with tempfile.NamedTemporaryFile(suffix=".mp3") as tmp_music:
        manifest = editor.compile_timeline("TEST_FILM", dummy_shots, Path(tmp_music.name))
        assert manifest.project_title == "TEST_FILM"
        assert len(manifest.decisions) == 3
        assert manifest.total_duration == 16.5
        assert manifest.decisions[0].transition_in == "fade_from_black"
        assert manifest.decisions[0].audio_ducking_required is True
        assert manifest.decisions[1].audio_ducking_required is False


def test_davinci_resolve_interchange(memory_db):
    """Verify DaVinci Resolve status probing and FCPXML/EDL export."""
    with tempfile.TemporaryDirectory() as tmpdir:
        res = DaVinciResolveIntegration(Path(tmpdir))
        status = res.probe_resolve_status()
        assert status["installed_version"] == "19.1.3.7"
        assert "FCPXML" in status["interchange_support"]

        dummy_shots = [
            {"title": "Shot 1", "duration": 5.0, "output_path": str(Path(tmpdir) / "shot1.mp4")},
            {"title": "Shot 2", "duration": 6.0, "output_path": str(Path(tmpdir) / "shot2.mp4")},
        ]
        (Path(tmpdir) / "shot1.mp4").touch()
        (Path(tmpdir) / "shot2.mp4").touch()

        fcpxml = res.export_fcpxml_timeline("TEST_RESOLVE", dummy_shots)
        assert fcpxml.is_file()
        content = fcpxml.read_text(encoding="utf-8")
        assert "<fcpxml" in content
        assert "FFVideoFormat1080p24" in content

        edl = res.export_cmx3600_edl("TEST_RESOLVE", dummy_shots)
        assert edl.is_file()
        edl_content = edl.read_text(encoding="utf-8")
        assert "TITLE:   TEST_RESOLVE" in edl_content
