"""Creative planning engine for FRAME Studio.

Produces structured production plans from creative instructions.
"""

from __future__ import annotations

import logging
from dataclasses import dataclass, field
from typing import Any, Dict, List, Optional

log = logging.getLogger("creative.planner")


# ---------------------------------------------------------------------------
# Production Profiles
# ---------------------------------------------------------------------------

PRODUCTION_PROFILES = {
    "cinematic_travel": {
        "name": "Cinematic Travel Film",
        "description": "Cinematic travel documentary with professional colour grading",
        "aspect_ratio": "16:9",
        "resolution": (1920, 1080),
        "fps": 30,
        "target_duration": 60.0,
        "pacing": "moderate",
        "transitions": ["cross_dissolve", "fade_black"],
        "colour_look": "warm",
        "music_style": "ambient",
        "graphics": ["opening_title", "lower_third", "credits"],
    },
    "documentary": {
        "name": "Documentary",
        "description": "Professional documentary with natural colour and clear audio",
        "aspect_ratio": "16:9",
        "resolution": (1920, 1080),
        "fps": 25,
        "target_duration": 120.0,
        "pacing": "slow",
        "transitions": ["cross_dissolve", "fade_black"],
        "colour_look": "natural",
        "music_style": "ambient",
        "graphics": ["lower_third", "credits"],
    },
    "social_vertical": {
        "name": "Social Media Vertical",
        "description": "Fast-paced vertical video for social media",
        "aspect_ratio": "9:16",
        "resolution": (1080, 1920),
        "fps": 30,
        "target_duration": 30.0,
        "pacing": "fast",
        "transitions": ["cut", "whip_pan"],
        "colour_look": "vibrant",
        "music_style": "upbeat",
        "graphics": ["kinetic_typography", "lower_third"],
    },
    "commercial": {
        "name": "Commercial Advertisement",
        "description": "High-impact commercial with professional finishing",
        "aspect_ratio": "16:9",
        "resolution": (1920, 1080),
        "fps": 30,
        "target_duration": 30.0,
        "pacing": "fast",
        "transitions": ["cross_dissolve", "zoom_in"],
        "colour_look": "commercial",
        "music_style": "upbeat",
        "graphics": ["opening_title", "lower_third", "credits"],
    },
    "music_video": {
        "name": "Music Video",
        "description": "Music-driven video with beat synchronization",
        "aspect_ratio": "16:9",
        "resolution": (1920, 1080),
        "fps": 30,
        "target_duration": 180.0,
        "pacing": "rhythmic",
        "transitions": ["cut", "flash", "whip_pan"],
        "colour_look": "dramatic",
        "music_style": "beat_sync",
        "graphics": ["kinetic_typography"],
    },
    "personal_film": {
        "name": "Personal Film",
        "description": "Personal storytelling with emotional pacing",
        "aspect_ratio": "16:9",
        "resolution": (1920, 1080),
        "fps": 24,
        "target_duration": 120.0,
        "pacing": "slow",
        "transitions": ["cross_dissolve", "fade_black"],
        "colour_look": "warm",
        "music_style": "emotional",
        "graphics": ["opening_title", "credits"],
    },
    "event_highlights": {
        "name": "Event Highlights",
        "description": "Fast-paced event highlights reel",
        "aspect_ratio": "16:9",
        "resolution": (1920, 1080),
        "fps": 30,
        "target_duration": 60.0,
        "pacing": "fast",
        "transitions": ["cut", "cross_dissolve"],
        "colour_look": "vibrant",
        "music_style": "upbeat",
        "graphics": ["lower_third", "credits"],
    },
}


@dataclass
class ProductionPlanSpec:
    """Structured production plan specification."""
    project_id: str
    title: str
    objective: str
    creative_style: str
    profile: str
    target_duration: float
    aspect_ratio: str
    resolution: Tuple[int, int]
    fps: int
    shot_selection_strategy: str
    pacing: str
    camera_movements: List[str]
    visual_effects: List[str]
    colour_treatment: str
    graphics: List[str]
    music_style: str
    transitions: List[str]
    output_format: str
    quality_requirements: Dict[str, Any]
    metadata: Dict[str, Any] = field(default_factory=dict)


def create_production_plan(
    brief: str,
    profile: str = "cinematic_travel",
    footage_info: Optional[Dict[str, Any]] = None,
) -> ProductionPlanSpec:
    """Create a structured production plan from a creative brief.

    Args:
        brief: User's creative instruction
        profile: Production profile name
        footage_info: Optional footage metadata

    Returns:
        ProductionPlanSpec with validated plan
    """
    if profile not in PRODUCTION_PROFILES:
        profile = "cinematic_travel"

    prof = PRODUCTION_PROFILES[profile]

    # Parse brief for overrides
    brief_lower = brief.lower()

    # Determine aspect ratio from brief
    aspect_ratio = prof["aspect_ratio"]
    if "vertical" in brief_lower or "9:16" in brief_lower:
        aspect_ratio = "9:16"
    elif "square" in brief_lower or "1:1" in brief_lower:
        aspect_ratio = "1:1"
    elif "cinematic" in brief_lower or "2.35" in brief_lower:
        aspect_ratio = "2.35:1"

    # Determine target duration
    target_duration = prof["target_duration"]
    if "short" in brief_lower:
        target_duration = min(target_duration, 30.0)
    elif "long" in brief_lower:
        target_duration = max(target_duration, 120.0)

    # Resolution from aspect ratio
    if aspect_ratio == "9:16":
        resolution = (1080, 1920)
    elif aspect_ratio == "1:1":
        resolution = (1080, 1080)
    elif aspect_ratio == "2.35:1":
        resolution = (2560, 1080)
    else:
        resolution = prof["resolution"]

    # Camera movements based on content
    camera_movements = ["subtle_dolly"]
    if "travel" in brief_lower or "cinematic" in brief_lower:
        camera_movements = ["subtle_dolly", "slow_pan"]
    if "action" in brief_lower:
        camera_movements = ["dolly_zoom", "quick_pan"]

    # Visual effects
    visual_effects = []
    if "vfx" in brief_lower or "effects" in brief_lower:
        visual_effects = ["light_rays", "particles"]
    if "cgi" in brief_lower or "3d" in brief_lower:
        visual_effects.append("blender_cgi")

    # Colour treatment
    colour_treatment = prof["colour_look"]
    if "warm" in brief_lower:
        colour_treatment = "warm"
    elif "cool" in brief_lower:
        colour_treatment = "cool"
    elif "dramatic" in brief_lower:
        colour_treatment = "dramatic"
    elif "natural" in brief_lower:
        colour_treatment = "natural"

    # Shot selection strategy
    shot_strategy = "best_quality"
    if "story" in brief_lower:
        shot_strategy = "story_aware"
    elif "action" in brief_lower:
        shot_strategy = "motion_priority"

    plan = ProductionPlanSpec(
        project_id=f"proj_{hash(brief) % 10000:04d}",
        title=brief[:50],
        objective=brief,
        creative_style=prof["name"],
        profile=profile,
        target_duration=target_duration,
        aspect_ratio=aspect_ratio,
        resolution=resolution,
        fps=prof["fps"],
        shot_selection_strategy=shot_strategy,
        pacing=prof["pacing"],
        camera_movements=camera_movements,
        visual_effects=visual_effects,
        colour_treatment=colour_treatment,
        graphics=prof["graphics"],
        music_style=prof["music_style"],
        transitions=prof["transitions"],
        output_format="mp4",
        quality_requirements={
            "min_quality_score": 0.6,
            "target_resolution": resolution,
            "target_fps": prof["fps"],
        },
    )

    log.info("Created production plan: %s (profile=%s, duration=%.1fs, aspect=%s)",
             plan.project_id, profile, target_duration, aspect_ratio)
    return plan

    # Add metadata
    plan.metadata = {
        "brief": brief,
        "profile": profile,
        "created_at": __import__("datetime").datetime.now().isoformat(),
    }

    return plan


def get_available_profiles() -> List[str]:
    """Get list of available production profiles."""
    return list(PRODUCTION_PROFILES.keys())


def get_profile_info(profile: str) -> Optional[Dict[str, Any]]:
    """Get information about a production profile."""
    return PRODUCTION_PROFILES.get(profile)