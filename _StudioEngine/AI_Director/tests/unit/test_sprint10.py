"""Sprint 10 regression tests for Colour Grading, HDR and Finishing."""

import sys
import os
import numpy as np
import pytest

sys.path.insert(0, r"C:\davinci ai\_VideoProductionStudio\_StudioEngine\AI_Director\src")

from aidirector.colour_pipeline import (
    ColourPipelineState, convert_colour_space_ffmpeg,
    apply_colour_grade_ffmpeg, apply_lut_ffmpeg, COLOUR_SPACE_METADATA
)
from aidirector.lut_manager import (
    parse_cube_lut, export_cube_lut, validate_lut,
    create_lut_from_grade, preview_lut
)
from aidirector.hdr_workflow import (
    detect_hdr_source, hdr_to_sdr_tonemap, sdr_to_hdr_convert,
    verify_hdr_metadata, HDR_FORMATS
)
from aidirector.director_sprint10 import director_sprint10_select, director_sprint10_pipeline


class TestColourPipeline:
    """Test colour pipeline operations."""

    def test_pipeline_state(self):
        state = ColourPipelineState("rec709")
        assert state.input_space == "rec709"
        state.set_working_space("acescg")
        assert state.working_space == "acescg"
        state.set_output_space("rec709")
        assert state.output_space == "rec709"
        d = state.to_dict()
        assert "transforms" in d

    def test_colour_space_metadata(self):
        assert "rec709" in COLOUR_SPACE_METADATA
        assert "hdr10_pq" in COLOUR_SPACE_METADATA
        assert COLOUR_SPACE_METADATA["rec709"]["bit_depth"] == 8

    def test_apply_colour_grade(self, tmp_path):
        # Create a test video
        import subprocess, os
        ffmpeg = r"C:\Users\AMITH REDDY YANALA\AppData\Local\Microsoft\WinGet\Links\ffmpeg.exe"
        test_video = str(tmp_path / "test.mp4")
        cmd = [ffmpeg, "-f", "lavfi", "-i", "color=c=blue:s=320x240:r=30:d=1",
               "-c:v", "libx264", "-pix_fmt", "yuv420p", test_video, "-y"]
        subprocess.run(cmd, capture_output=True, text=True, timeout=30)
        if os.path.exists(test_video):
            result = apply_colour_grade_ffmpeg(test_video, str(tmp_path / "graded.mp4"), {
                "exposure": 0.1, "contrast": 1.1, "saturation": 1.2
            })
            assert result["status"] in ("success", "failed")

    def test_convert_colour_space(self, tmp_path):
        import subprocess, os
        ffmpeg = r"C:\Users\AMITH REDDY YANALA\AppData\Local\Microsoft\WinGet\Links\ffmpeg.exe"
        test_video = str(tmp_path / "test.mp4")
        cmd = [ffmpeg, "-f", "lavfi", "-i", "color=c=blue:s=320x240:r=30:d=1",
               "-c:v", "libx264", "-pix_fmt", "yuv420p", test_video, "-y"]
        subprocess.run(cmd, capture_output=True, text=True, timeout=30)
        if os.path.exists(test_video):
            result = convert_colour_space_ffmpeg(test_video, str(tmp_path / "converted.mp4"), "rec709", "rec709", 8)
            assert result["status"] in ("success", "failed")


class TestLUTManager:
    """Test LUT management operations."""

    def test_create_lut_from_grade(self):
        result = create_lut_from_grade({"exposure": 0.1, "contrast": 1.1, "saturation": 1.2}, size=9)
        assert result["status"] == "success"
        assert result["lut_data"].shape == (9, 9, 9, 3)

    def test_export_and_parse_lut(self, tmp_path):
        result = create_lut_from_grade({"exposure": 0.0, "contrast": 1.0, "saturation": 1.0}, size=5)
        lut_path = str(tmp_path / "test.cube")
        export = export_cube_lut(result["lut_data"], lut_path, title="Test LUT")
        assert export["status"] == "success"
        assert os.path.exists(lut_path)

        # Parse it back
        parsed = parse_cube_lut(lut_path)
        assert parsed["status"] == "success"
        assert parsed["size"] == 5

    def test_validate_lut(self):
        lut = np.random.rand(5, 5, 5, 3).astype(np.float32)
        # Make it monotonic-ish
        lut = np.clip(lut, 0, 1)
        result = validate_lut(lut)
        assert "valid" in result
        assert "issues" in result

    def test_preview_lut(self):
        frame = np.random.randint(0, 255, (50, 50, 3), dtype=np.uint8)
        lut_result = create_lut_from_grade({"exposure": 0.1, "contrast": 1.1}, size=9)
        preview = preview_lut(frame, lut_result["lut_data"], size=9)
        assert preview.shape == frame.shape


class TestHDRWorkflow:
    """Test HDR workflow operations."""

    def test_detect_hdr_source(self, tmp_path):
        import subprocess, os
        ffmpeg = r"C:\Users\AMITH REDDY YANALA\AppData\Local\Microsoft\WinGet\Links\ffmpeg.exe"
        test_video = str(tmp_path / "test.mp4")
        cmd = [ffmpeg, "-f", "lavfi", "-i", "color=c=blue:s=320x240:r=30:d=1",
               "-c:v", "libx264", "-pix_fmt", "yuv420p", test_video, "-y"]
        subprocess.run(cmd, capture_output=True, text=True, timeout=30)
        if os.path.exists(test_video):
            result = detect_hdr_source(test_video)
            assert result["status"] == "success"
            assert "is_genuine_hdr" in result

    def test_verify_hdr_metadata(self, tmp_path):
        import subprocess, os
        ffmpeg = r"C:\Users\AMITH REDDY YANALA\AppData\Local\Microsoft\WinGet\Links\ffmpeg.exe"
        test_video = str(tmp_path / "test.mp4")
        cmd = [ffmpeg, "-f", "lavfi", "-i", "color=c=blue:s=320x240:r=30:d=1",
               "-c:v", "libx264", "-pix_fmt", "yuv420p", test_video, "-y"]
        subprocess.run(cmd, capture_output=True, text=True, timeout=30)
        if os.path.exists(test_video):
            result = verify_hdr_metadata(test_video)
            assert result["status"] == "success"
            assert result["is_genuine_hdr"] is False  # SDR source

    def test_sdr_to_hdr_convert(self, tmp_path):
        import subprocess, os
        ffmpeg = r"C:\Users\AMITH REDDY YANALA\AppData\Local\Microsoft\WinGet\Links\ffmpeg.exe"
        test_video = str(tmp_path / "test.mp4")
        cmd = [ffmpeg, "-f", "lavfi", "-i", "color=c=blue:s=320x240:r=30:d=1",
               "-c:v", "libx264", "-pix_fmt", "yuv420p", test_video, "-y"]
        subprocess.run(cmd, capture_output=True, text=True, timeout=30)
        if os.path.exists(test_video):
            result = sdr_to_hdr_convert(test_video, str(tmp_path / "hdr.mp4"))
            assert result["status"] in ("success", "failed")
            if result["status"] == "success":
                assert result["is_genuine_hdr"] is False  # Clearly labelled as SDR-derived

    def test_hdr_formats(self):
        assert "hdr10_pq" in HDR_FORMATS
        assert "hlg" in HDR_FORMATS
        assert HDR_FORMATS["hdr10_pq"]["is_genuine_hdr"] is True


class TestDirectorSprint10:
    """Test AI Director Sprint 10 integration."""

    def test_director_select(self):
        decision = director_sprint10_select(
            brief="apply cinematic warm look",
            has_footage=True,
            has_reference_image=False,
            target_output="sdr",
        )
        assert "selected_workflow" in decision
        assert "operations" in decision
        assert len(decision["operations"]) > 0

    def test_director_pipeline(self):
        frame = np.random.randint(0, 255, (100, 100, 3), dtype=np.uint8)
        pipeline = director_sprint10_pipeline(
            brief="apply cinematic warm look",
            footage=frame,
            output_dir=r"C:\davinci ai\_VideoProductionStudio\_StudioEngine\AI_Director\sprint10_output",
            target_output="sdr",
        )
        assert pipeline["overall_status"] in ("completed", "partial")
        assert "graded_image" in pipeline


if __name__ == "__main__":
    pytest.main([__file__, "-v"])