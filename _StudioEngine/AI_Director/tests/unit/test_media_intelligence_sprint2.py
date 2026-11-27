"""Sprint 2 Advanced Media Intelligence — automated tests."""
from __future__ import annotations

from pathlib import Path

import pytest

from aidirector.ai.schemas import VisionAnalysis
from aidirector.media.intelligence import (
    ShotClassificationVLM,
    CompositionEvaluation,
    SubjectVisibility,
    MotionContinuity,
    FrameSelectionExplanation,
    BestTake,
    classify_shot_vlm,
    evaluate_composition_vlm,
    track_subject_visibility,
    analyze_motion_continuity,
    explain_frame_selection,
    identify_best_take,
    get_quality_weights,
    QUALITY_WEIGHT_PRESETS,
    MediaInventory,
    FrameRecommendation,
)


# ---------------------------------------------------------------------------
# Tests: Quality weight presets
# ---------------------------------------------------------------------------

def test_quality_weight_presets_sum_to_one():
    """All quality weight presets must sum to 1.0."""
    for name, weights in QUALITY_WEIGHT_PRESETS.items():
        total = sum(weights.values())
        assert abs(total - 1.0) < 1e-9, f"Preset '{name}' weights sum to {total}, not 1.0"


def test_get_quality_weights():
    """get_quality_weights returns correct preset."""
    travel = get_quality_weights("travel")
    assert travel["composition"] == 0.20
    assert travel["sharpness"] == 0.25

    action = get_quality_weights("action")
    assert action["sharpness"] == 0.35
    assert action["composition"] == 0.10

    unknown = get_quality_weights("nonexistent")
    assert unknown == get_quality_weights("general")


# ---------------------------------------------------------------------------
# Tests: VLM shot classification
# ---------------------------------------------------------------------------

def test_classify_shot_vlm_close_up():
    """VLM classifies close-up shots from face/detail descriptions."""
    va = VisionAnalysis(
        description="A close-up of a person's face with emotional expression",
        subjects=["person", "face"],
        camera_motion="static",
    )
    result = classify_shot_vlm(va)
    assert result.shot_type == "close-up"
    assert result.confidence >= 0.5
    assert isinstance(result.reasoning, str)


def test_classify_shot_vlm_establishing():
    """VLM classifies establishing shots from landscape descriptions."""
    va = VisionAnalysis(
        description="A wide landscape view of mountains and cityscape",
        subjects=[],
        camera_motion="pan",
    )
    result = classify_shot_vlm(va)
    assert result.shot_type == "establishing"
    assert result.confidence >= 0.5


def test_classify_shot_vlm_medium():
    """VLM classifies medium shots with subjects."""
    va = VisionAnalysis(
        description="A person standing in a room",
        subjects=["person"],
        camera_motion="tilt",
    )
    result = classify_shot_vlm(va)
    assert result.shot_type == "medium"


def test_classify_shot_vlm_wide():
    """VLM classifies wide shots when no specific subject."""
    va = VisionAnalysis(
        description="Empty room with furniture",
        subjects=[],
        camera_motion=None,
    )
    result = classify_shot_vlm(va)
    assert result.shot_type in ("wide", "establishing")


# ---------------------------------------------------------------------------
# Tests: Composition evaluation
# ---------------------------------------------------------------------------

def test_evaluate_composition_vlm_centered():
    """Composition evaluation detects centered subjects."""
    va = VisionAnalysis(
        description="A centered symmetrical portrait of a person",
        subjects=["person"],
    )
    result = evaluate_composition_vlm(va)
    assert 0.0 <= result.rule_of_thirds_score <= 1.0
    assert result.subject_centered is True
    assert result.symmetry > 0.0


def test_evaluate_composition_vlm_rule_of_thirds():
    """Composition evaluation detects off-center rule-of-thirds."""
    va = VisionAnalysis(
        description="Subject placed off-center using rule of thirds",
        subjects=["person"],
    )
    result = evaluate_composition_vlm(va)
    assert result.rule_of_thirds_score >= 0.7


def test_evaluate_composition_vlm_depth():
    """Composition evaluation detects depth layers."""
    va = VisionAnalysis(
        description="Foreground subject with background landscape depth layers",
        subjects=["person"],
    )
    result = evaluate_composition_vlm(va)
    assert result.depth_layers >= 2


# ---------------------------------------------------------------------------
# Tests: Subject visibility tracking
# ---------------------------------------------------------------------------

def test_track_subject_visibility():
    """Subject visibility tracking across frames."""
    va1 = VisionAnalysis(description="frame 1", subjects=["person", "dog"])
    va2 = VisionAnalysis(description="frame 2", subjects=["person"])
    va3 = VisionAnalysis(description="frame 3", subjects=["dog"])

    analyses = [(0, va1), (1, va2), (2, va3)]
    results = track_subject_visibility(analyses, total_frames=3)

    person = next((r for r in results if r.subject_name == "person"), None)
    assert person is not None
    assert person.frames_visible == 2
    assert abs(person.visibility_ratio - 2 / 3) < 1e-3

    dog = next((r for r in results if r.subject_name == "dog"), None)
    assert dog is not None
    assert dog.frames_visible == 2


# ---------------------------------------------------------------------------
# Tests: Motion continuity
# ---------------------------------------------------------------------------

def test_analyze_motion_continuity_static():
    """Motion continuity detects static camera."""
    va1 = VisionAnalysis(description="static", camera_motion="static")
    va2 = VisionAnalysis(description="static", camera_motion="static")
    analyses = [(0, va1), (1, va2)]
    result = analyze_motion_continuity(analyses)
    assert result.camera_motion == "static"
    assert result.motion_smoothness == 1.0


def test_analyze_motion_continuity_handheld():
    """Motion continuity detects handheld shake."""
    va1 = VisionAnalysis(description="shake", camera_motion="handheld shake")
    va2 = VisionAnalysis(description="shake", camera_motion="handheld shake")
    analyses = [(0, va1), (1, va2)]
    result = analyze_motion_continuity(analyses)
    assert result.camera_motion == "handheld shake"
    assert result.motion_blur_detected is True


def test_analyze_motion_continuity_no_motion():
    """Motion continuity with no camera_motion data returns neutral."""
    va1 = VisionAnalysis(description="no motion data")
    analyses = [(0, va1)]
    result = analyze_motion_continuity(analyses)
    assert result.camera_motion is None
    assert result.motion_smoothness == 0.5


# ---------------------------------------------------------------------------
# Tests: Frame selection explanation
# ---------------------------------------------------------------------------

def test_explain_frame_selection_selected():
    """Explanation for a selected frame."""
    rec = FrameRecommendation(
        frame_index=5, timestamp=10.0, score=0.9, rank=1,
        reasons=["sharp"], warnings=[],
        sharpness=8.0, mean_luma=150.0, vision_concept="person",
        selected=True,
    )
    result = explain_frame_selection(rec)
    assert result.selected is True
    assert result.score == 0.9
    assert "sharp focus" in result.strengths
    assert result.frame_index == 5


def test_explain_frame_selection_rejected():
    """Explanation for a rejected frame."""
    rec = FrameRecommendation(
        frame_index=2, timestamp=4.0, score=0.3, rank=5,
        reasons=[], warnings=["soft_focus", "over_exposed"],
        sharpness=2.0, mean_luma=250.0,
    )
    result = explain_frame_selection(rec)
    assert result.selected is False
    assert "soft_focus" in result.weaknesses
    assert "over_exposed" in result.weaknesses


# ---------------------------------------------------------------------------
# Tests: Best-take identification
# ---------------------------------------------------------------------------

def test_identify_best_take_single_clip():
    """Best-take identification for a single clip."""
    inv = MediaInventory(
        total_files=1, video_files=1, image_files=0, audio_files=0,
        detected_scenes=[], all_shots=[],
        frame_recommendations=[
            FrameRecommendation(frame_index=0, timestamp=0.0, score=0.5, rank=1),
            FrameRecommendation(frame_index=1, timestamp=1.0, score=0.9, rank=2),
        ],
        technical_summary={},
    )
    takes = identify_best_take([("clip1.mp4", inv)])
    assert len(takes) == 1
    assert takes[0].clip_name == "clip1.mp4"
    assert takes[0].best_frame_score == 0.9


def test_identify_best_take_multiple_clips():
    """Best-take identification ranks clips by score."""
    inv1 = MediaInventory(
        total_files=1, video_files=1, image_files=0, audio_files=0,
        detected_scenes=[], all_shots=[],
        frame_recommendations=[FrameRecommendation(frame_index=0, timestamp=0.0, score=0.7, rank=1)],
        technical_summary={},
    )
    inv2 = MediaInventory(
        total_files=1, video_files=1, image_files=0, audio_files=0,
        detected_scenes=[], all_shots=[],
        frame_recommendations=[FrameRecommendation(frame_index=0, timestamp=0.0, score=0.9, rank=1)],
        technical_summary={},
    )
    takes = identify_best_take([("clip_a.mp4", inv1), ("clip_b.mp4", inv2)])
    assert takes[0].clip_name == "clip_b.mp4"  # higher score first
    assert takes[0].best_frame_score == 0.9
    assert takes[1].best_frame_score == 0.7


# ---------------------------------------------------------------------------
# Tests: Schema validation
# ---------------------------------------------------------------------------

def test_shot_classification_vlm():
    """ShotClassificationVLM schema is valid."""
    sc = ShotClassificationVLM(
        shot_type="close-up", confidence=0.9, reasoning="face detected",
        subjects_in_frame=["person"],
    )
    assert sc.shot_type == "close-up"
    assert sc.confidence == 0.9
    assert "person" in sc.subjects_in_frame


def test_composition_evaluation():
    """CompositionEvaluation schema is valid."""
    ce = CompositionEvaluation(
        rule_of_thirds_score=0.8, subject_centered=False,
        leading_lines=True, symmetry=0.2, depth_layers=2,
        reasoning="off-center with leading lines",
    )
    assert ce.rule_of_thirds_score == 0.8
    assert ce.depth_layers == 2


def test_subject_visibility():
    """SubjectVisibility schema is valid."""
    sv = SubjectVisibility(
        subject_name="person",
        first_seen_frame=0,
        last_seen_frame=10,
        frames_visible=11,
        visibility_ratio=0.733,
    )
    assert sv.visibility_ratio == 0.733


def test_motion_continuity():
    """MotionContinuity schema is valid."""
    mc = MotionContinuity(
        camera_motion="pan", motion_smoothness=0.8,
        frame_to_frame_variation=0.2, motion_blur_detected=False,
    )
    assert mc.camera_motion == "pan"
    assert mc.motion_blur_detected is False


def test_frame_selection_explanation():
    """FrameSelectionExplanation schema is valid."""
    fse = FrameSelectionExplanation(
        frame_index=3, selected=True, score=0.85,
        strengths=["sharp focus", "good exposure"],
        weaknesses=[],
        recommendation="Frame 3 at 6.0s is recommended with score 0.85.",
    )
    assert fse.selected is True
    assert len(fse.strengths) == 2


def test_best_take():
    """BestTake schema is valid."""
    bt = BestTake(
        clip_name="vacation.mp4",
        best_frame_index=42,
        best_frame_score=0.92,
        best_frame_timestamp=14.0,
        reason="Best frame at 14.0s (score 0.92) — sharp",
    )
    assert bt.best_frame_score == 0.92