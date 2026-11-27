#!/usr/bin/env python3
"""Creative Brief Interpreter for FRAME Studio.

Transforms detailed natural-language instructions into a validated
creative specification using the Phase 2 data contracts.

Maps user brief -> structured CreativeBrief with mandatory/optional
classification, gap detection, and AI-suggestion tracking.
"""

from __future__ import annotations

import re
from dataclasses import dataclass, field
from enum import Enum
from typing import Any, Dict, List, Optional

import logging

log = logging.getLogger("creative.brief_interpreter")


class BriefMandatory(Enum):
    """Identifies which brief fields are mandatory (user-approved)."""
    YES = "mandatory"
    OPTIONAL = "optional"
    AI_SUGGESTED = "ai_suggested"


class ProjectType(Enum):
    """Enumerated project types."""
    TRAVEL_FILM = "travel_film"
    DOCUMENTARY = "documentary"
    MUSIC_VIDEO = "music_video"
    NARRATIVE = "narrative"
    COMMERCIAL = "commercial"
    PERSONAL_FILM = "personal_film"
    EVENT_HIGHLIGHTS = "event_highlights"


@dataclass
class CreativeBrief:
    """User-provided creative brief with mandatory/optional identification."""

    # === MANDATORY USER INSTRUCTIONS (never override without approval) ===
    project_type: str = ""
    """Project type: travel_film, documentary, music_video, narrative, etc."""

    subject: str = ""
    """What the film is about in user's own words."""

    story_core: str = ""
    """Core narrative: what the video should ultimately convey."""

    # === STORY ELEMENTS ===
    intended_audience: Optional[str] = None
    """Who this is for (e.g., "family vlog subscribers", "film festival entries")."""

    emotional_direction: Optional[str] = None
    """Intended emotional progression (e.g., "uplifting", "melancholic", "tense")."""

    # === VISUAL STYLE ===
    visual_style: Optional[str] = None
    """Preferred style from: cinematic_travel, documentary, hollywood, dark_cinematic,
    luxury_commercial, adventure, emotional, nature_documentary, music_video,
    vintage_film, modern_commercial, atmospheric."""

    aspect_ratio: Optional[str] = None
    """Target aspect ratio (e.g., "16:9", "9:16", "4:3")."""

    target_duration: Optional[float] = None
    """Requested total duration in seconds."""

    # === PACING AND ENERGY ===
    pacing: Optional[str] = None
    """Pacing quality (e.g., "moderate", "energetic", "slow", "fast")."""

    energy_curve: Optional[str] = None
    """How energy changes over time (e.g., "start_low_peak_high", "monotonic_high")."""

    # === MUSIC AND AUDIO ===
    music_requirements: Optional[str] = None
    """User's own music description (e.g., "emotional piano build, folk vocals")."""

    specific_music_tracks: List[str] = field(default_factory=list)
    """User-supplied track IDs or file references — never silently replaced."""

    avoid_music: List[str] = field(default_factory=list)
    """Music styles or tracks to avoid."""

    # === EFFECTS AND TRANSITIONS ===
    requested_effects: List[str] = field(default_factory=list)
    """Effect names user explicitly requested."""

    requested_transitions: List[str] = field(default_factory=list)
    """Transition types user explicitly requested."""

    requested_titles: List[str] = field(default_factory=list)
    """Title/graphics text user requested."""

    # === MANDATORY vs OPTIONAL MARKING ===
    mandatory_fields: List[str] = field(default_factory=list)
    """Field names user insisted on (never override without explicit approval)."""

    optional_enhancements: List[str] = field(default_factory=list)
    """Enhancements AI may propose beyond what user requested."""

    # === DETECTED/GENERATED ===
    detected_gaps: List[str] = field(default_factory=list)
    """What information was requested but not provided by user."""

    ai_suggestions: List[str] = field(default_factory=list)
    """AI-proposed improvements beyond the brief."""

    # === VALIDATION ===
    is_valid: bool = False
    """Whether the brief has all mandatory fields filled."""

    validation_errors: List[str] = field(default_factory=list)
    """Why the brief is invalid (missing mandatory fields, conflicts, etc.)."""

    def to_dict(self) -> Dict[str, Any]:
        """Serialize to dict for JSON persistence."""
        return {
            k: v for k, v in self.__dict__.items()
            if not k.startswith("_") and v is not None
        }

    @classmethod
    def from_dict(cls, data: Dict[str, Any]) -> CreativeBrief:
        """Deserialize from dict."""
        kwargs = {k: v for k, v in data.items() if k in cls.__dataclass_fields__}
        return cls(**kwargs)


def classify_requirement(field_value: str, user_explicit: bool = True) -> BriefMandatory:
    """Classify a brief field as mandatory, optional, or AI-suggested.

    Args:
        field_value: The field value string.
        user_explicit: Whether the user explicitly set this field.

    Returns:
        BriefMandatory enum value.
    """
    if not user_explicit and field_value:
        return BriefMandatory.AI_SUGGESTED
    if field_value:
        return BriefMandatory.YES
    return BriefMandatory.OPTIONAL


def detect_project_type(brief: str) -> ProjectType:
    """Detect the project type from the creative brief text.

    Args:
        brief: The user's creative instruction text.

    Returns:
        ProjectType enum value.
    """
    brief_lower = brief.lower()

    # Keyword mapping to project types
    travel_keywords = ["travel", "journey", "road trip", "exploring", "adventure", "mountains", "landscape"]
    documentary_keywords = ["documentary", "real story", "interview", "fact", "investigative", "profile"]
    music_video_keywords = ["music video", "song", "lyrics", "beat", "rhythmic", "performance"]
    narrative_keywords = ["story", "character", "plot", "drama", "fiction", "scripted"]
    commercial_keywords = ["commercial", "advertisement", "product", "brand", "sell", "market"]
    personal_keywords = ["personal", "memoir", "family", "memory", "legacy"]
    event_keywords = ["event highlights", "wedding", "celebration", "footage", "compilation"]

    # Check each type in order of specificity
    keyword_counts = {
        ProjectType.TRAVEL_FILM: sum(1 for k in travel_keywords if k in brief_lower),
        ProjectType.DOCUMENTARY: sum(1 for k in documentary_keywords if k in brief_lower),
        ProjectType.MUSIC_VIDEO: sum(1 for k in music_video_keywords if k in brief_lower),
        ProjectType.NARRATIVE: sum(1 for k in narrative_keywords if k in brief_lower),
        ProjectType.COMMERCIAL: sum(1 for k in commercial_keywords if k in brief_lower),
        ProjectType.PERSONAL_FILM: sum(1 for k in personal_keywords if k in brief_lower),
        ProjectType.EVENT_HIGHLIGHTS: sum(1 for k in event_keywords if k in brief_lower),
    }

    # Find the type with the most matching keywords
    best_type = max(keyword_counts, key=keyword_counts.get)

    # Only return a specific type if we have at least 2 matching keywords
    # otherwise default to travel_film
    if keyword_counts[best_type] >= 2:
        return best_type
    return ProjectType.TRAVEL_FILM  # default


def extract_creative_brief(brief: str) -> CreativeBrief:
    """Extract and structure a creative brief from natural-language instructions.

    Args:
        brief: The user's creative instruction text.

    Returns:
        CreativeBrief with extracted and classified fields.
    """
    brief_lower = brief.lower()
    project_type = detect_project_type(brief)

    # Initialize brief with defaults
    cb = CreativeBrief(
        project_type=project_type.value,
        subject="",
        story_core="",
    )

    # === Extract subject (what the film is about) ===
    # Look for "about", "featuring", "showing" patterns
    subject_patterns = [
        r"about\s+([^.!?]+)",
        r"featuring\s+([^.!?]+)",
        r"showing\s+([^.!?]+)",
        r"my\s+([^.!?]+)",
    ]
    for pattern in subject_patterns:
        m = re.search(pattern, brief, re.IGNORECASE)
        if m:
            cb.subject = m.group(1).strip()
            break

    # If no subject detected from patterns, use the first meaningful noun phrase
    if not cb.subject:
        # Simple heuristic: find capitalized phrases or key nouns
        words = re.findall(r"\b[A-Z][a-z]+(?:\s+[A-Z][a-z]+)*\b", brief)
        if words:
            cb.subject = " ".join(words[:3])

    # === Extract story core ===
    # Look for "story", "narrative", "ending", "beginning" patterns
    story_patterns = [
        r"story\s+([^.!?]+)",
        r"narrative\s+([^.!?]+)",
        r"ending\s+([^.!?]+)",
        r"beginning\s+([^.!?]+)",
    ]
    for pattern in story_patterns:
        m = re.search(pattern, brief, re.IGNORECASE)
        if m:
            cb.story_core = m.group(1).strip()
            break

    # If still no story core, use the brief itself (trimmed)
    if not cb.story_core:
        cb.story_core = brief.strip()[:200]

    # === Extract project type overrides ===
    if project_type != ProjectType.TRAVEL_FILM:
        cb.project_type = project_type.value

    # === Extract visual style ===
    style_keywords = {
        "cinematic_travel": ["cinematic travel", "cinematic", "travel film"],
        "documentary": ["documentary", "docu", "natural light"],
        "hollywood": ["hollywood", "blockbuster", "cinematic"],
        "dark_cinematic": ["dark cinematic", "noir", "moody"],
        "luxury_commercial": ["luxury commercial", "high-end"],
        "adventure": ["adventure", "action", "exciting"],
        "emotional": ["emotional", "heartfelt", "sentimental"],
        "nature_documentary": ["nature documentary", "wildlife", "natural"],
        "music_video": ["music video", "performance", "concert"],
        "vintage_film": ["vintage", "film grain", "retro"],
        "modern_commercial": ["modern commercial", "clean", "corporate"],
        "atmospheric": ["atmospheric", "mood", "atmosphere"],
    }
    for style_name, keywords in style_keywords.items():
        if any(k in brief_lower for k in keywords):
            cb.visual_style = style_name
            break

    # === Extract aspect ratio ===
    if "9:16" in brief_lower or "vertical" in brief_lower:
        cb.aspect_ratio = "9:16"
    elif "1:1" in brief_lower or "square" in brief_lower:
        cb.aspect_ratio = "1:1"
    elif "2.35" in brief_lower or "cinema" in brief_lower or "widescreen" in brief_lower:
        cb.aspect_ratio = "2.35:1"
    elif "4:3" in brief_lower:
        cb.aspect_ratio = "4:3"
    elif "16:9" in brief_lower:
        cb.aspect_ratio = "16:9"

    # === Extract target duration ===
    dur_match = re.search(r"(\d+)\s*(?:minute|min|second|sec)", brief_lower)
    if dur_match:
        num = int(dur_match.group(1))
        if "minute" in dur_match.group(0) or "minute" in brief_lower[:dur_match.start() - 1:]:
            cb.target_duration = num * 60
        else:
            cb.target_duration = float(num)

    # === Extract pacing ===
    pacing_keywords = {
        "moderate": ["moderate", "steady", "consistent"],
        "energetic": ["energetic", "high energy", "fast-paced"],
        "slow": ["slow", "slow-paced", "leisurely"],
        "fast": ["fast", "quick", "rapid"],
    }
    for pacing_name, keywords in pacing_keywords.items():
        if any(k in brief_lower for k in keywords):
            cb.pacing = pacing_name
            break

    # === Extract emotional direction ===
    emotion_keywords = {
        "uplifting": ["uplifting", "inspiring", "hopeful"],
        "melancholic": ["melancholic", "sad", "somber"],
        "tense": ["tense", "suspense", "tense"],
        "exciting": ["exciting", "thrilling", "adrenaline"],
        "peaceful": ["peaceful", "calm", "serene"],
    }
    for emotion_name, keywords in emotion_keywords.items():
        if any(k in brief_lower for k in keywords):
            cb.emotional_direction = emotion_name
            break

    # === Extract music requirements ===
    music_keywords = {
        "emotional piano": ["emotional piano", "piano"],
        "folk": ["folk", "acoustic"],
        "upbeat": ["upbeat", "energetic music", "happy"],
        "ambient": ["ambient", "atmospheric music"],
        "beat_sync": ["beat sync", "rhythmic", "to the beat"],
        "orchestral": ["orchestral", "full orchestra"],
    }
    for music_name, keywords in music_keywords.items():
        if any(k in brief_lower for k in keywords):
            cb.music_requirements = music_name
            break

    # If user mentioned their own music, mark specific tracks as mandatory
    if "my music" in brief_lower or "my track" in brief_lower:
        cb.mandatory_fields.append("specific_music_tracks")

    # === Extract requested effects ===
    effect_keywords = {
        "vignette": ["vignette"],
        "light_leaks": ["light leak", "light leaks"],
        "lens_flares": ["lens flare", "lens flares"],
        "film_grain": ["film grain", "grain"],
        "slow_motion": ["slow motion", "slowmo"],
        "color_grade": ["color grade", "grading"],
    }
    for effect_name, keywords in effect_keywords.items():
        if any(k in brief_lower for k in keywords):
            cb.requested_effects.append(effect_name)

    # === Extract requested transitions ===
    transition_keywords = {
        "cross_dissolve": ["cross dissolve", "dissolve"],
        "fade_black": ["fade to black", "fade black", "fade black"],
        "cut": ["cut"],
        "whip_pan": ["whip pan", "quick pan"],
        "zoom_in": ["zoom in", "zoom"],
    }
    for transition_name, keywords in transition_keywords.items():
        if any(k in brief_lower for k in keywords):
            cb.requested_transitions.append(transition_name)

    # === Extract requested titles/graphics ===
    title_patterns = [
        r"title[^\w]([^.!?]*)",
        r"opening title[^.!?]*",
        r"lower third[^.!?]*",
        r"credits[^.!?]*",
    ]
    for pattern in title_patterns:
        m = re.search(pattern, brief, re.IGNORECASE)
        if m:
            cb.requested_titles.append(m.group(1).strip())
            break

    # If no specific titles but "title" mentioned, add placeholder
    if "title" in brief_lower and not cb.requested_titles:
        cb.requested_titles.append("opening title")

    # === Validate: check mandatory fields ===
    # project_type and subject should always have values
    if cb.project_type:
        cb.mandatory_fields.append("project_type")
    if cb.subject:
        cb.mandatory_fields.append("subject")
    if cb.story_core:
        cb.mandatory_fields.append("story_core")

    # Set validity
    cb.is_valid = bool(cb.project_type and cb.subject and cb.story_core)

    # Set validation errors if invalid
    if not cb.is_valid:
        cb.validation_errors = []
        if not cb.project_type:
            cb.validation_errors.append("Missing project type")
        if not cb.subject:
            cb.validation_errors.append("Missing subject/what the film is about")
        if not cb.story_core:
            cb.validation_errors.append("Missing core narrative/story goal")

    log.info("Creative brief interpreted: project_type=%s, subject=%s, story_core=%s, valid=%s",
             cb.project_type, cb.subject, cb.story_core, cb.is_valid)

    return cb


def interpret_creative_brief(brief: str, ask_clarification: bool = False) -> CreativeBrief:
    """Interpret a creative brief from the user.

    Args:
        brief: The user's creative instruction text.
        ask_clarification: Whether to ask for clarification on missing fields.

    Returns:
        CreativeBrief with all fields structured and classified.
    """
    cb = extract_creative_brief(brief)

    # If brief is invalid and clarification requested
    if not cb.is_valid and ask_clarification:
        missing = cb.validation_errors
        print("Missing required information in creative brief:")
        for error in missing:
            print(f"  - {error}")
        print()
        print("Please provide:")
        if "project type" in missing:
            print(f"  - Project type (e.g., travel film, documentary, music video):")
        if "subject" in missing:
            print(f"  - What the film is about:")
        if "core narrative" in missing:
            print(f"  - Core narrative/what the video should convey:")
        # In a real UI, we'd pause and wait for user input
        # For now, we continue with what we have

    # Classify mandatory vs optional fields
    # Fields the user explicitly provided are marked mandatory
    if cb.project_type and cb.project_type != ProjectType.TRAVEL_FILM.value:
        cb.mandatory_fields.append("project_type")
    if cb.subject:
        cb.mandatory_fields.append("subject")
    if cb.story_core:
        cb.mandatory_fields.append("story_core")

    return cb


# Example usage
if __name__ == "__main__":
    test_briefs = [
        "Create a cinematic travel film showing my journey through the mountains. Start mysteriously, slowly build the energy, use beautiful transitions, atmospheric effects, emotional music, cinematic colour grading and a powerful ending.",
        "Make a documentary about climate change effects on coastal communities. slow pacing, emotional, natural colour grading, ambient music.",
        "Music video for my song about summer love. fast pacing, whippy transitions, upbeat music, kinetic typography titles.",
    ]

    for brief in test_briefs:
        print("=" * 60)
        print(f"BRief: {brief[:80]}...")
        cb = interpret_creative_brief(brief)
        print(f"  project_type: {cb.project_type}")
        print(f"  subject: {cb.subject[:60] if cb.subject else 'N/A'}")
        print(f"  story_core: {cb.story_core[:60] if cb.story_core else 'N/A'}")
        print(f"  visual_style: {cb.visual_style}")
        print(f"  aspect_ratio: {cb.aspect_ratio}")
        print(f"  target_duration: {cb.target_duration}")
        print(f"  pacing: {cb.pacing}")
        print(f"  emotional_direction: {cb.emotional_direction}")
        print(f"  music_requirements: {cb.music_requirements}")
        print(f"  requested_effects: {cb.requested_effects}")
        print(f"  requested_transitions: {cb.requested_transitions}")
        print(f"  requested_titles: {cb.requested_titles}")
        print(f"  mandatory_fields: {cb.mandatory_fields}")
        print(f"  is_valid: {cb.is_valid}")
        print(f"  validation_errors: {cb.validation_errors}")
        print(f"  ai_suggestions: {cb.ai_suggestions}")
        print(f"  detected_gaps: {cb.detected_gaps}")