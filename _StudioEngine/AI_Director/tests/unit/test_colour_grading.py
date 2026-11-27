"""Sprint 8 regression tests for Colour Grading Engine."""

import sys
import numpy as np
import pytest

sys.path.insert(0, r"C:\davinci ai\_VideoProductionStudio\_StudioEngine\AI_Director\src")

from aidirector.colour_analysis import (
    analyze_exposure, analyze_white_balance, analyze_skin_tone,
    analyze_saturation_contrast, analyze_colour, analyze_shot_consistency
)
from aidirector.colour_grading import (
    auto_colour_correct, apply_cinematic_look, match_reference_colour,
    apply_film_emulation, day_to_night, match_project_shots,
    colour_grading_pipeline, CINEMATIC_LOOKS, FILM_EMULATIONS
)
from aidirector.colour_management import (
    create_lut_1d, create_lut_3d, apply_lut, convert_colour_space,
    aces_workflow, hdr_to_sdr, colour_management_pipeline
)
from aidirector.director_colour import director_colour_select, director_colour_pipeline
from aidirector.qc_colour import (
    run_colour_qc, evaluate_exposure_consistency, evaluate_wb_consistency,
    evaluate_highlight_clipping, evaluate_shadow_detail, evaluate_temporal_colour_consistency
)


class TestColourAnalysis:
    """Test colour analysis functions."""
    
    def test_analyze_exposure(self):
        frame = np.random.randint(0, 255, (100, 100, 3), dtype=np.uint8)
        result = analyze_exposure(frame)
        assert "exposure_score" in result
        assert "exposure_status" in result
        assert 0 <= result["exposure_score"] <= 1
    
    def test_analyze_white_balance(self):
        frame = np.random.randint(0, 255, (100, 100, 3), dtype=np.uint8)
        result = analyze_white_balance(frame)
        assert "wb_score" in result
        assert "wb_bias" in result
        assert result["wb_bias"] in ("warm", "cool", "neutral")
    
    def test_analyze_saturation_contrast(self):
        frame = np.random.randint(0, 255, (100, 100, 3), dtype=np.uint8)
        result = analyze_saturation_contrast(frame)
        assert "saturation_score" in result
        assert "contrast_score" in result
    
    def test_analyze_colour_comprehensive(self):
        frame = np.random.randint(0, 255, (100, 100, 3), dtype=np.uint8)
        result = analyze_colour(frame)
        assert "overall_score" in result
        assert "grade" in result
        assert "exposure" in result
        assert "white_balance" in result
    
    def test_analyze_shot_consistency(self):
        frames = [np.random.randint(0, 255, (100, 100, 3), dtype=np.uint8) for _ in range(3)]
        result = analyze_shot_consistency(frames)
        assert "consistency_score" in result
        assert 0 <= result["consistency_score"] <= 1


class TestColourGrading:
    """Test colour grading functions."""
    
    def test_auto_colour_correct(self):
        frame = np.random.randint(0, 255, (100, 100, 3), dtype=np.uint8)
        result = auto_colour_correct(frame, target_exposure=0.5, preserve_highlights=True)
        assert result["status"] == "success"
        assert "corrected_image" in result
        assert result["corrected_image"].shape == frame.shape
    
    def test_apply_cinematic_look(self):
        frame = np.random.randint(0, 255, (100, 100, 3), dtype=np.uint8)
        for look in ["natural", "warm", "cool", "dramatic"]:
            result = apply_cinematic_look(frame, look=look, intensity=1.0)
            assert result["status"] == "success"
            assert result["graded_image"].shape == frame.shape
    
    def test_apply_film_emulation(self):
        frame = np.random.randint(0, 255, (100, 100, 3), dtype=np.uint8)
        for film in ["kodak_5219", "fuji_eterna", "kodak_2383"]:
            result = apply_film_emulation(frame, film_stock=film, intensity=1.0)
            assert result["status"] == "success"
            assert result["emulated_image"].shape == frame.shape
    
    def test_match_reference_colour(self):
        source = np.random.randint(0, 255, (100, 100, 3), dtype=np.uint8)
        reference = np.random.randint(0, 255, (100, 100, 3), dtype=np.uint8)
        result = match_reference_colour(source, reference, method="mean_std")
        assert result["status"] == "success"
        assert result["matched_image"].shape == source.shape
    
    def test_day_to_night(self):
        frame = np.random.randint(0, 255, (100, 100, 3), dtype=np.uint8)
        result = day_to_night(frame, intensity=1.0)
        assert result["status"] == "success"
        assert result["night_image"].shape == frame.shape
    
    def test_match_project_shots(self):
        frames = [np.random.randint(0, 255, (100, 100, 3), dtype=np.uint8) for _ in range(3)]
        result = match_project_shots(frames, reference_frame=0, method="mean_std")
        assert result["status"] == "success"
        assert len(result["matched_frames"]) == 3
    
    def test_colour_grading_pipeline(self):
        frame = np.random.randint(0, 255, (100, 100, 3), dtype=np.uint8)
        operations = [
            {"type": "auto_correct", "target_exposure": 0.5},
            {"type": "apply_look", "look": "warm", "intensity": 0.8},
        ]
        result = colour_grading_pipeline(frame, operations)
        assert result["status"] == "completed"
        assert "graded_image" in result


class TestColourManagement:
    """Test colour management functions."""
    
    def test_create_lut_1d(self):
        result = create_lut_1d("test_lut", size=256, function="identity")
        assert result["status"] == "created"
        assert result["lut"].shape == (256,)
    
    def test_create_lut_3d(self):
        result = create_lut_3d("test_lut3d", size=17, function="cinematic")
        assert result["status"] == "created"
        assert result["lut_3d"].shape == (17, 17, 17, 3)
    
    def test_apply_lut(self):
        frame = np.random.randint(0, 255, (100, 100, 3), dtype=np.uint8)
        lut = create_lut_3d("test_lut", size=17, function="cinematic")
        result = apply_lut(frame, lut)
        assert result.shape == frame.shape
    
    def test_convert_colour_space(self):
        frame = np.random.randint(0, 255, (100, 100, 3), dtype=np.uint8)
        result = convert_colour_space(frame, source_space="srgb", target_space="rec709")
        assert "converted_image" in result
        assert result["converted_image"].shape == frame.shape
    
    def test_aces_workflow(self):
        frame = np.random.randint(0, 255, (100, 100, 3), dtype=np.uint8)
        result = aces_workflow(frame)
        assert "aces_image" in result
        assert result["aces_image"].shape == frame.shape
    
    def test_hdr_to_sdr(self):
        frame = np.random.randint(0, 255, (100, 100, 3), dtype=np.uint8)
        result = hdr_to_sdr(frame, method="reinhard")
        assert "sdr_image" in result
        assert result["sdr_image"].shape == frame.shape


class TestDirectorColour:
    """Test AI Director colour grading integration."""
    
    def test_director_colour_select(self):
        decision = director_colour_select(
            brief="apply a warm cinematic look",
            has_footage=True,
            has_reference_image=False,
        )
        assert "selected_workflow" in decision
        assert "operations" in decision
        assert len(decision["operations"]) > 0
    
    def test_director_colour_pipeline(self):
        frame = np.random.randint(0, 255, (100, 100, 3), dtype=np.uint8)
        pipeline = director_colour_pipeline(
            brief="apply a warm cinematic look",
            footage=frame,
        )
        assert pipeline["overall_status"] in ("completed", "partial")
        assert "graded_image" in pipeline


class TestColourQC:
    """Test colour grading quality control."""
    
    def test_evaluate_exposure_consistency(self):
        frames = [np.random.randint(0, 255, (100, 100, 3), dtype=np.uint8) for _ in range(3)]
        result = evaluate_exposure_consistency(frames)
        assert "consistency_score" in result
        assert 0 <= result["consistency_score"] <= 1
    
    def test_evaluate_wb_consistency(self):
        frames = [np.random.randint(0, 255, (100, 100, 3), dtype=np.uint8) for _ in range(3)]
        result = evaluate_wb_consistency(frames)
        assert "consistency_score" in result
    
    def test_evaluate_highlight_clipping(self):
        frames = [np.random.randint(0, 255, (100, 100, 3), dtype=np.uint8) for _ in range(3)]
        result = evaluate_highlight_clipping(frames)
        assert "score" in result
    
    def test_evaluate_shadow_detail(self):
        frames = [np.random.randint(0, 255, (100, 100, 3), dtype=np.uint8) for _ in range(3)]
        result = evaluate_shadow_detail(frames)
        assert "score" in result
    
    def test_evaluate_temporal_colour_consistency(self):
        frames = [np.random.randint(0, 255, (100, 100, 3), dtype=np.uint8) for _ in range(5)]
        result = evaluate_temporal_colour_consistency(frames)
        assert "consistency_score" in result
    
    def test_run_colour_qc(self):
        frames = [np.random.randint(0, 255, (100, 100, 3), dtype=np.uint8) for _ in range(3)]
        graded = [np.random.randint(0, 255, (100, 100, 3), dtype=np.uint8) for _ in range(3)]
        result = run_colour_qc(frames, graded)
        assert "overall_score" in result
        assert "status" in result
        assert "metrics" in result


if __name__ == "__main__":
    pytest.main([__file__, "-v"])