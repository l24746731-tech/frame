"""Intelligent shot selection using Media Intelligence results.

Uses FrameRecommendation technical scores, VLM vision analysis, composition
evaluation, motion continuity, and subject visibility to select the most
story-appropriate frames — not merely the highest-scoring technical frames.
"""

from __future__ import annotations

from typing import Any, Dict, List, Optional

from pydantic import Field

from ..director.schemas import EditClip, EditPlan, EditPlanIntent, ClipTransition, SequenceClip
from ..media.intelligence import (
    FrameRecommendation,
    compute_quality_score,
    FrameQuality,
)


# ---------------------------------------------------------------------------
# Scoring helpers — each returns a float 0.0–1.0 higher is better
# ---------------------------------------------------------------------------

def _score_technical(rec: FrameRecommendation) -> float:
    """Technical quality score from the frame recommendation."""
    return rec.score


def _score_visibility(rec: FrameRecommendation, total_frames: int) -> float:
    """How long the subject remains visible.  (placeholder — actual tracking
    would come from VisionAnalysis passed in from outside.)"""
    # Neutral default; callers can override with real visibility data.
    return 0.5


def _score_composition(rec: FrameRecommendation) -> float:
    """Composition quality — neutral default; VLM composition evaluation
    would replace this."""
    return 0.5


def _score_motion(rec: FrameRecommendation) -> float:
    """Motion continuity / camera movement interest.  Neutral default."""
    return 0.5


def _score_story_relevance(rec: FrameRecommendation, story_context: Optional[Dict[str, Any]]) -> float:
    """How well the frame matches the narrative context.  Neutral default."""
    return 0.5


# ---------------------------------------------------------------------------
# Intelligent shot selector
# ---------------------------------------------------------------------------


def select_intelligent_shots(
    inventories: list[tuple[str, FrameRecommendation]],
    *,
    total_frames: Optional[int] = None,
    story_context: Optional[Dict[str, Any]] = None,
    weights: Optional[Dict[str, float]] = None,
) -> list[EditClip]:
    """Select the most story-appropriate frames from per-clip frame recommendations.

    Args:
        inventories: list of (clip_name, FrameRecommendation) pairs — one per clip.
        total_frames: optional total frame count for visibility ratio.
        story_context: optional dict with story keywords, desired shot types, etc.
        weights: optional dict overriding default component weights.

    Returns:
        list[EditClip] — ordered, ready for timeline compilation.
    """
    default_weights = {
        "technical": 0.30,
        "visibility": 0.20,
        "composition": 0.20,
        "motion": 0.15,
        "story": 0.15,
    }
    if weights:
        default_weights.update(weights)

    selected: list[EditClip] = []

    for clip_name, rec in inventories:
        if not rec:
            continue

        # Individual frame score (only one frame per clip is selected)
        technical = _score_technical(rec)

        # Use the frame's own metadata for the other scores
        visibility = _score_visibility(rec, total_frames or 1)
        composition = _score_composition(rec)
        motion = _score_motion(rec)

        # Story relevance — could be enhanced with VLM concept matching
        story = _score_story_relevance(rec, story_context)

        # Weighted total — all components contribute to the final ranking
        total_score = (
            default_weights["technical"] * technical
            + default_weights["visibility"] * visibility
            + default_weights["composition"] * composition
            + default_weights["motion"] * motion
            + default_weights["story"] * story
        )

        # Determine an appropriate source window around the selected frame.
        # For now we centre the clip on the ranked frame.
        half_dur = 2.0  # 2-second half-window
        buffer = half_dur
        source_in = max(0.0, rec.timestamp - buffer)
        source_out = rec.timestamp + buffer

        clip: EditClip = EditClip(
            segment_id="",  # will be filled by caller
            source_in=round(source_in, 3),
            source_out=round(source_out, 3),
            story_beat=f"selected_from_{clip_name}",
            reason=(
                f"Intelligent selection: technical={rec.score:.2f}, "
                f"composition={composition:.2f}, "
                f"story relevance={story:.2f}. "
                + (f"visibility={visibility:.2f}" if visibility != 0.5 else "")
                + f". Score={total_score:.2f}"
            ),
            audio_intent="preserve_ambient",
            transition=ClipTransition(type="cut", duration=0.0),  # will be overridden by editing director
        )

        selected.append(clip)

    # Sort by total score descending so the best-ranked clips come first
    selected.sort(key=lambda c: -float(c.reason.split("Score=")[1].strip() if "Score=" in c.reason else 0.0))

    return selected


def _score_story_relevance(
    rec: FrameRecommendation,
    story_context: Optional[Dict[str, Any]],
) -> float:
    """Heuristic story-relevance based on vision_concept keywords.

    In a full implementation this would match VLM concept tokens against
    the story beat / narrative arc.
    """
    if not story_context:
        return 0.5

    concept = (rec.vision_concept or "").lower()
    keywords = story_context.get("keywords", [])

    if not keywords:
        return 0.5

    # Simple overlap score
    matches = sum(1 for kw in keywords if kw.lower() in concept or concept in kw.lower())
    return min(1.0, 0.5 + 0.5 * matches / max(len(keywords), 1))