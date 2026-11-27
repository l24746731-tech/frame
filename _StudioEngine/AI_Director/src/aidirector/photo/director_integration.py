"""Integration between photo editing engine and AI Director.

The AI Director should understand when to use compositing, inpainting or
generative image editing based on the user's creative brief and available media.
"""

from __future__ import annotations

import logging
from typing import Any, Dict, List, Optional, Tuple

from pydantic import BaseModel, Field

from ..photo.workflow import edit_photo_composite, auto_composite_from_brief
from ..photo.quality import QualityDimensions
from ..director.schemas import EditPlan, EditClip, EditPlanIntent, PlanMusic
from ..director.schemas import EditPlanStory

log = logging.getLogger("photo.director_integration")


# ---------------------------------------------------------------------------
# Director-aware photo editing decision
# ---------------------------------------------------------------------------

def director_should_use_compositing(
    brief: str,
    has_source_media: bool,
    has_background_media: bool,
    available_tools: Optional[List[str]] = None,
) -> Dict[str, Any]:
    """Determine if the AI Director should use photo compositing.

    The Director evaluates the creative brief and available resources
    to decide between:
    - Compositing (extract + place)
    - Inpainting (fill/remove)
    - Generative editing (AI generation)
    - No editing needed

    Args:
        brief: User's creative natural language brief
        has_source_media: Whether source photos are available
        has_background_media: Whether background photos are available
        available_tools: List of available tool names

    Returns:
        Dict with decision and reasoning
    """
    decision = {
        "action": "none",
        "reason": "",
        "confidence": 0.0,
        "tools": [],
    }

    # Check if we have the media needed for compositing
    can_composite = has_source_media and has_background_media

    # Check brief for compositing-related keywords
    brief_lower = brief.lower()
    compositing_keywords = [
        "extract",
        "place",
        "insert",
        "composite",
        "compositing",
        "background",
        "insert person",
        "put person",
        "merge",
        "combine photos",
        "combine images",
    ]

    mentions_compositing = any(kw in brief_lower for kw in compositing_keywords)

    # Decision logic
    if not has_source_media:
        decision["action"] = "none"
        decision["reason"] = "No source photograph provided for extraction"
        decision["confidence"] = 0.9
    elif not has_background_media and mentions_compositing:
        decision["action"] = "none"
        decision["reason"] = "Background photograph needed for compositing"
        decision["confidence"] = 0.85
    elif can_composite and mentions_compositing:
        decision["action"] = "compositing"
        decision["reason"] = "Creative brief requests person extraction and placement"
        decision["confidence"] = 0.95
        decision["tools"] = ["photo_extraction", "compositing", "quality_evaluation"]
    elif can_composite:
        # No explicit compositing keyword, but media available
        # Director may still choose compositing based on brief analysis
        decision["action"] = "compositing" if _brief_suggests_placement(brief) else "none"
        decision["reason"] = _brief_placement_reason(brief)
        decision["confidence"] = 0.6
        if decision["action"] == "compositing":
            decision["tools"] = ["photo_extraction", "compositing"]
    else:
        decision["action"] = "none"
        decision["reason"] = "Insufficient media for requested operation"
        decision["confidence"] = 0.9

    log.info("Director decision: %s (confidence=%.2f)", decision["action"], decision["confidence"])
    return decision


def _brief_suggests_placement(brief: str) -> bool:
    """Check if the brief suggests placement/compositing."""
    placement_keywords = [
        "place",
        "insert",
        "put",
        "add",
        "merge",
        "combine",
        "background",
        "environment",
        "scene",
        "setting",
    ]
    brief_lower = brief.lower()
    return any(kw in brief_lower for kw in placement_keywords)


def _brief_placement_reason(brief: str) -> str:
    """Generate a human-readable reason for the director's decision."""
    brief_lower = brief.lower()
    if "extract" in brief_lower:
        return "User wants to extract and reposition a person"
    elif "insert" in brief_lower:
        return "User wants to insert a person into a new environment"
    elif "composite" in brief_lower:
        return "User wants photo compositing"
    elif "background" in brief_lower:
        return "User wants to combine images with background"
    else:
        return "Director evaluating media availability"


# ---------------------------------------------------------------------------
# Director-guided photo editing execution
# ---------------------------------------------------------------------------

def execute_director_compositing(
    brief: str,
    source_media: List[Any],
    background_media: List[Any],
    *,
    target_quality: float = 0.80,
    generate_shadows: bool = True,
) -> Dict[str, Any]:
    """Execute compositing as directed by the AI Director.

    Args:
        brief: User's creative brief
        source_media: Source photographs with people
        background_media: Background photographs
        target_quality: Minimum quality score to accept
        generate_shadows: Whether to generate shadows

    Returns:
        Dict with execution results
    """
    # First, let the director decide
    decision = director_should_use_compositing(
        brief, len(source_media) > 0, len(background_media) > 0,
    )

    result = {
        "director_decision": decision,
        "edit_results": [],
        "status": "cancelled",
    }

    if decision["action"] != "compositing":
        result["reason"] = decision["reason"]
        return result

    # Execute the compositing workflow
    try:
        results = auto_composite_from_brief(
            brief, source_media, background_media,
        )

        # Filter by quality
        acceptable = []
        for r in results:
            if r.quality_dims.overall >= target_quality:
                acceptable.append(r)
            else:
                log.info(
                    "Result %d below quality target: %.3f",
                    len(acceptable), r.quality_dims.overall,
                )

        result["edit_results"] = acceptable
        result["status"] = "completed"
        result["director_decision"] = decision

        if not acceptable:
            result["reason"] = "No results met quality target (%.2f)" % target_quality
        elif len(acceptable) == 1:
            result["reason"] = "One acceptable composite generated"
        else:
            result["reason"] = "%d acceptable composites generated" % len(acceptable)

    except Exception as e:
        result["status"] = "failed"
        result["error"] = str(e)
        log.error("Director compositing failed: %s", e)

    return result


# ---------------------------------------------------------------------------
# AI Director schema extensions for photo editing
# ---------------------------------------------------------------------------

class PhotoEditIntent(BaseModel):
    """Intent specification for photo editing operations."""

    action: str = "composite"  # composite | extract | remove | touchup
    subject_prompt: str = "person"  # Text prompt for subject detection
    target_placement: str = "auto"  # auto | center | rule_of_thirds | free
    target_quality: float = 0.80  # Minimum acceptable quality (0.0-1.0)
    generate_shadows: bool = True  # Whether to generate realistic shadows
    preserve_skin_tone: bool = True  # Preserve original skin characteristics
    composition_rule: str = "rule_of_thirds"  # center | rule_of_thirds | golden_ratio


class PhotoEditPlan(BaseModel):
    """A photo editing plan persisted in the Edit Plan format."""

    version: int = 1
    intent: PhotoEditIntent
    source_image_index: int = 0  # Which source image (for multi-source)
    background_image_index: int = 0  # Which background image
    placement: Tuple[float, float] = (0.5, 0.5)  # Normalized (x, y)
    scaling: Tuple[float, float] = (1.0, 1.0)  # (width, height) scale
    quality_target: float = 0.80
    status: str = "pending"  # pending | in_progress | completed | needs_revision
    quality_score: Optional[float] = None
    issues: List[str] = Field(default_factory=list)
    recommendations: List[str] = Field(default_factory=list)


# ---------------------------------------------------------------------------
# Director revision support
# ---------------------------------------------------------------------------

def apply_director_revision(
    edit_plan: PhotoEditPlan,
    revision_notes: str,
) -> PhotoEditPlan:
    """Apply a creative revision to an existing photo edit plan.

    Supported revision types:
    - "make more realistic"    -> improve lighting/colour matching
    - "fewer shadows"          -> reduce shadow opacity
    - "sharper edges"          -> refine mask edges
    - "different placement"    -> try alternative composition
    - "sharper focus"          -> improve focus matching
    - "higher quality"         -> raise quality target

    Args:
        edit_plan: Existing photo edit plan
        revision_notes: User's revision request

    Returns:
        Updated photo edit plan
    """
    rev_lower = revision_notes.lower()
    plan = edit_plan  # copy reference

    if "more realistic" in rev_lower or "realistic" in rev_lower:
        plan.intent.target_quality = min(1.0, plan.intent.target_quality + 0.1)
        if not plan.intent.generate_shadows:
            plan.intent.generate_shadows = True

    if "fewer shadows" in rev_lower or "reduce shadows" in rev_lower:
        plan.intent.generate_shadows = False

    if "sharper edges" in rev_lower:
        # Would trigger mask refinement in production
        pass

    if "different placement" in rev_lower or "new placement" in rev_lower:
        # Would re-run composite with different placement
        plan.placement = (0.5, 0.5)  # reset to center

    if "sharper focus" in rev_lower:
        # Would improve focus/mask quality
        pass

    if "higher quality" in rev_lower:
        plan.intent.target_quality = min(1.0, plan.intent.target_quality + 0.15)

    # Re-compute quality expectations
    # (in production, would re-evaluate the composite)

    log.info("Director revision applied: %s", revision_notes)
    return plan