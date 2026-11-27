"""Unit tests for Sprint 11 media-to-EDL proposal stages."""
import json
from pathlib import Path
from types import SimpleNamespace

from aidirector.creative_planner import create_production_plan
from aidirector.director_sprint11 import UnifiedProductionDirector


def test_sprint11_builds_real_media_story_and_edl_artifacts(tmp_path, monkeypatch):
    import aidirector.director_sprint11 as sprint11
    source = tmp_path / "source.mp4"
    source.write_bytes(b"synthetic placeholder; probe is mocked")
    probe_data = {
        "format": {"duration": "8.0"},
        "streams": [{"codec_type": "video", "width": 1920, "height": 1080,
                     "avg_frame_rate": "30/1", "codec_name": "h264"},
                    {"codec_type": "audio", "codec_name": "aac"}],
    }
    monkeypatch.setattr(sprint11.subprocess, "run", lambda *a, **k: SimpleNamespace(returncode=0, stdout=json.dumps(probe_data), stderr=""))
    monkeypatch.setattr(sprint11, "detect_scenes_ffmpeg", lambda *a, **k: [SimpleNamespace(start_frame=90, end_frame=None, reason="cut")])
    monkeypatch.setattr(sprint11, "score_frame_technical", lambda *a, **k: object())
    monkeypatch.setattr(sprint11, "compute_quality_score", lambda q: (0.72, ["test-score"], []))

    director = UnifiedProductionDirector()
    spec = create_production_plan("A cinematic travel short", profile="cinematic_travel")
    executors = director._build_executors(spec, ["ffmpeg"], [str(source)], str(tmp_path / "output"))
    stage = SimpleNamespace(progress=0.0, outputs={})
    assert executors["media_analysis"](stage)["status"] == "completed"
    assert executors["shot_selection"](stage)["selected_shots"] >= 1
    assert executors["story_structure"](stage)["status"] == "completed"
    timeline = executors["timeline_compilation"](stage)
    assert timeline["status"] == "completed"
    out = tmp_path / "output"
    assert (out / "media_analysis.json").is_file()
    assert (out / "shot_selection.json").is_file()
    assert (out / "story_structure.json").is_file()
    assert (out / "timeline_manifest.json").is_file()
    assert (out / "timeline_proposal.edl").is_file()
    manifest = json.loads((out / "timeline_manifest.json").read_text(encoding="utf-8"))
    assert manifest["clips"]
    assert "EDL proposal only" in manifest["limitations"][0]



def test_sprint11_real_ffmpeg_pipeline_reaches_qc_preview_and_approval(tmp_path):
    """Exercise all 14 stages with real synthetic media; do not auto-publish."""
    import subprocess

    source = tmp_path / "travel_source.mp4"
    subprocess.run(
        ["ffmpeg", "-y", "-hide_banner", "-loglevel", "error",
         "-f", "lavfi", "-i", "testsrc2=size=640x360:rate=30:duration=6",
         "-f", "lavfi", "-i", "sine=frequency=440:sample_rate=48000:duration=6",
         "-c:v", "libx264", "-pix_fmt", "yuv420p", "-c:a", "aac", "-shortest", str(source)],
        check=True,
    )
    director = UnifiedProductionDirector()
    result = director.create_production(
        "Create a cinematic travel film with an opening title and natural warm grade.",
        profile="cinematic_travel",
        footage_paths=[str(source)],
        output_dir=str(tmp_path / "production"),
    )

    stage_rows = {row["name"]: row for row in result["status"]["stages"]}
    assert result["completion_status"] == "awaiting_approval"
    assert result["execution"]["succeeded"] == 13
    assert result["execution"]["failed"] == 0
    assert stage_rows["rendering"]["status"] == "SUCCEEDED"
    assert stage_rows["quality_control"]["status"] == "SUCCEEDED"
    assert stage_rows["preview"]["status"] == "SUCCEEDED"
    assert stage_rows["export"]["status"] == "WAITING_FOR_APPROVAL"

    root = tmp_path / "production"
    master = root / "06_Master" / "FRAME_Studio_Master_Draft.mp4"
    preview = root / "07_Preview" / "FRAME_Studio_Review_Preview.mp4"
    quality = json.loads((root / "09_QC" / "quality_report.json").read_text(encoding="utf-8"))
    assert master.is_file() and master.stat().st_size > 10000
    assert preview.is_file() and preview.stat().st_size > 1000
    assert quality["status"] == "passed"
    assert quality["full_decode"] is True
    assert not (root / "08_Deliverables").exists(), "Final publishing must wait for explicit approval."


def test_sprint11_requires_same_session_approval_to_publish(tmp_path):
    """Approval resumes export; a no-approval call leaves the deliverables untouched."""
    import subprocess

    source = tmp_path / "short.mp4"
    subprocess.run(
        ["ffmpeg", "-y", "-hide_banner", "-loglevel", "error",
         "-f", "lavfi", "-i", "testsrc2=size=320x240:rate=30:duration=3",
         "-c:v", "libx264", "-pix_fmt", "yuv420p", str(source)],
        check=True,
    )
    director = UnifiedProductionDirector()
    result = director.create_production(
        "Make a simple cinematic travel film.", profile="cinematic_travel",
        footage_paths=[str(source)], output_dir=str(tmp_path / "approval"),
    )
    project_id = result["project_id"]
    waiting = director.resume_production(project_id, approve_export=False)
    assert waiting["status"] == "awaiting_approval"
    assert not (tmp_path / "approval" / "08_Deliverables").exists()
    published = director.resume_production(project_id, approve_export=True)
    assert published["execution"]["status"] == "completed"
    deliverables = list((tmp_path / "approval" / "08_Deliverables").glob("*.mp4"))
    assert len(deliverables) == 1
    manifest = json.loads((tmp_path / "approval" / "08_Deliverables" / "publish_manifest.json").read_text(encoding="utf-8"))
    assert manifest["sha256"]
    assert Path(manifest["deliverable_path"]).is_file()
