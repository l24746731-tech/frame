"""Performance regression tests for bounded per-asset media scoring."""
from pathlib import Path
from types import SimpleNamespace

import pytest

from aidirector import media as media_package
import aidirector.media.intelligence as intelligence


def test_analyse_asset_samples_five_frames_per_five_second_window(monkeypatch, tmp_path):
    source = tmp_path / "synthetic.mp4"
    source.write_bytes(b"not read; probe and media stages are mocked")
    probe = SimpleNamespace(
        duration=15.0,
        video_stream=SimpleNamespace(fps=30.0),
        audio_streams=[],
    )
    monkeypatch.setattr(intelligence, "probe_file", lambda _path: probe)
    monkeypatch.setattr(intelligence, "detect_scenes_ffmpeg", lambda _path: [])
    monkeypatch.setattr(intelligence, "analyze_segment_technical", lambda *args, **kwargs: None)
    sampled = []

    def score(_path, timestamp):
        sampled.append(timestamp)
        return intelligence.FrameQuality(frame_index=-1, timestamp=timestamp,
                                          sharpness=8.0, mean_luma=128.0)

    monkeypatch.setattr(intelligence, "score_frame_technical", score)
    inventory = intelligence.analyse_asset(source, ai_services=None, memory=None)

    assert len(inventory.frame_recommendations) == 15
    assert len(sampled) == 15
    assert sampled == sorted(sampled)
    assert sampled[0] == pytest.approx(5.0 / 6.0)
    assert sampled[4] == pytest.approx(25.0 / 6.0)
    assert sampled[5] == pytest.approx(35.0 / 6.0)
    assert sampled[-1] == pytest.approx(85.0 / 6.0)
    assert inventory.technical_summary["total_frames_scored"] == 15


def test_analyse_asset_rejects_unreasonable_sample_count(tmp_path):
    with pytest.raises(ValueError, match="sample_frames_per_segment"):
        intelligence.analyse_asset(tmp_path / "missing.mp4", None, None,
                                    sample_frames_per_segment=0)
