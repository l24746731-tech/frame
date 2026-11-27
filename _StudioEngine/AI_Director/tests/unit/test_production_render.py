"""Real-media tests for the FFmpeg production render primitives."""
import json
import subprocess
from pathlib import Path

from aidirector.production_render import apply_xfade, probe, render_audio


def _make_av_clip(path: Path, duration: float = 4.0) -> Path:
    subprocess.run(
        ["ffmpeg", "-y", "-hide_banner", "-loglevel", "error",
         "-f", "lavfi", "-i", f"testsrc2=size=320x240:rate=30:duration={duration}",
         "-f", "lavfi", "-i", f"sine=frequency=440:sample_rate=48000:duration={duration}",
         "-c:v", "libx264", "-pix_fmt", "yuv420p", "-c:a", "aac", "-shortest", str(path)],
        check=True,
    )
    return path


def _duration(path: Path) -> float:
    result = subprocess.run(
        ["ffprobe", "-v", "error", "-show_entries", "format=duration", "-of", "json", str(path)],
        capture_output=True, text=True, check=True,
    )
    return float(json.loads(result.stdout)["format"]["duration"])


def test_audio_and_video_xfade_are_duration_synchronised(tmp_path):
    source = _make_av_clip(tmp_path / "source.mp4", duration=4.0)
    info = probe(source)
    shots = [
        {"source_path": str(source), "source_in": 0.0, "duration": 4.0},
        {"source_path": str(source), "source_in": 0.0, "duration": 4.0},
    ]
    video_clips = [
        {"render_path": str(source), "duration": info["duration"]},
        {"render_path": str(source), "duration": info["duration"]},
    ]
    transitioned_path = tmp_path / "transitions" / "xfade.mp4"
    transitioned = apply_xfade(video_clips, "fade", 0.5, transitioned_path, 30)
    overlap = transitioned[0]["transition_duration"]
    audio_path = tmp_path / "sound" / "mastered.wav"
    mixed = render_audio(shots, {str(source.resolve()): {"has_audio": True}}, audio_path,
                         crossfade_duration=overlap)
    video_duration = probe(transitioned_path)["duration"]
    audio_duration = _duration(audio_path)
    assert mixed["crossfade_duration"] == overlap
    assert abs(video_duration - audio_duration) <= 0.12
    assert mixed["sample_rate"] == 48000


def test_no_source_audio_returns_explicit_not_required(tmp_path):
    silent = tmp_path / "silent.mp4"
    subprocess.run(
        ["ffmpeg", "-y", "-hide_banner", "-loglevel", "error",
         "-f", "lavfi", "-i", "testsrc2=size=320x240:rate=30:duration=2",
         "-c:v", "libx264", "-pix_fmt", "yuv420p", str(silent)],
        check=True,
    )
    shot = {"source_path": str(silent), "source_in": 0.0, "duration": 2.0}
    assert render_audio([shot], {str(silent.resolve()): {"has_audio": False}}, tmp_path / "none.wav") is None
