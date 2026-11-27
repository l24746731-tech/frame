"""Real-media regression tests for focus, exposure and cut detection."""
import subprocess
import pytest

from aidirector.media.intelligence import detect_scenes_ffmpeg, score_frame_technical


@pytest.fixture(scope="module")
def test_video(tmp_path_factory):
    path = tmp_path_factory.mktemp("frame_metrics") / "test_video.mp4"
    subprocess.run(
        ["ffmpeg", "-y", "-hide_banner", "-loglevel", "error",
         "-f", "lavfi", "-i", "testsrc2=duration=4:size=320x240:rate=25",
         "-c:v", "libx264", "-pix_fmt", "yuv420p", str(path)],
        check=True,
    )
    return path


def test_frame_metrics_are_real_measurements(test_video):
    quality = score_frame_technical(test_video, timestamp=1.0)
    assert quality.sharpness is not None
    assert 0.0 <= quality.sharpness <= 10.0
    assert quality.mean_luma is not None
    assert 0.0 <= quality.mean_luma <= 255.0
    assert quality.clipped_highlight_ratio is not None
    assert 0.0 <= quality.clipped_highlight_ratio <= 1.0
    assert quality.clipped_shadow_ratio is not None
    assert 0.0 <= quality.clipped_shadow_ratio <= 1.0


def test_laplacian_focus_score_drops_after_blur(test_video, tmp_path):
    blurred_path = tmp_path / "blurred.mp4"
    subprocess.run(
        ["ffmpeg", "-y", "-hide_banner", "-loglevel", "error", "-i", str(test_video),
         "-vf", "gblur=sigma=8", "-c:v", "libx264", "-pix_fmt", "yuv420p",
         "-an", str(blurred_path)],
        check=True,
    )
    sharp = score_frame_technical(test_video, timestamp=1.0)
    blurred = score_frame_technical(blurred_path, timestamp=1.0)
    assert sharp.sharpness > blurred.sharpness


def test_scdet_finds_abrupt_hard_cut(tmp_path):
    clip = tmp_path / "hard_cut.mp4"
    subprocess.run(
        ["ffmpeg", "-y", "-hide_banner", "-loglevel", "error",
         "-f", "lavfi", "-i", "color=red:size=320x240:rate=25:duration=2",
         "-f", "lavfi", "-i", "color=blue:size=320x240:rate=25:duration=2",
         "-filter_complex", "[0:v][1:v]concat=n=2:v=1:a=0",
         "-c:v", "libx264", "-pix_fmt", "yuv420p", str(clip)],
        check=True,
    )
    cuts = detect_scenes_ffmpeg(clip, threshold=0.3)
    assert cuts, "the cut between two solid-colour scenes should be detected"
    assert abs(cuts[0].start_frame - 50) <= 2


def test_scene_threshold_is_clamped_and_still_returns_list(test_video):
    assert isinstance(detect_scenes_ffmpeg(test_video, threshold=-5), list)
    assert isinstance(detect_scenes_ffmpeg(test_video, threshold=5), list)
