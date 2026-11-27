# SPRINT 13 — PHASE 2: DATA CONTRACTS

## Overview

This document defines all shared data structures (contracts) for the AI Director Intelligence Engine. Each contract is designed to be:

1. **Serializable** — JSON-compatible for persistence and transport
2. **Typed** — Python dataclasses with type hints
3. **Backward-compatible** — New fields have defaults; existing code not aware of new fields still works
4. **Evidence-aware** — Where appropriate, includes evidence/source fields
5. **Capability-aware** — References edition/capability status where relevant (Sprint 12 integration)

---

## 3A. Creative Brief Contract

```python
from __future__ import annotations
from dataclasses import dataclass, field
from typing import Any, Dict, List, Optional
from enum import Enum

class BriefMandatory(Enum):
    """Identifies which brief fields are mandatory (user-approved)."""
    YES = "mandatory"
    OPTIONAL = "optional"
    AI_SUGGESTED = "ai_suggested"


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
    
    to_dict(self) -> Dict[str, Any]:
        """Serialize to dict for JSON persistence."""
        return {k: v for k, v in self.__dict__.items() 
                if not k.startswith('_') and v is not None}
    
    @classmethod
    def from_dict(cls, data: Dict[str, Any]) -> CreativeBrief:
        """Deserialize from dict."""
        # Filter out unknown keys; use defaults for missing
        kwargs = {k: v for k, v in data.items() if k in cls.__dataclass_fields__}
        return cls(**kwargs)
```

---

## 3B. Asset Catalogue Contract

```python
from __future__ import annotations
from dataclasses import dataclass, field
from typing import Any, Dict, List, Optional
from pathlib import Path
from enum import Enum

class AssetType(Enum):
    VIDEO = "video"
    AUDIO = "audio"
    IMAGE = "image"

class AnalysisStatus(Enum):
    METADATA_ONLY = "metadata_only"
    SCENE_DETECTION = "scene_detection"
    CONTACT_SHEET = "contact_sheet"
    FULL_ANALYSIS = "full_analysis"

@dataclass
class AssetAnalysis:
    """Analysis result for a single asset — original media always untouched."""
    
    asset_id: str
    """Unique identifier (e.g., "asset_001")."""
    
    filename: str
    """Original filename as provided by user."""
    
    file_path: Path = field(repr=False)
    """Path reference — original file must remain untouched."""
    
    file_type: AssetType = AssetType.VIDEO
    """Video, audio, or image."""
    
    # === FFPROBE METADATA (always extracted, may be limited) ===
    duration: Optional[float] = None
    """Duration in seconds. None if FFprobe failed."""
    
    resolution: Optional[tuple[int, int]] = None
    """Width, height in pixels. None if not available."""
    
    fps: Optional[float] = None
    """Frames per second. None if not available."""
    
    codec: Optional[str] = None
    """Video codec string (e.g., "h264", "prores422"). None if not available."""
    
    audio_codec: Optional[str] = None
    """Audio codec. None if no audio or not analyzed."""
    
    audio_channels: Optional[int] = None
    """Number of audio channels. None if not available."""
    
    audio_sample_rate: Optional[int] = None
    """Hz. None if not available."""
    
    aspect_ratio: Optional[str] = None
    """Detected aspect ratio string. None if not available."""
    
    # === SCENE DETECTION ===
    scenes: List[Dict[str, Any]] = field(default_factory=list)
    """Scene boundaries as detected. Each entry: {"start": float, "end": float, "score": Optional[float]}."""
    
    scene_count: int = 0
    """Number of scenes detected."""
    
    # === KEY FRAMES / CONTACT SHEET ===
    contact_sheet_path: Optional[Path] = field(default=None, repr=False)
    """Path to generated contact sheet image. Generated during analysis."""
    
    key_frame_paths: List[Path] = field(default_factory=list)
    """Paths to extracted key frames. Generated during analysis."""
    
    # === AUDIO ANALYSIS ===
    has_speech: bool = False
    """Whether speech was detected in audio."""
    
    has_music: bool = False
    """Whether music was detected in audio."""
    
    speech_duration: Optional[float] = None
    """Seconds of detected speech. None if not analyzed."""
    
    music_duration: Optional[float] = None
    """Seconds of detected music. None if not analyzed."""
    
    total_silence_ratio: float = 0.0
    """Ratio of silence (0.0 to 1.0). Based on FFmpeg silence detection."""
    
    # === VISUAL CHARACTERISTICS ===
    visual_characteristics: Dict[str, Any] = field(default_factory=dict)
    """Heuristic observations (e.g., {"dominant_colors": [...], "is_indoor": True})."""
    
    # === MODEL-GENERATED ANALYSIS (when available) ===
    model_used: Optional[str] = None
    """Name of vision/model API used, if any. None if only heuristics."""
    
    model_analysis_available: bool = False
    """Whether a vision model was available and used. Critical transparency flag."""
    
    model_summary: Optional[str] = None
    """What the model observed. None if model not used. Explicitly documented."""
    
    # === STORY RELEVANCE ===
    story_relevance: List[str] = field(default_factory=list)
    """How this asset fits the story (user-provided or AI-inferred with explicit basis)."""
    
    suitability_notes: List[str] = field(default_factory=list)
    """Short notes on asset suitability for particular story segments."""
    
    # === QUALITY ASSESSMENT ===
    quality_assessment: Dict[str, Any] = field(default_factory=dict)
    """Technical quality: sharpness, exposure, stability heuristics."""
    
    # === CONFIDENCE ===
    analysis_confidence: float = 0.0
    """Overall confidence in this analysis (0.0 to 1.0)."""
    
    analysis_status: AnalysisStatus = AnalysisStatus.METADATA_ONLY
    """What level of analysis was achieved."""
    
    # === INTEGRITY ===
    file_integrity: Dict[str, Any] = field(default_factory=dict)
    """Checks: file_exists, size_matches, readable, FFprobe_success."""
    
    def get_effective_model_summary(self) -> Optional[str]:
        """Return model summary only if model analysis was actually used."""
        if self.model_analysis_available and self.model_used and self.model_summary:
            return self.model_summary
        return None

@dataclass
class AssetCatalogue:
    """Structured catalogue of all user-provided media."""
    
    assets: Dict[str, AssetAnalysis] = field(default_factory=dict)
    """Dictionary of asset_id → AssetAnalysis. Key is asset_id."""
    
    total_duration: Optional[float] = None
    """Sum of all valid asset durations, if computable."""
    
    common_resolution: Optional[tuple[int, int]] = None
    """Most common resolution across assets, if determinable."""
    
    common_fps: Optional[float] = None
    """Most common FPS across assets, if determinable."""
    
    analysis_complete: bool = False
    """Whether all assets have been through the full analysis pipeline."""
    
    def add_asset(self, analysis: AssetAnalysis) -> None:
        """Add an asset to the catalogue."""
        self.assets[analysis.asset_id] = analysis
        # Recompute aggregates
        valid_assets = [a for a in self.assets.values() if a.duration and a.duration > 0]
        if valid_assets:
            self.total_duration = sum(a.duration for a in valid_assets)
    
    def get_by_type(self, file_type: AssetType) -> List[AssetAnalysis]:
        """Get all assets of a particular type."""
        return [a for a in self.assets.values() if a.file_type == file_type]
    
    def get_valid(self) -> List[AssetAnalysis]:
        """Get all assets with valid duration > 0."""
        return [a for a in self.assets.values() if a.duration and a.duration > 0]
    
    def get_all_visual_summaries(self) -> Dict[str, str]:
        """Get model summaries for all assets that have model analysis."""
        result = {}
        for aid, a in self.assets.items():
            summary = a.get_effective_model_summary()
            if summary is not None:
                result[aid] = summary
        return result
    
    def to_dict(self) -> Dict[str, Any]:
        """Serialize to dict for JSON persistence."""
        result = {
            "assets": {},
            "total_duration": self.total_duration,
            "common_resolution": list(self.common_resolution) if self.common_resolution else None,
            "common_fps": self.common_fps,
            "analysis_complete": self.analysis_complete,
        }
        for aid, a in self.assets.items():
            result["assets"][aid] = {
                "asset_id": a.asset_id,
                "filename": a.filename,
                "file_type": a.file_type.value,
                "duration": a.duration,
                "resolution": list(a.resolution) if a.resolution else None,
                "fps": a.fps,
                "codec": a.codec,
                "audio_codec": a.audio_codec,
                "audio_channels": a.audio_channels,
                "audio_sample_rate": a.audio_sample_rate,
                "aspect_ratio": a.aspect_ratio,
                "scene_count": a.scene_count,
                "scenes": a.scenes,
                "contact_sheet_path": str(a.contact_sheet_path) if a.contact_sheet_path else None,
                "key_frame_paths": [str(p) for p in a.key_frame_paths],
                "has_speech": a.has_speech,
                "has_music": a.has_music,
                "speech_duration": a.speech_duration,
                "music_duration": a.music_duration,
                "total_silence_ratio": a.total_silence_ratio,
                "model_used": a.model_used,
                "model_analysis_available": a.model_analysis_available,
                "model_summary": a.model_summary,
                "story_relevance": a.story_relevance,
                "suitability_notes": a.suitability_notes,
                "quality_assessment": a.quality_assessment,
                "analysis_confidence": a.analysis_confidence,
                "analysis_status": a.analysis_status.value,
                "file_integrity": a.file_integrity,
            }
        return result
    
    @classmethod
    def from_dict(cls, data: Dict[str, Any]) -> AssetCatalogue:
        """Deserialize from dict."""
        catalogue = cls()
        assets_data = data.get("assets", {})
        for aid, adata in assets_data.items():
            # Reconstruct AssetAnalysis
            aa = AssetAnalysis(
                asset_id=aid,
                filename=adata.get("filename", aid),
                file_path=Path(adata.get("file_path", str(aid))),
                file_type=AssetType(adata.get("file_type", "video")),
                duration=adata.get("duration"),
                resolution=tuple(adata["resolution"]) if adata.get("resolution") else None,
                fps=adata.get("fps"),
                codec=adata.get("codec"),
                audio_codec=adata.get("audio_codec"),
                audio_channels=adata.get("audio_channels"),
                audio_sample_rate=adata.get("audio_sample_rate"),
                aspect_ratio=adata.get("aspect_ratio"),
                scenes=adata.get("scenes", []),
                scene_count=adata.get("scene_count", 0),
                contact_sheet_path=Path(adata["contact_sheet_path"]) if adata.get("contact_sheet_path") else None,
                key_frame_paths=[Path(p) for p in adata.get("key_frame_paths", [])],
                has_speech=adata.get("has_speech", False),
                has_music=adata.get("has_music", False),
                speech_duration=adata.get("speech_duration"),
                music_duration=adata.get("music_duration"),
                total_silence_ratio=adata.get("total_silence_ratio", 0.0),
                model_used=adata.get("model_used"),
                model_analysis_available=adata.get("model_analysis_available", False),
                model_summary=adata.get("model_summary"),
                story_relevance=adata.get("story_relevance", []),
                suitability_notes=adata.get("suitability_notes", []),
                quality_assessment=adata.get("quality_assessment", {}),
                analysis_confidence=adata.get("analysis_confidence", 0.0),
                analysis_status=AnalysisStatus(adata.get("analysis_status", "metadata_only")),
                file_integrity=adata.get("file_integrity", {}),
            )
            catalogue.assets[aid] = aa
        return catalogue
```

---

## 3C. Media Analysis Contract

```python
from __future__ import annotations
from dataclasses import dataclass, field
from typing import Any, Dict, List, Optional
from pathlib import Path

@dataclass
class MediaAnalysisResult:
    """Result of analyzing a single media file — always based on actual analysis, not just metadata."""
    
    asset_id: str
    filename: str
    
    # === FFPROBE METADATA ===
    metadata: Dict[str, Any] = field(default_factory=dict)
    """Raw FFprobe probe result (key-value pairs). Always present, may be limited."""
    
    # === SCENE DETECTION ===
    scene_boundaries: List[float] = field(default_factory=list)
    """Seconds into file where scenes change. Always computed when possible."""
    
    scene_count: int = 0
    """Number of scenes detected."""
    
    # === KEY FRAMES / CONTACT SHEET ===
    contact_sheet_path: Optional[Path] = field(default=None, repr=False)
    """Path to contact sheet generated during analysis."""
    
    key_frame_paths: List[Path] = field(default_factory=list)
    """Paths to extracted key frames."""
    
    # === AUDIO ANALYSIS ===
    has_speech: bool = False
    """Whether speech was detected."""
    
    has_music: bool = False
    """Whether music was detected."""
    
    speech_duration: Optional[float] = None
    """Seconds of detected speech."""
    
    music_duration: Optional[float] = None
    """Seconds of detected music."""
    
    total_silence_ratio: float = 0.0
    """Ratio of silence based on FFmpeg silence detection."""
    
    # === VISUAL ANALYSIS (when model available) ===
    visual_model: Optional[str] = None
    """Model name used, if any."""
    
    model_analysis_available: bool = False
    """CRITICAL: Was a vision model available and used? Must be False if only heuristics."""
    
    model_summary: Optional[str] = None
    """What model observed. None if model not used. Explicitly documented."""
    
    # === HEURISTIC INFO (always available) ===
    heuristic_info: Dict[str, Any] = field(default_factory=dict)
    """Heuristic observations from metadata + FFmpeg analysis."""
    
    # === QUALITY ===
    quality: Dict[str, Any] = field(default_factory=dict)
    """Technical quality assessment."""
    
    # === INTEGRITY ===
    file_integrity: Dict[str, Any] = field(default_factory=dict)
    """File existence, size, readability checks."""
    
    def effective_model_summary(self) -> Optional[str]:
        """Return model summary only if model analysis was actually used."""
        if self.model_analysis_available and self.visual_model and self.model_summary:
            return self.model_summary
        return None
```

---

## 3D. Story Structure Contract

```python
from __future__ import annotations
from dataclasses import dataclass, field
from typing import Any, Dict, List, Optional
from enum import Enum

class StorySegmentRole(Enum):
    OPENING = "opening"
    CONTEXT = "context"
    DEVELOPMENT = "development"
    HIGHLIGHTS = "highlights"
    CLIMAX = "climax"
    RESOLUTION = "resolution"
    ENDING = "ending"


@dataclass
class StorySegment:
    """A segment of the story structure with asset mappings."""
    
    segment_id: str
    """Unique segment identifier (e.g., "segment_001")."""
    
    role: StorySegmentRole
    """The segment's function in the narrative."""
    
    title: Optional[str] = None
    """Human-readable segment title."""
    
    description: Optional[str] = None
    """What this segment should contain narratively."""
    
    desired_duration: Optional[float] = None
    """Requested duration in seconds."""
    
    emotional_goal: Optional[str] = None
    """Intended emotional impact (e.g., "curiosity", "awe", "sadness", "tension")."""
    
    required_visual_elements: List[str] = field(default_factory=list)
    """Visual elements needed (e.g., "establishing_shot", "wide_of_landscape")."""
    
    required_audio_elements: List[str] = field(default_factory=list)
    """Audio elements needed (e.g., "music_sting", "ambience_river")."""
    
    matched_assets: List[str] = field(default_factory=list)
    """asset_ids from AssetCatalogue that match this segment."""
    
    asset_gaps: List[str] = field(default_factory=list)
    """What assets are needed but not available in the catalogue."""
    
    flexibility: str = "medium"
    """How flexible is this segment? "low" = must have specific footage, 
    "medium" = similar footage OK, "high" = can be generated/or substituted."""
    
    creative_notes: List[str] = field(default_factory=list)
    """AI or user notes on this segment."""


@dataclass
class StoryStructure:
    """Complete story structure derived from brief + media."""
    
    story_id: str
    """Unique story identifier."""
    
    project_type: str
    """e.g., "travel_film", "documentary", "music_video"."""
    
    segments: List[StorySegment]
    """Ordered list of story segments."""
    
    narrative_flow: str = ""
    """Description of how the story progresses from opening to ending."""
    
    emotional_arc: Optional[str] = None
    """Overall emotional progression (e.g., "quiet-tension-release", 
    "build-resolution", "meandering-discovery")."""
    
    total_planned_duration: float = 0.0
    """Sum of all segment desired durations."""
    
    footage_gaps: List[str] = field(default_factory=list)
    """Asset IDs that are needed but not available in the AssetCatalogue."""
    
    creation_notes: List[str] = field(default_factory=list)
    """Notes on story development decisions."""
    
    def duration_coverage(self) -> float:
        """Ratio of planned duration to total available footage duration."""
        if self.total_planned_duration == 0:
            return 0.0
        available = sum(
            a.duration for a in ...  # Would need AssetCatalogue reference
        )
        # Simplified: return ratio of what's planned vs what's available
        return min(1.0, self.total_planned_duration / 180.0)  # Assume ~3min baseline
```

---

## 3E. Shot Selection Contract

```python
from __future__ import annotations
from dataclasses import dataclass, field
from typing import Any, Dict, List, Optional
from enum import Enum

class ShotType(Establishing = "establishing"
    WIDE = "wide"
    MEDIUM = "medium"
    CLOSE = "close"
    DETAIL = "detail"
    MOVING = "moving"
    STATIC = "static"
    ENVIRONMENTAL = "environmental"


@dataclass
class ShotPlan:
    """A planned shot with all editing and treatment information."""
    
    shot_id: str
    """Unique shot identifier (e.g., "shot_001")."""
    
    story_segment: str
    """Which story segment this shot serves (segment_id)."""
    
    source_asset: str
    """asset_id from AssetCatalogue providing this footage."""
    
    shot_type: ShotType
    """Type of shot (establishing, wide, close-up, etc.)."""
    
    source_in: float = 0.0
    """Second offset into the source asset where the shot starts."""
    
    source_out: float = 0.0
    """Second offset into the source asset where the shot ends."""
    
    timeline_start: float = 0.0
    """Second offset into the timeline where this shot placed."""
    
    duration: float = 0.0
    """Duration of this shot on timeline (source_out - source_in, adjusted for timeline)."""
    
    # === VISUAL TREATMENT ===
    visual_treatment: Dict[str, Any] = field(default_factory=dict)
    """Per-shot colour grade specs, overlays, etc."""
    
    colour_grade: Optional[Dict[str, Any]] = None
    """Reference to visual style grade parameters."""
    
    # === TRANSITIONS ===
    transition_in: Optional[str] = None
    """Transition type at start (e.g., "fade", "match_cut", "cross_dissolve")."""
    
    transition_out: Optional[str] = None
    """Transition type at end (e.g., "fade", "match_cut", "cross_dissolve")."""
    
    transition_duration: float = 0.0
    """Duration of transitions in seconds."""
    
    # === CINEMATIC TECHNIQUES ===
    speed_ramp: Optional[Dict[str, Any]] = field(default_factory=dict)
    """{"start_speed": float, "end_speed": float} or {"pattern": "ramps".}"""
    
    slow_motion: bool = False
    """Whether this shot should be in slow motion."""
    
    camera_movement: Optional[str] = None
    """Described movement (e.g., "pan", "tilt_dolly", "handheld")."""
    
    # === REASONING ===
    creative_reason: str = ""
    """Why this shot was selected for this segment (supports revision traceability)."""
    
    suitability: str = "good"
    """"good", "acceptable", "poor" — how well this source fits the intent."""
    
    # === VALIDATION ===
    source_valid: bool = True
    """Whether the source asset can actually provide this shot (boundaries checked)."""
    
    boundary_warnings: List[str] = field(default_factory=list)
    """e.g., ["source_out exceeds asset duration", "very short source clip"]]
    
    # === COMPATIBILITY ===
    resolve_edition: str = "UNKNOWN"
    """FREE/STUDIO/UNKNOWN from Sprint 12 — affects what techniques are feasible."""
    
    capability_status: Dict[str, bool] = field(default_factory=dict)
    """Key capability checks (e.g., {"fusion_available": False, "gpu_accel": True})."""
```

---

## 3F. Cinematic Direction Contract

```python
from __future__ import annotations
from dataclasses import dataclass, field
from typing import Any, Dict, List, Optional
from enum import Enum

class CinematicStyle(Enum):
    CINEMATIC_TRAVEL = "cinematic_travel"
    DOCUMENTARY = "documentary"
    HOLLYWOOD = "hollywood"
    DARK_CINEMATIC = "dark_cinematic"
    LUXURY_COMMERCIAL = "luxury_commercial"
    ADVENTURE = "adventure"
    EMOTIONAL = "emotional"
    NATURE_DOC = "nature_documentary"
    MUSIC_VIDEO = "music_video"
    VINTAGE_FILM = "vintage_film"
    MODERN_COMMERCIAL = "modern_commercial"
    ATMOSPHERIC = "atmospheric"


@dataclass
class CinematicDirection:
    """Complete cinematic direction plan."""
    
    direction_id: str
    """Unique direction identifier."""
    
    style: CinematicStyle
    """Selected cinematic style."""
    
    story_structure: StoryStructure
    """The story structure this direction serves."""
    
    # === SHOT PLANNING ===
    shot_plan: List[ShotPlan] = field(default_factory=list)
    """All planned shots in narrative order."""
    
    total_shots: int = 0
    """Total number of shots planned."""
    
    # === TRANSITION PLAN ===
    transition_plan: List[Dict[str, Any]] = field(default_factory=list)
    """Transition specifications between consecutive shots."""
    
    transition_style: str = "motivated"
    """"motivated", "standard", "creative" — basis for transition choices."""
    
    # === VISUAL STYLE REFERENCES ===
    colour_palette: Optional[Dict[str, Any]] = None
    """Overall colour palette specification."""
    
    mood_reinforcement: Dict[str, Any] = field(default_factory=dict)
    """How each segment's mood is reinforced visually."""
    
    # === COMPATIBILITY ===
    resolve_edition: str = "UNKNOWN"
    """FREE/STUDIO/UNKNOWN from Sprint 12 edition detection."""
    
    capability_status: Dict[str, bool] = field(default_factory=dict)
    """Feature availability: fusion, fairlight, gpu_acceleration, etc."""
    
    # === VALIDATION ===
    validation_errors: List[str] = field(default_factory=list)
    """Errors found during direction planning."""
    
    flexibility_notes: List[str] = field(default_factory=list)
    """Notes on where flexibility exists in the direction plan."""


@dataclass
class VisualStyleSpec:
    """Per-scene visual style specification."""
    
    scene_id: str
    """Identifier of the scene (typically timeline segment id)."""
    
    colour_grade: Optional[Dict[str, Any]] = None
    """Colour grading parameters (lifts, gammas, gains, offsets)."""
    
    contrast: Optional[float] = None
    """Contrast adjustment (-1.0 to 1.0)."""
    
    saturation: Optional[float] = None
    """Saturation adjustment (-1.0 to 1.0)."""
    
    highlights: Optional[float] = None
    """Highlight treatment (-1.0 to 1.0)."""
    
    shadows: Optional[float] = None
    """Shadow treatment (-1.0 to 1.0)."""
    
    white_balance: Optional[tuple[float, float]] = None
    """White balance temperature and tint."""
    
    film_grain: Optional[float] = None
    """Strength 0.0 to 1.0. None if not applied."""
    
    vignette: Optional[float] = None
    """Vignette strength 0.0 to 1.0. None if not applied."""
    
    glow: Optional[float] = None
    """Glow strength 0.0 to 1.0. None if not applied."""
    
    typography: Optional[Dict[str, Any]] = None
    """Title card and lower-third text specifications."""
    
    transition_treatment: Optional[Dict[str, Any]] = None
    """How transitions are visually treated."""
```
---

## 3G. Effects Plan Contract

```python
from __future__ import annotations
from dataclasses import dataclass, field
from typing import Any, Dict, List, Optional
from enum import Enum

class EffectStatus(Enum):
    AVAILABLE = "available"
    UNAVAILABLE = "unavailable"
    FALLBACK_APPLIED = "fallback_applied"
    REQUIRES_APPROVAL = "requires_approval"


@dataclass
class EffectSpec:
    """A single effect specification for a timeline segment."""
    
    effect_id: str
    """Unique effect identifier (e.g., "effect_001")."""
    
    segment_id: str
    """Which timeline segment this applies to."""
    
    effect_type: str
    """Type of effect (e.g., "film_grain", "glow", "lens_distortion", 
    "light_leaks", "motion_blur", "lens_flares", "depth_of_field", 
    "tracking", "stabilization", "particles", "animated_mask", 
    "motion_graphics", "title_animation", "cinematic_overlay")."""
    
    status: EffectStatus
    """Availability status — AVAILABLE/UNAVAILABLE/FALLBACK_APPLIED/REQUIRES_APPROVAL."""
    
    rationale: str
    """Why this effect was chosen (supports revision traceability)."""
    
    alternative: Optional[str] = None
    """Suggested fallback if status != AVAILABLE."""
    
    resolve_node_path: Optional[str] = None
    """If Resolve-specific effect node path (planning only, not executed)."""
    
    comfyui_prompt_id: Optional[str] = None
    """If ComfyUI effect was planned. None if not applicable."""
    
    confidence: float = 0.0
    """Confidence 0.0 to 1.0 in this effect improving the result."""
    
    user_approval_required: bool = False
    """Whether user must approve applying this effect."""


@dataclass
class EffectsPlan:
    """Complete effects plan for the production."""
    
    plan_id: str
    """Unique effects plan identifier."""
    
    edition: str = "UNKNOWN"
    """FREE/STUDIO/UNKNOWN from Sprint 12 edition detection — critical for capability awareness."""
    
    effects: List[EffectSpec] = field(default_factory=list)
    """All planned effects in narrative order."""
    
    total_effects: int = 0
    """Total count of effect specifications."""
    
    available_count: int = 0
    """How many effects are AVAILABLE."""
    
    unavailable_count: int = 0
    """How many effects are UNAVAILABLE (not user-overridable without approval)."""
    
    fallback_applied: bool = False
    """Whether any fallback was applied per user approval."""
    
    approval_required: bool = False
    """Whether any effect requires explicit user approval."""
    
    # === VALIDATION ===
    validation_errors: List[str] = field(default_factory=list)
    
    # === CAPABILITY TRACKING ===
    capability_checks: Dict[str, bool] = field(default_factory=dict)
    """Per-effect capability verification results."""
```
---

## 3H. Sound Design Plan Contract

```python
from __future__ import annotations
from dataclasses import dataclass, field
from typing import Any, Dict, List, Optional
from pathlib import Path

@dataclass
class AudioElement:
    """A single audio element for a timeline segment."""
    
    element_id: str
    """Unique audio element identifier."""
    
    segment_id: str
    """Which timeline segment this belongs to."""
    
    type: str
    """"music", "ambience", "effect", "dialogue", "fade", "duck"."""
    
    source: Optional[str] = None
    """asset_id if from user's catalogue, or "user_selected" if user-supplied track."""
    
    file_path: Optional[Path] = field(default=None, repr=False)
    """Path reference — original file must remain untouched."""
    
    # === TIMING ===
    start_time: float = 0.0
    """Seconds into segment when this element starts."""
    
    end_time: float = 0.0
    """Seconds into segment when this element ends (0 = until segment ends)."""
    
    fade_in: float = 0.0
    """Cross-fade-in duration in seconds."""
    
    fade_out: float = 0.0
    """Cross-fade-out duration in seconds."""
    
    # === PROPERTIES ===
    volume: float = 1.0
    """0.0 to 1.0 volume scale."""
    
    duck_target: Optional[str] = None
    """What this gets ducked against (e.g., "music_ambience")."""
    
    # === USER NOTES ===
    user_selected: bool = False
    """True if user supplied this track — never silently replaced."""
    
    licensing_note: Optional[str] = None
    """Notes on audio licensing or usage rights."""


@dataclass
class SoundDesignPlan:
    """Complete sound design for the production."""
    
    plan_id: str
    """Unique sound design plan identifier."""
    
    # === MUSIC HANDLING (CRITICAL) ===
    music_track: Optional[str] = None
    """asset_id or "user_selected" — the music track for the production."""
    
    music_user_supplied: bool = False
    """True if user provided the music track — never silently replaced."""
    
    music_can_replace: bool = False
    """ALWAYS False. Never silently replace user-selected music. 
    Only change with explicit user approval after preview."""
    
    # === AUDIO ELEMENTS ===
    elements: List[AudioElement] = field(default_factory=list)
    """All audio elements in timeline order."""
    
    # === VALIDATION ===
    validation_errors: List[str] = field(default_factory=list)
    
    # === LICENSING ===
    licensing_issues: List[str] = field(default_factory=list)
    """Any licensing or rights concerns identified."""
    
    # === AUDIO SYNC ===
    sync_notes: List[str] = field(default_factory=list)
    """Notes on audio synchronization with visuals."""
```
---

## 3I. Timeline Segment Contract

```python
from __future__ import annotations
from dataclasses import dataclass, field
from typing import Any, Dict, List, Optional
from enum import Enum

class TimelineSegmentRole(Enum):
    OPENING = "opening"
    TRANSITION = "transition"
    MAIN_CONTENT = "main_content"
    CLIMAX = "climax"
    RESOLUTION = "resolution"


@dataclass
class TimelineSegment:
    """A single segment in the executable timeline — compatible with director_sprint11.py executors."""
    
    segment_id: str
    """Unique segment identifier."""
    
    story_role: TimelineSegmentRole
    """The segment's role in the story."""
    
    source_asset: str
    """asset_id from AssetCatalogue."""
    
    source_start: float = 0.0
    """Second offset into source asset where segment starts."""
    
    source_end: float = 0.0
    """Second offset into source asset where segment ends."""
    
    timeline_start: float = 0.0
    """Second offset into the overall timeline."""
    
    duration: float = 0.0
    """Duration in seconds (source_end - source_start, adjusted if needed)."""
    
    # === EDITING STYLE ===
    editing_style: str = "standard"
    """"standard", "slow_cinematic", "fast_paced", "match_cut_driven"."""
    
    # === TRANSITIONS ===
    transition_in: Optional[str] = None
    """Transition type at start (e.g., "fade", "match_cut", "cross_dissolve")."""
    
    transition_out: Optional[str] = None
    """Transition type at end (e.g., "fade", "match_cut", "cross_dissolve")."""
    
    transition_duration: float = 0.0
    """Duration of transitions in seconds. Account for overlap."""
    
    # === TREATMENT REFERENCES (pointers to other contracts) ===
    visual_treatment_ref: Optional[str] = None
    """Refers to a visual_style key or spec identifier."""
    
    audio_treatment_ref: Optional[str] = None
    """Refers to a sound_design plan element identifier."""
    
    effects_ref: Optional[str] = None
    """Refers to an effects_plan effect identifier."""
    
    # === SOURCE LIMITED REPORTING (Sprint 11 PRESERVED) ===
    duration_status: str = "FULL"
    """"FULL" = target duration achievable with available footage, 
    "SOURCE_LIMITED" = footage insufficient, target not achievable."""
    
    duration_note: Optional[str] = None
    """Why duration is limited and by how much (e.g., 
    "only 45s available footage for 60s target")."""
    
    # === VALIDATION ===
    source_valid: bool = True
    """Whether the source boundaries are valid (source_start < source_end <= asset duration)."""
    
    boundary_warnings: List[str] = field(default_factory=list)
    """e.g., ["source_clip_very_short", "transition may exceed clip duration"]]
    
    # === CREATIVE REASON ===
    creative_reason: str = ""
    """Why this segment exists in the story (supports revision traceability)."""
```
---

## 3J. Creative Evaluation Contract

```python
from __future__ import annotations
from dataclasses import dataclass, field
from typing import Any, Dict, List, Optional
from enum import Enum

class CheckStatus(Enum):
    PASS = "PASS"
    WARNING = "WARNING"
    FAIL = "FAIL"
    NOT_APPLICABLE = "NOT_APPLICABLE"


@dataclass
class CheckResult:
    """Result of a single quality check with evidence."""
    
    check_id: str
    """Unique check identifier (e.g., "resolution_1920x1080")."""
    
    category: str
    """Category: "resolution", "frame_rate", "codec", "duration", 
    "audio_codec", "audio_channels", "audio_sample_rate", 
    "pacing", "transitions", "visual_continuity", "audio_sync", 
    "aspect_ratio", "black_frames", "frozen_frames"."""
    
    status: CheckStatus
    """PASS / WARNING / FAIL / NOT_APPLICABLE."""
    
    severity: str
    """"info", "warning", "error" — severity of the finding."""
    
    message: str
    """Human-readable description of the check result."""
    
    evidence: Dict[str, Any] = field(default_factory=dict)
    """Supporting evidence (probe results, frame captures, etc.)."""
    
    checked_segment: Optional[str] = None
    """Which timeline segment this check applies to, if relevant."""


@dataclass
class CreativeEvaluation:
    """Complete creative quality evaluation with evidence-based assessments."""
    
    evaluation_id: str
    """Unique evaluation identifier."""
    
    overall_status: str = ""
    """Description of overall status (not a numeric score). 
    e.g., "technically_sound_but_pacing_slow"."""
    
    # === CHECK RESULTS ===
    checks: List[CheckResult] = field(default_factory=list)
    """All individual quality check results."""
    
    # === CATEGORY SUMMARIES ===
    story_coherence: Optional[Dict[str, Any]] = None
    """Narrative coherence assessment. Not a score — descriptive."""
    
    footage_suitability: Optional[Dict[str, Any]] = None
    """Source suitability assessment. Descriptive, not scored."""
    
    cinematography: Optional[Dict[str, Any]] = None
    """Shot selection and composition assessment. Descriptive."""
    
    pacing: Optional[Dict[str, Any]] = None
    """Editing rhythm assessment. Descriptive."""
    
    visual_style: Optional[Dict[str, Any]] = None
    """Colour and consistency assessment. Descriptive."""
    
    transitions: Optional[Dict[str, Any]] = None
    """Transition continuity and relevance assessment. Descriptive."""
    
    graphics: Optional[Dict[str, Any]] = None
    """Typography and placement assessment. Descriptive."""
    
    audio: Optional[Dict[str, Any]] = None
    """Sound quality and synchronization assessment. Descriptive."""
    
    emotion: Optional[Dict[str, Any]] = None
    """Intended emotional progression assessment. Descriptive."""
    
    technical_quality: Optional[Dict[str, Any]] = None
    """Export and playback integrity assessment. Descriptive."""
    
    # === RECOMMENDATIONS ===
    recommendations: List[str] = field(default_factory=list)
    """Specific, actionable recommendations for improvement."""
    
    segment_focus: List[str] = field(default_factory=list)
    """Which timeline segments need the most attention."""
    
    # === MODEL vs AUTOMATED ===
    model_assessments: Dict[str, str] = field(default_factory=dict)
    """{"model_name": "summary"} — what model-generated assessments were made."""
    
    automated_checks: Dict[str, CheckResult] = field(default_factory=dict)
    """{"check_id": CheckResult} — all automated (FFprobe/FFmpeg) check results."""
    
    # === VERSION AND PROVENANCE ===
    evaluated_against_version: str = ""
    """Which version of what was evaluated (e.g., "production_plan_v1")."""
    
    evaluation_notes: List[str] = field(default_factory=list)
    """Free-text notes on the evaluation process."""
```
---

## 3K. Production Plan Contract

```python
from __future__ import annotations
from dataclasses import dataclass, field
from typing import Any, Dict, List, Optional
from datetime import datetime

@dataclass
class ProductionPlan:
    """Complete production plan integrating all Sprint 13 intelligence."""
    
    plan_id: str
    """Unique production plan identifier."""
    
    creative_brief: CreativeBrief
    """The user's creative brief with mandatory/optional identification."""
    
    asset_catalogue: AssetCatalogue
    """All user-provided media analyzed and catalogued."""
    
    story_structure: StoryStructure
    """The developed story structure with segment mappings."""
    
    cinematic_direction: CinematicDirection
    """The cinematic direction plan (shot selection, style, transitions)."""
    
    timeline_plan: List[TimelineSegment]
    """The executable timeline segments compatible with director_sprint11.py."""
    
    effects_plan: EffectsPlan
    """The effects plan with capability-aware availability."""
    
    sound_design_plan: SoundDesignPlan
    """The sound design plan with music handling guarantees."""
    
    # === EDITION AND CAPABILITIES ===
    resolve_edition: str = "UNKNOWN"
    """FREE/STUDIO/UNKNOWN from Sprint 12 — drives capability-aware decisions."""
    
    capability_registry: Dict[str, bool] = field(default_factory=dict)
    """Key capability checks resolved at plan generation time."""
    
    # === STATUS ===
    status: str = "pending_approval"
    """"pending_approval", "approved", "rejected", "revising"."""
    
    version: str = ""
    """Plan version for tracking through revision cycles."""
    
    # === GENERATION PROVENANCE ===
    generated_by: str = ""
    """e.g., "AI_Director_Sprint13" — what generated this plan."""
    
    generation_timestamp: str = ""
    """ISO timestamp when plan was generated."""
    
    # === EVIDENCE TRAILS ===
    generation_log: List[str] = field(default_factory=list)
    """What was generated and when. Each entry: "YYYY-MM-DD HH:MM:SS - <description>".]
    
    approval_history: List[Dict[str, Any]] = field(default_factory=list)
    """Who approved what and when. Each entry: 
    {"stage": "export", "approved_by": "user", "timestamp": "ISO", "notes": "..."}."""
    
    # === SOURCE LIMITED (Sprint 11 PRESERVED) ===
    total_target_duration: float = 0.0
    """User-requested or profile-default target duration."""
    
    actual_footage_duration: float = 0.0
    """Total duration of all valid assets in the catalogue."""
    
    duration_status: str = "FULL"
    """"FULL" = target achievable, "SOURCE_LIMITED" = footage insufficient."""
    
    duration_note: Optional[str] = None
    """Human-readable note on duration status (e.g., 
    "only 45s available footage for 60s target")."""
    
    # === VALIDATION ===
    validation_errors: List[str] = field(default_factory=list)
    """Why the plan may not execute successfully."""
    
    warnings: List[str] = field(default_factory=list)
    """Non-critical warnings the user should be aware of."""
    
    # === METHOD PROVENANCE ===
    generated_by: str = "AI_Director_Sprint13"
    """What system generated this plan."""
    
    generation_timestamp: str = ""
    """ISO 8601 timestamp."""
    
    def to_dict(self) -> Dict[str, Any]:
        """Serialize for JSON persistence."""
        return {
            "plan_id": self.plan_id,
            "creative_brief": self.creative_brief.to_dict() if hasattr(self.creative_brief, 'to_dict') else vars(self.creative_brief),
            "asset_catalogue": self.asset_catalogue.to_dict() if hasattr(self.asset_catalogue, 'to_dict') else vars(self.asset_catalogue),
            "story_structure": {
                "story_id": self.story_structure.story_id,
                "project_type": self.story_structure.project_type,
                "segments": [
                    {
                        "segment_id": s.segment_id,
                        "role": s.role.value,
                        "title": s.title,
                        "description": s.description,
                        "desired_duration": s.desired_duration,
                        "emotional_goal": s.emotional_goal,
                        "matched_assets": s.matched_assets,
                        "asset_gaps": s.asset_gaps,
                        "flexibility": s.flexibility,
                    }
                    for s in self.story_structure.segments
                ],
            },
            "cinematic_direction": {
                "direction_id": self.cinematic_direction.direction_id,
                "style": self.cinematic_direction.style.value if hasattr(self.cinematic_direction.style, 'value') else self.cinematic_direction.style,
                "total_shots": self.cinematic_direction.total_shots,
                "validation_errors": self.cinematic_direction.validation_errors,
            },
            "timeline_plan": [
                {
                    "segment_id": s.segment_id,
                    "story_role": s.story_role.value if hasattr(s.story_role, 'value') else s.story_role,
                    "source_asset": s.source_asset,
                    "source_start": s.source_start,
                    "source_end": s.source_end,
                    "timeline_start": s.timeline_start,
                    "duration": s.duration,
                    "editing_style": s.editing_style,
                    "duration_status": s.duration_status,
                    "duration_note": s.duration_note,
                    "source_valid": s.source_valid,
                }
                for s in self.timeline_plan
            ],
            "effects_plan": {
                "plan_id": self.effects_plan.plan_id,
                "edition": self.effects_plan.edition,
                "available_count": self.effects_plan.available_count,
                "unavailable_count": self.effects_plan.unavailable_count,
                "fallback_applied": self.effects_plan.fallback_applied,
            },
            "sound_design_plan": {
                "plan_id": self.sound_design_plan.plan_id,
                "music_user_supplied": self.sound_design_plan.music_user_supplied,
                "music_can_replace": self.sound_design_plan.music_can_replace,
                "elements_count": len(self.sound_design_plan.elements),
            },
            "status": self.status,
            "version": self.version,
            "generated_by": self.generated_by,
            "generation_timestamp": self.generation_timestamp,
            "duration_status": self.duration_status,
            "duration_note": self.duration_note,
        }
    
    @classmethod
    def from_dict(cls, data: Dict[str, Any]) -> ProductionPlan:
        """Deserialize from dict — the primary persistence/reload path."""
        # Creative brief
        brief = CreativeBrief.from_dict(data.get("creative_brief", {}))
        
        # Asset catalogue
        catalogue = AssetCatalogue.from_dict(data.get("asset_catalogue", {}))
        
        # Story structure
        segments_data = data.get("story_structure", {}).get("segments", [])
        segments = []
        for sd in segments_data:
            s = StorySegment(
                segment_id=sd["segment_id"],
                role=StorySegmentRole(sd["role"]),
                title=sd.get("title"),
                description=sd.get("description"),
                desired_duration=sd.get("desired_duration"),
                emotional_goal=sd.get("emotional_goal"),
                matched_assets=sd.get("matched_assets", []),
                asset_gaps=sd.get("asset_gaps", []),
                flexibility=sd.get("flexibility", "medium"),
            )
            segments.append(s)
        
        story_structure = StoryStructure(
            story_id=data.get("story_structure", {}).get("story_id", "story_001"),
            project_type=data.get("story_structure", {}).get("project_type", "travel_film"),
            segments=segments,
            narrative_flow=data.get("story_structure", {}).get("narrative_flow", ""),
            emotional_arc=data.get("story_structure", {}).get("emotional_arc"),
            total_planned_duration=data.get("story_structure", {}).get("total_planned_duration", 0.0),
            footage_gaps=data.get("story_structure", {}).get("footage_gaps", []),
        )
        
        # Cinematic direction
        style_val = data.get("cinematic_direction", {}).get("style", "cinematic_travel")
        try:
            style = CinematicStyle(style_val)
        except ValueError:
            style = CinematicStyle.CINEMATIC_TRAVEL
        
        shot_plan_data = data.get("cinematic_direction", {}).get("shot_plan", [])
        shot_plan = []
        for spd in shot_plan_data:
            # Parse shot type
            try:
                shot_type = ShotType(spd.get("shot_type", "wide"))
            except ValueError:
                shot_type = ShotType.WIDE
            
            sp = ShotPlan(
                shot_id=spd.get("shot_id", "shot_001"),
                story_segment=spd.get("story_segment", ""),
                source_asset=spd.get("source_asset", ""),
                shot_type=shot_type,
                source_in=spd.get("source_in", 0.0),
                source_out=spd.get("source_out", 0.0),
                timeline_start=spd.get("timeline_start", 0.0),
                duration=spd.get("duration", 0.0),
                visual_treatment=spd.get("visual_treatment", {}),
                colour_grade=spd.get("colour_grade"),
                transition_in=spd.get("transition_in"),
                transition_out=spd.get("transition_out"),
                transition_duration=spd.get("transition_duration", 0.0),
                speed_ramp=spd.get("speed_ramp"),
                slow_motion=spd.get("slow_motion", False),
                camera_movement=spd.get("camera_movement"),
                creative_reason=spd.get("creative_reason", ""),
                suitability=spd.get("suitability", "good"),
                source_valid=spd.get("source_valid", True),
                boundary_warnings=spd.get("boundary_warnings", []),
                resolve_edition=spd.get("resolve_edition", "UNKNOWN"),
                capability_status=spd.get("capability_status", {}),
            )
            shot_plan.append(sp)
        
        cinematic_direction = CinematicDirection(
            direction_id=data.get("cinematic_direction", {}).get("direction_id", "dir_001"),
            style=style,
            story_structure=story_structure,
            shot_plan=shot_plan,
            total_shots=len(shot_plan),
            transition_plan=data.get("cinematic_direction", {}).get("transition_plan", []),
            transition_style=data.get("cinematic_direction", {}).get("transition_style", "motivated"),
            colour_palette=data.get("cinematic_direction", {}).get("colour_palette"),
            mood_reinforcement=data.get("cinematic_direction", {}).get("mood_reinforcement", {}),
            resolve_edition=data.get("cinematic_direction", {}).get("resolve_edition", "UNKNOWN"),
            capability_status=data.get("cinematic_direction", {}).get("capability_status", {}),
            validation_errors=data.get("cinematic_direction", {}).get("validation_errors", []),
            flexibility_notes=data.get("cinematic_direction", {}).get("flexibility_notes", []),
        )
        
        # Timeline plan
        timeline_data = data.get("timeline_plan", [])
        timeline_plan = []
        for td in timeline_data:
            try:
                t_role = TimelineSegmentRole(td.get("story_role", "opening"))
            except ValueError:
                t_role = TimelineSegmentRole.OPENING
            
            ts = TimelineSegment(
                segment_id=td["segment_id"],
                story_role=t_role,
                source_asset=td["source_asset"],
                source_start=td.get("source_start", 0.0),
                source_end=td.get("source_end", 0.0),
                timeline_start=td.get("timeline_start", 0.0),
                duration=td.get("duration", 0.0),
                editing_style=td.get("editing_style", "standard"),
                transition_in=td.get("transition_in"),
                transition_out=td.get("transition_out"),
                transition_duration=td.get("transition_duration", 0.0),
                visual_treatment_ref=td.get("visual_treatment_ref"),
                audio_treatment_ref=td.get("audio_treatment_ref"),
                effects_ref=td.get("effects_ref"),
                duration_status=td.get("duration_status", "FULL"),
                duration_note=td.get("duration_note"),
                source_valid=td.get("source_valid", True),
                boundary_warnings=td.get("boundary_warnings", []),
                creative_reason=td.get("creative_reason", ""),
            )
            timeline_plan.append(ts)
        
        # Effects plan
        effects_edition = data.get("effects_plan", {}).get("edition", "UNKNOWN")
        available_count = data.get("effects_plan", {}).get("available_count", 0)
        unavailable_count = data.get("effects_plan", {}).get("unavailable_count", 0)
        fallback_applied = data.get("effects_plan", {}).get("fallback_applied", False)
        
        effects_plan = EffectsPlan(
            plan_id=data.get("effects_plan", {}).get("plan_id", "effects_001"),
            edition=effects_edition,
            available_count=available_count,
            unavailable_count=unavailable_count,
            fallback_applied=fallback_applied,
            approval_required=data.get("effects_plan", {}).get("approval_required", False),
            validation_errors=data.get("effects_plan", {}).get("validation_errors", []),
            capability_checks=data.get("effects_plan", {}).get("capability_checks", {}),
        )
        
        # Build effect specs
        effects_list_data = data.get("effects_plan", {}).get("effects", [])
        for esd in effects_list_data:
            try:
                status_val = esd.get("status", "unavailable")
                # Map string to EffectStatus enum
                try:
                    status = EffectStatus(status_val)
                except ValueError:
                    status = EffectStatus.UNAVAILABLE
            except:
                status = EffectStatus.UNAVAILABLE
            
            es = EffectSpec(
                effect_id=esd.get("effect_id", "effect_001"),
                segment_id=esd.get("segment_id", ""),
                effect_type=esd.get("effect_type", "film_grain"),
                status=status,
                rationale=esd.get("rationale", ""),
                alternative=esd.get("alternative"),
                resolve_node_path=esd.get("resolve_node_path"),
                comfyui_prompt_id=esd.get("comfyui_prompt_id"),
                confidence=esd.get("confidence", 0.0),
                user_approval_required=esd.get("user_approval_required", False),
            )
            effects_plan.effects.append(es)
        
        # Sound design plan
        sd_data = data.get("sound_design_plan", {})
        music_user_supplied = sd_data.get("music_user_supplied", False)
        music_can_replace = sd_data.get("music_can_replace", False)
        
        elements_data = sd_data.get("elements", [])
        elements = []
        for ed in elements_data:
            e = AudioElement(
                element_id=ed.get("element_id", "audio_001"),
                segment_id=ed.get("segment_id", ""),
                type=ed.get("type", "ambience"),
                source=ed.get("source"),
                file_path=Path(ed["file_path"]) if ed.get("file_path") else None,
                start_time=ed.get("start_time", 0.0),
                end_time=ed.get("end_time", 0.0),
                fade_in=ed.get("fade_in", 0.0),
                fade_out=ed.get("fade_out", 0.0),
                volume=ed.get("volume", 1.0),
                duck_target=ed.get("duck_target"),
                user_selected=ed.get("user_selected", False),
                licensing_note=ed.get("licensing_note"),
            )
            elements.append(e)
        
        sound_design_plan = SoundDesignPlan(
            plan_id=sd_data.get("plan_id", "sound_001"),
            music_track=sd_data.get("music_track"),
            music_user_supplied=music_user_supplied,
            music_can_replace=music_can_replace,
            elements=elements,
            validation_errors=sd_data.get("validation_errors", []),
            licensing_issues=sd_data.get("licensing_issues", []),
            sync_notes=sd_data.get("sync_notes", []),
        )
        
        # Production plan
        plan = ProductionPlan(
            plan_id=data.get("plan_id", "production_001"),
            creative_brief=brief,
            asset_catalogue=catalogue,
            story_structure=story_structure,
            cinematic_direction=cinematic_direction,
            timeline_plan=timeline_plan,
            effects_plan=effects_plan,
            sound_design_plan=sound_design_plan,
            resolve_edition=data.get("resolve_edition", "UNKNOWN"),
            capability_registry=data.get("capability_registry", {}),
            status=data.get("status", "pending_approval"),
            version=data.get("version", ""),
            generated_by=data.get("generated_by", "AI_Director_Sprint13"),
            generation_timestamp=data.get("generation_timestamp", datetime.utcnow().isoformat()),
            generation_log=data.get("generation_log", []),
            approval_history=data.get("approval_history", []),
            total_target_duration=data.get("total_target_duration", 0.0),
            actual_footage_duration=data.get("actual_footage_duration", 0.0),
            duration_status=data.get("duration_status", "FULL"),
            duration_note=data.get("duration_note"),
            validation_errors=data.get("validation_errors", []),
            warnings=data.get("warnings", []),
        )
        
        return plan
```

---

## 3L. Creative Revision History Contract

```python
from __future__ import annotations
from dataclasses import dataclass, field
from typing import Any, Dict, List, Optional
from datetime import datetime

@dataclass
class RevisionStep:
    """A single step in creative revision history."""
    
    step_id: str
    """Unique step identifier (e.g., "rev_20261127_01")."""
    
    timestamp: str
    """ISO 8601 timestamp when this revision was applied."""
    
    feedback: str
    """The user feedback that triggered this revision."""
    
    changes_made: List[str]
    """What decisions were changed in this revision."""
    
    preserved_decision_ids: List[str]
    """What decisions were preserved (kept unchanged) through this revision."""
    
    affected_segments: List[str]
    """Which timeline segment IDs were affected by this revision."""
    
    new_preview_requested: bool = False
    """Whether a new preview was generated for this revision."""
    
    approval_required: bool = True
    """Whether explicit approval is required before proceeding."""
    
    approval_granted: Optional[bool] = None
    """Whether approval was granted (None = pending, True = granted, False = rejected)."""


@dataclass
class CreativeRevisionHistory:
    """Complete history of creative revisions for a project."""
    
    project_id: str
    """Identifier of the project this revision history belongs to."""
    
    current_version: str = ""
    """The latest revision step ID."""
    
    steps: List[RevisionStep] = field(default_factory=list)
    """All revision steps in chronological order."""
    
    def add_step(self, step: RevisionStep) -> None:
        """Add a revision step and update current version."""
        self.steps.append(step)
        self.current_version = step.step_id
    
    def get_decision_at(self, segment_id: str, step_index: int = -1) -> Optional[Dict[str, Any]]:
        """Get the most recent decision affecting a segment at or before a given step."""
        steps = self.steps[:step_index + 1] if step_index >= 0 else self.steps
        for step in reversed(steps):
            if segment_id in step.affected_segments:
                return {
                    "step_id": step.step_id,
                    "timestamp": step.timestamp,
                    "changes": step.changes_made,
                    "preserved": step.preserved_decision_ids,
                    "feedback": step.feedback,
                }
        return None
    
    def get_version_state(self, step_id: str) -> Dict[str, Any]:
        """Get the production plan state as it existed after a given revision step."""
        # Find the step and return state summary
        relevant_steps = [s for s in self.steps if s.step_id <= step_id] if step_id else self.steps
        if not relevant_steps:
            return {"error": "step_not_found"}
        
        latest = relevant_steps[-1]
        return {
            "version": latest.step_id,
            "timestamp": latest.timestamp,
            "feedback": latest.feedback,
            "affected_segments": latest.affected_segments,
            "preserved_decision_ids": latest.preserved_decision_ids,
            "changes_made": latest.changes_made,
            "approval_granted": latest.approval_granted,
        }
```
---

## Data Contract Validation Checklist

| Contract | Key Fields | Serialization | Dependencies |
|---|---|---|---|
| CreativeBrief | project_type, subject, story_core, mandatory_fields | JSON-compatible dataclass | None |
| AssetAnalysis | asset_id, filename, file_path, duration, resolution, fps, model_analysis_available | JSON-compatible; Path → str/None | Path from pathlib |
| AssetCatalogue | assets dict, total_duration, analysis_complete | JSON-compatible dict of AssetAnalysis | AssetAnalysis |
| MediaAnalysisResult | asset_id, filename, metadata, model_analysis_available | JSON-compatible; boolean flag for model usage | None |
| StorySegment | segment_id, role, matched_assets, asset_gaps, flexibility | JSON-compatible enum values | StorySegmentRole enum |
| StoryStructure | story_id, project_type, segments, emotional_arc | JSON-compatible | StorySegment |
| ShotPlan | shot_id, source_asset, shot_type, source_in, source_out, creative_reason | JSON-compatible; ShotType enum | ShotType enum |
| CinematicDirection | direction_id, style, shot_plan, resolve_edition | JSON-compatible; CinematicStyle enum | CinematicStyle, ShotPlan |
| EffectSpec | effect_id, segment_id, effect_type, status, rationale | JSON-compatible; EffectStatus enum | EffectStatus enum |
| EffectsPlan | plan_id, edition, effects, available_count, fallback_applied | JSON-compatible; edition FREE/STUDIO/UNKNOWN | edition from resolve_edition.py |
| AudioElement | element_id, segment_id, type, user_selected, file_path | JSON-compatible; Path → str | Path from pathlib |
| SoundDesignPlan | plan_id, music_user_supplied, music_can_replace (ALWAYS False) | JSON-compatible | Critical: never replace user music |
| TimelineSegment | segment_id, story_role, source_asset, source_start, source_end, duration_status | JSON-compatible; TimelineSegmentRole enum | Preserves SOURCE_LIMITED |
| CreativeEvaluation | evaluation_id, checks, recommendations, model_assessments | JSON-compatible; CheckStatus enum | CheckResult, CheckStatus |
| ProductionPlan | All above + status, version, generation_log, approval_history | Full serialization | All lower-level contracts |
| RevisionStep | step_id, timestamp, feedback, affected_segments | JSON-compatible | datetime.isoformat() |
| CreativeRevisionHistory | project_id, current_version, steps | JSON-compatible | RevisionStep |

All contracts designed for:
- ✅ JSON serialization/deserialization (to_dict/from_dict patterns)
- ✅ No circular dependencies between contracts
- ✅ Optional fields with sensible defaults
- ✅ Backward compatibility (new fields don't break old code)
- ✅ Evidence transparency (model_analysis_available flags)
- ✅ User media protection (never modify originals, always references)
- ✅ Capability awareness (resolve_edition integration points)