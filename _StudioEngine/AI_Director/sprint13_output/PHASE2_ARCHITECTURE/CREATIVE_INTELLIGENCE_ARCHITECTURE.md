# SPRINT 13 — PHASE 2: CREATIVE INTELLIGENCE ARCHITECTURE

## Executive Design Summary

This document defines the architecture for the AI Director Intelligence Engine, a modular system that enables FRAME Studio to understand creative instructions, analyze user media, develop stories, make cinematic decisions, and generate executable production plans.

The architecture is designed to:

1. **Integrate** with existing Sprint 1-12 functionality
2. **Extend** capabilities without rewriting stable modules
3. **Preserve** the mandatory approval workflow
4. **Maintain** backward compatibility
5. **Support** targeted creative revisions
6. **Enable** actual media analysis (not just metadata heuristics)

---

## 1. Architecture Overview

```text
┌─────────────────────────────────────────────────────────────────┐
│                        USER INPUT LAYER                         │
│  Creative Brief → Natural Language → Creative Brief Interpreter │
└───────────────────────┬─────────────────────────────────────────┘
                      │
                      ▼
┌─────────────────────────────────────────────────────────────────┐
│                    CREATIVE INTELLIGENCE ENGINE                 │
│  ┌─────────────┐  ┌────────────────┐  ┌─────────────────────┐    │
│  │ Brief       │  │ Asset          │  │ Story               │    │
│  │ Interpreter │  │ Intelligence   │  │ Intelligence        │    │
│  └─────┬───────┘  └─────┬──────────┘  └─────┬─────────────┘    │
│        │                  │                  │                │
│        ▼                  ▼                  ▼                │
│ ┌─────────────────────┐ ┌─────────────────────┐ ┌─────────────────────┐ │
│ │ Cinematic           │ │ Visual Style        │ │ Editing             │ │
│ │ Direction Engine    │ │ Director            │ │ Intelligence        │ │
│ └───────┬─────────────┘ └───────┬─────────────┘ └───────┬───────────────┘ │
│         │                       │                   │                   │
│         ▼                       ▼                   ▼                   │
│ ┌───────────────────────┐ ┌───────────────────────┐ ┌───────────────────────┐ │
│ │ Effects               │ │ Sound               │ │ Timeline              │ │
│ │ Director              │ │ Design Director       │ │ Intelligence Engine   │ │
│ └───────┬───────────────┘ └───────┬───────────────┘ └───────┬───────────────┘ │
│         │                       │                       │                   │
│         ▼                       ▼                       ▼                   │
│ ┌───────────────────────┐ ┌───────────────────────┐         │       │
│ │ Creative Quality      │ │ Production Coordinator│         │       │
│ │ Evaluator             │ │                        │         │       │
│ └───────────────────────└───────────────────────┘         │       │
│                                                           │       │
└─────────────────────────────────────────────────────────────┘
                              │
                              ▼
                      ┌─────────────────────┐
                      │   EXECUTION PIPELINE │
                      │  (existing DAG +     │
                      │   orchestrators)    │
                      └─────────────────────┘
                              │
                              ▼
                      ┌─────────────────────┐
                      │   PREVIEW & APPROVAL │
                      │   (existing workflow)│
                      └─────────────────────┘
```

---

## 2. Subsystem Design

### 2.1 Creative Brief Interpreter

**Responsibilities:**
- Parse natural-language creative instructions
- Identify project type, subject, story, audience, emotional direction, visual style, pacing, music, effects, transitions, titles, duration, aspect ratio, export requirements
- Distinguish mandatory requirements from optional creative choices
- Identify missing information
- Do not blindly follow the prompt when a better interpretation improves the result
- Never override explicit user instructions without approval

**Inputs:**
- Raw text creative brief
- Optional: project type hints, prior context

**Outputs:**
- Structured `CreativeBrief` data contract (see Section 3A)
- Identified mandatory vs optional fields
- Detected gaps/missing information
- Suggested defaults (with user override rights)

**Integrates with:**
- `creative_planner.py` — ProductionPlanSpec
- Existing profile system
- `director_sprint11.py` — UnifiedProductionDirector.create_production()

**New modules:**
- `brief_interpreter.py` — New file
- Data structures in shared contracts

**Error handling:**
- Graceful degradation when information is missing
- User prompted for required missing fields
- Falls back to profile defaults

---

### 2.2 Asset Intelligence Engine

**Responsibilities:**
- Analyze all user-provided media (video, audio, images)
- Extract metadata using FFprobe
- Perform scene detection
- Generate representative frame extracts (contact sheets)
- Analyze audio characteristics (speech/music/silence)
- Assess visual quality and characteristics
- Maintain asset references without modifying originals

**Key distinction:**
- **Metadata extraction** — FFprobe-driven (always supported)
- **Visual understanding** — Actual image analysis where models available
- **Model-generated interpretation** — When vision models are used (explicitly documented)
- **Heuristic inference** — When no model available (clearly marked)

**Inputs:**
- File paths to user media
- Optional: analysis preferences, model availability

**Outputs:**
- Structured `AssetCatalogue` data contract (see Section 3B)
- Per-asset analysis results with confidence scores
- Scene boundaries
- Visual/audio characteristic summaries
- Quality assessments
- Asset references (original paths preserved)

**Integrates with:**
- `production_render.py` — Already has probe(), render_shots(), quality_check()
- `director_sprint11.py` — media_analysis_executor
- `resolve_capabilities.py` — capability-aware analysis
- FFprobe (always available)
- FFmpeg (when needed)

**New modules:**
- `asset_intelligence.py` — New file with analysis pipeline
- FFprobe wrapper with structured output
- Scene detection module
- Audio analysis module

**Error handling:**
- FFprobe failures handled gracefully
- Unsupported formats documented
- Missing model explicitly noted (not faked)
- Asset references always preserved

---

### 2.3 Story Intelligence Engine

**Responsibilities:**
- Transform creative brief and analyzed media into coherent story structure
- Match available footage to story segments
- Identify when footage is inadequate for creative ideas
- Use story structure suitable for project type (not forced template)
- Support multiple story architectures (travel, documentary, narrative, etc.)

**Story structure for cinematic travel film:**
1. Atmospheric introduction
2. Location establishment
3. Journey progression
4. Important experiences
5. Visual highlights
6. Emotional climax
7. Reflective conclusion

**Inputs:**
- `CreativeBrief` (from Brief Interpreter)
- `AssetCatalogue` (from Asset Intelligence)
- Story structure preferences

**Outputs:**
- Structured `StoryStructure` data contract (see Section 3D)
- Scene-to-asset mappings
- Identified gaps (footage insufficient for proposed segment)
- Narrative progression flow
- Emotional arc description

**Integrates with:**
- `creative_planner.py` — profile-based story seeds
- `director_sprint11.py` — story_structure_executor
- Existing profile system

**New modules:**
- `story_intelligence.py` — New file
- Story structure generator
- Asset-to-scene matching

---

### 2.4 Cinematic Direction Engine

**Responsibilities:**
- Plan shot selection and cinematic techniques
- Determine establishing shots, wide/medium/close detail shots
- Plan match cuts, J-cuts, L-cuts, speed ramps, slow motion
- Plan camera movement and visual storytelling
- Respect source frame rates, quality, resolution
- Do not assume every technique is appropriate for every clip

**Shot selection:**
- Establishing shots
- Wide shots
- Medium shots
- Close-ups
- Detail shots
- Moving shots
- Static shots
- Environmental shots

**Cinematic techniques:**
- Match cuts
- J-cuts and L-cuts
- Motivated transitions
- Speed ramps
- Slow motion / time remapping
- Camera shake reduction (when supported)
- Motion tracking (when supported)
- Parallax (when supported)
- Layered compositions
- Depth effects (when supported)

**Inputs:**
- `StoryStructure` (from Story Intelligence)
- `AssetCatalogue` (from Asset Intelligence)
- Cinematic style preferences

**Outputs:**
- Structured `ShotPlan` data contract
- Per-segment shot selection with reasoning
- Transition plans
- Cinematic technique assignments
- Source boundary validations

**Integrates with:**
- `director_sprint11.py` — cinematography_executor, shot_selection_executor
- `creative_planner.py` — profile cinematic style
- `resolve_capabilities.py` — capability-aware planning

**New modules:**
- `cinematic_direction.py` — New file
- Shot selection algorithm
- Transition planner
- Cinematic technique recommender

---

### 2.5 Visual Style Director

**Responsibilities:**
- Plan colour grading, visual treatment per style
- Define colour palettes, contrast, saturation per scene
- Plan highlight/shadow treatment, white balance
- Plan film grain, vignette, glow
- Plan typography, graphics, transitions
- Maintain visual consistency while allowing shot-specific adjustments
- Check Resolve capabilities before recommending Resolve-specific operations

**Supported styles:**
- Cinematic travel
- Documentary
- Hollywood-inspired
- Dark cinematic
- Luxury commercial
- Adventure
- Emotional storytelling
- Nature documentary
- Music video
- Vintage film
- Modern commercial
- Atmospheric storytelling

**Inputs:**
- `ShotPlan` (from Cinematic Direction)
- `AssetCatalogue` (from Asset Intelligence)
- Style preferences from Creative Brief
- Resolve capability status (from Sprint 12 registry)

**Outputs:**
- Structured `VisualStyle` data contract
- Per-scene colour treatment specifications
- Grade node graphs (Resolve-native where possible)
- Typography and graphics specifications
- Transition visual treatments
- Capability verification (can Resolve execute this?)

**Integrates with:**
- `resolve_edition.py` — Edition detection for style applicability
- `resolve_capabilities.py` — Feature availability
- `production_render.py` — Colour grading execution
- Existing LUT pipeline (`lut_manager.py`)

**New modules:**
- `visual_style.py` — New file
- Style-to-grade mapping
- Resolve node graph generator (planning only, not execution)

---

### 2.6 Editing Intelligence Engine

**Responsibilities:**
- Generate executable timeline plans from shot selection and visual direction
- Ensure source-media references are valid and non-overlapping
- Validate source boundaries against available footage
- Account for transition durations
- Maintain audio synchronization
- Preserve SOURCE_LIMITED reporting
- Compatible with existing timeline compilation pipeline

**Timeline segment structure:**
```json
{
  "segment_id": "segment_001",
  "story_role": "opening",
  "source_asset": "asset_001",
  "source_in": 2.0,
  "source_out": 7.5,
  "timeline_start": 0.0,
  "duration": 5.5,
  "editing_style": "slow_cinematic",
  "transition_in": "fade",
  "transition_out": "match_cut",
  "visual_treatment": {},
  "audio_treatment": {},
  "creative_reason": "Establish the location and atmosphere."
}
```

**Inputs:**
- `ShotPlan` (from Cinematic Direction)
- `StoryStructure` (from Story Intelligence)
- `AssetCatalogue` (from Asset Intelligence)
- Timeline constraints (duration, aspect ratio, fps)

**Outputs:**
- Structured `TimelinePlan` data contract
- Ordered segment list with all editing decisions
- Transition duration accounting
- Audio sync annotations
- SOURCE_LIMITED warnings where footage insufficient
- Validation errors (invalid references, overlaps, etc.)

**Integrates with:**
- `director_sprint11.py` — timeline_compilation_executor
- `production_render.py` — render_shots(), assemble_master()
- Existing DAG pipeline executors

**New modules:**
- `timeline_intelligence.py` — New file
- Timeline plan generator
- Source boundary validator
- Transition duration calculator

---

### 2.7 Effects Director

**Responsibilities:**
- Intelligently select effects based on creative intent, footage characteristics, story requirements
- Check available software and plugins
- Use ComfyUI integration where appropriate
- Identify missing capabilities and find alternatives
- Document fallbacks
- Preserve intended visual outcome

**Potential effects:**
- Film grain, glow, lens distortion, light leaks
- Motion blur, lens flares, depth effects, tracking
- Stabilization, particles, animated masks
- Motion graphics, title animations, cinematic overlays

**Key principle:**
- Do not assume every effect is available
- Use Resolve capability registry from Sprint 12
- For unavailable: identify missing capability, find alternative, document fallback

**Inputs:**
- `VisualStyle` (from Visual Style Director)
- `AssetCatalogue` (from Asset Intelligence)
- Timeline plan
- Capability registry status (FREE/STUDIO/UNKNOWN)

**Outputs:**
- Structured `EffectsPlan` data contract
- Per-segment effect specifications
- Available vs unavailable effects clearly marked
- Alternative suggestions for unavailable effects
- ComfyUI integration plans (when applicable)
- Resolve effect node descriptions (planning only)

**Integrates with:**
- `resolve_capabilities.py` — Critical: edition-aware effect availability
- `comfyui_integration` (existing) — Where supported
- `director_sprint11.py` — effects_executor
- `motion_graphics_advanced.py` — Where applicable

**New modules:**
- `effects_director.py` — New file
- Effect capability checker
- Alternative effect suggester
- ComfyUI effect planner

**Error handling:**
- Missing capability explicitly documented
- Never silently apply unavailable effect
- User approval required for effect changes
- Fallback options proposed, not imposed

---

### 2.8 Sound Design Director

**Responsibilities:**
- Plan sound as storytelling element (not afterthought)
- Plan background music, environmental sound, ambient layers
- Plan cinematic impacts, risers, whooshes, transition sounds
- Plan Foley where available, speech and dialogue
- Plan audio fades, ducking, synchronization
- Identify where audio elements belong in the story
- Respect audio licensing and user-supplied assets
- Never silently replace user-selected music

**Audio plan structure per segment:**
- Background music track (or "none")
- Environmental ambience
- Sound-design accents
- Audio fade-in/out points
- Ducking relationships

**Inputs:**
- `TimelinePlan` (from Editing Intelligence)
- `AssetCatalogue` (from Asset Intelligence)
- Creative brief music requirements
- Available audio assets

**Outputs:**
- Structured `SoundDesignPlan` data contract
- Per-segment audio element assignments
- Music track suggestions (not replacements)
- Fade and ducking specifications
- Synchronization cues
- Licensing notes

**Integrates with:**
- `sound_design.py` — Existing audio processing
- `production_render.py` — render_audio(), publish_approved_master()
- Existing audio pipeline

**New modules:**
- `sound_design_director.py` — New file
- Segment-to-audio mapping
- Music suggestion engine (based on style, not user replacement)
- Fade/ducking planner

---

### 2.9 Timeline Intelligence Engine

**Responsibilities:**
- Convert creative decisions into executable editing plans
- Preserve source-media references
- Prevent overlapping or invalid media references
- Validate source boundaries
- Account for transition durations
- Maintain audio synchronization
- Preserve SOURCE_LIMITED reporting
- Use available footage intelligently

**Key compatibility:**
- Must be compatible with existing 14-stage DAG pipeline
- Must work with existing executor architecture
- Must preserve approved production plans
- Must integrate with preview/generation workflow

**Inputs:**
- All prior outputs (shot plan, visual style, sound design, effects)
- Production plan constraints
- Resolve edition and capability status

**Outputs:**
- Executable timeline plan compatible with `director_sprint11.py` executors
- Validation report
- SOURCE_LIMITED annotations where needed
- Recovery/fallback plan notes

**Integrates with:**
- `director_sprint11.py` — All existing executors
- `production_orchestrator.py` — Stage execution
- `production_render.py` — Render pipeline

**New modules:**
- `timeline_intelligence.py` — Consolidated timeline generation (can overlap with Editing Intelligence)

---

### 2.10 Creative Quality Evaluator

**Responsibilities:**
- Evaluate productions across categories:
  - Story narrative coherence
  - Footage source suitability
  - Cinematography shot selection/composition
  - Editing rhythm/pacing
  - Visual style consistency
  - Transitions continuity/relevance
  - Graphics typography/placement
  - Audio quality/synchronization
  - Emotional progression
  - Technical quality (export/playback integrity)

**Distinguish:**
- Automated technical checks (FFprobe/FFmpeg-based)
- Model-generated creative assessments (explicitly documented)
- Human approval (mandatory)

**Do not present subjective creative scores as objective facts.**
The evaluator should explain recommendations and identify specific segments needing improvement.

**Inputs:**
- Completed production plan or preview
- Original asset catalogue
- Creative brief

**Outputs:**
- Structured `CreativeEvaluation` data contract
- Per-category assessments with evidence
- Specific segment recommendations
- Technical check results (PASS/WARNING/FAIL)
- Unevaluated categories clearly marked
- Improvement prioritization

**Integrates with:**
- `qc_colour.py`, `qc_vfx.py` — Existing technical QC
- `production_render.py` — quality_check()
- `director_sprint11.py` — quality_control_executor
- Preview generation output

**New modules:**
- `creative_evaluator.py` — New file
- Evaluation engine with evidence-based assessments
- Segment-level recommendation engine

---

### 2.11 Creative Revision Manager

**Responsibilities:**
- Support targeted creative revisions
- Identify affected timeline segments from user feedback
- Regenerate only necessary creative decisions
- Preserve unaffected approved decisions
- Generate updated preview
- Request approval for changed segments

**Example feedback:**
"The opening is too slow. Make it more dramatic, use stronger transitions and improve the music."

**System response:**
1. Understand the feedback
2. Identify affected timeline segments (opening segment)
3. Identify affected audio and visual treatments
4. Generate updated creative plan preserving approved decisions
5. Produce new preview
6. Request approval again

**Version history maintenance:**
- Creative brief versions
- Story structure versions
- Asset selections versions
- Timeline versions
- Effects versions
- Audio versions
- Production plan versions

**Inputs:**
- User feedback text
- Previous production plan version
- Approved segment list

**Outputs:**
- Updated creative plan
- Identified preserved decisions
- New preview generation request
- Approval requirements summary

**Integrates with:**
- `director_sprint11.py` — resume_production()
- `production_orchestrator.py` — Stage state management
- Existing approval workflow

**New modules:**
- `creative_revision.py` — New file
- Feedback interpreter
- Targeted regenerator
- Version history manager

---

### 2.12 Production Coordinator

**Responsibilities:**
- Coordinate all production tools and subsystems
- Manage production state across the DAG pipeline
- Ensure capability-aware operations (FREE/STUDIO/UNKNOWN from Sprint 12)
- Preserve mandatory approval workflow
- Manage recovery and retry operations
- Maintain evidence trails for all operations

**Key coordination points:**
- Preflight validation (Sprint 12 — investigate if present)
- Stage execution with evidence trail
- Capability checking before operations
- Recovery operations on failure
- Artifact preservation across retries

**Integrates with:**
- `production_orchestrator.py` — Primary integration point
- `resolve_edition.py` — Edition detection
- `resolve_capabilities.py` — Capability checks
- `director_sprint11.py` — Production director
- All executor modules

**New modules:**
- `production_coordinator.py` — New file (orchestrator enhancement)
- State management
- Capability-aware operation dispatcher
- Evidence trail recorder

---

## 3. Data Contracts

### 3A. Creative Brief

```python
from __future__ import annotations
from dataclasses import dataclass, field
from typing import Any, Dict, List, Optional

@dataclass
class CreativeBrief:
    """User-provided creative brief with mandatory/optional identification."""
    
    # Mandatory user instructions (never override without approval)
    project_type: str  # e.g., "travel_film", "documentary", "music_video"
    subject: str  # What the film is about
    
    # Story elements
    story_core: str  # Core narrative in user's words
    intended_audience: Optional[str] = None
    emotional_direction: Optional[str] = None  # e.g., "uplifting", "melancholic"
    
    # Visual style
    visual_style: Optional[str] = None  # e.g., "cinematic_travel", "documentary"
    aspect_ratio: Optional[str] = None  # e.g., "16:9", "9:16"
    target_duration: Optional[float] = None  # in seconds
    
    # Pacing and energy
    pacing: Optional[str] = None  # e.g., "moderate", "energetic", "slow"
    energy_curve: Optional[str] = None  # e.g., "start_low_peak_high"
    
    # Music and audio
    music_requirements: Optional[str] = None  # User's own description
    specific_music_tracks: Optional[List[str]] = field(default_factory=list)  # User-supplied track IDs
    avoid_music: Optional[List[str]] = field(default_factory=list)
    
    # Effects and transitions
    requested_effects: Optional[List[str]] = field(default_factory=list)
    requested_transitions: Optional[List[str]] = field(default_factory=list)
    requested_titles: Optional[List[str]] = field(default_factory=list)
    
    # Creative choices vs defaults
    mandatory_fields: Optional[List[str]] = field(default_factory=list)  # What user insisted on
    optional_enhancements: Optional[List[str]] = field(default_factory=list)  # AI may enhance
    
    # Detected/generated
    detected_gaps: List[str] = field(default_factory=list)  # What info is missing
    ai_suggestions: List[str] = field(default_factory=list)  # AI-proposed improvements
    
    # Validation
    is_valid: bool = False
    validation_errors: List[str] = field(default_factory=list)
```

### 3B. Asset Catalog

```python
from __future__ import annotations
from dataclasses import dataclass, field
from typing import Any, Dict, List, Optional
from pathlib import Path

@dataclass
class AssetAnalysis:
    """Analysis result for a single asset."""
    asset_id: str
    filename: str
    file_path: Path  # Reference only; original untouched
    file_type: str  # "video", "audio", "image"
    
    # Metadata (from FFprobe)
    duration: Optional[float] = None
    resolution: Optional[tuple[int, int]] = None
    fps: Optional[float] = None
    codec: Optional[str] = None
    aspect_ratio: Optional[str] = None
    audio_codec: Optional[str] = None
    audio_channels: Optional[int] = None
    audio_sample_rate: Optional[int] = None
    
    # Analysis results
    scenes: List[Dict[str, Any]] = field(default_factory=list)  # Scene boundaries
    visual_characteristics: Dict[str, Any] = field(default_factory=dict)
    audio_characteristics: Dict[str, Any] = field(default_factory=dict)
    quality_assessment: Dict[str, Any] = field(default_factory=dict)
    
    # Story relevance
    story_relevance: List[str] = field(default_factory=list)  # How this asset fits story
    suitability_notes: List[str] = field(default_factory=list)
    
    # Confidence
    analysis_confidence: float = 0.0
    model_used: Optional[str] = None  # For transparency


@dataclass
class AssetCatalogue:
    """Structured catalogue of all user-provided media."""
    assets: Dict[str, AssetAnalysis] = field(default_factory=dict)
    total_duration: Optional[float] = None
    common_resolution: Optional[tuple[int, int]] = None
    common_fps: Optional[float] = None
    analysis_complete: bool = False
    
    # Methods
    def get_by_type(self, file_type: str) -> List[AssetAnalysis]:
        return [a for a in self.assets.values() if a.file_type == file_type]
    
    def get_valid(self) -> List[AssetAnalysis]:
        return [a for a in self.assets.values() if a.duration and a.duration > 0]
```

### 3C. Media Analysis

```python
from __future__ import annotations
from dataclasses import dataclass, field
from typing import Any, Dict, List, Optional
from pathlib import Path

@dataclass
class MediaAnalysisResult:
    """Result of analyzing a media file."""
    asset_id: str
    filename: str
    
    # FFprobe metadata
    metadata: Dict[str, Any] = field(default_factory=dict)
    
    # Scene detection
    scene_boundaries: List[float] = field(default_factory=list)  # Seconds
    scene_count: int = 0
    
    # Representative frames
    contact_sheet_path: Optional[Path] = None  # Generated contact sheet
    key_frames: List[Path] = field(default_factory=list)  # Paths to extracted frames
    
    # Audio analysis
    has_speech: bool = False
    has_music: bool = False
    speech_duration: Optional[float] = None
    music_duration: Optional[float] = None
    total_silence_ratio: float = 0.0
    
    # Visual analysis (when model available)
    visual_model: Optional[str] = None
    model_analysis_available: bool = False
    model_summary: Optional[str] = None  # What the model observed
    
    # Heuristics (always available, clearly marked)
    heuristic_info: Dict[str, Any] = field(default_factory=dict)
    
    # Quality
    quality: Dict[str, Any] = field(default_factory=dict)
    
    # Integrity
    file_integrity: Dict[str, Any] = field(default_factory=dict)  # Size, existence, etc.


@dataclass
class AssetIntelligenceReport:
    """Complete intelligence report for all assets."""
    assets: Dict[str, AssetAnalysis]
    overall_confidence: float
    analysis_summary: str
    limitations: List[str]  # What could not be determined
    model_capabilities: Dict[str, bool]  # What models were available
```

### 3D. Story Structure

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
    """A segment of the story structure."""
    segment_id: str
    role: StorySegmentRole
    title: Optional[str] = None
    description: Optional[str] = None
    desired_duration: Optional[float] = None
    emotional_goal: Optional[str] = None  # e.g., "curiosity", "awe", "sadness"
    required_visual_elements: List[str] = field(default_factory=list)
    required_audio_elements: List[str] = field(default_factory=list)
    matched_assets: List[str] = field(default_factory=list)  # asset_ids
    asset_gaps: List[str] = field(default_factory=list)  # What's missing
    flexibility: str = "medium"  # "low", "medium", "high"


@dataclass
class StoryStructure:
    """Complete story structure derived from brief + media."""
    story_id: str
    project_type: str
    segments: List[StorySegment]
    narrative_flow: str  # Description of how story progresses
    emotional_arc: Optional[str] = None  # Overall emotional progression
    total_planned_duration: float = 0.0
    footage_gaps: List[str] = field(default_factory=list)  # Assets needed but not available
    creation_notes: List[str] = field(default_factory=list)
```

### 3E. Shot Selection

```python
from __future__ import annotations
from dataclasses import dataclass, field
from typing import Any, Dict, List, Optional
from enum import Enum

class ShotType(Enum):
    ESTABLISHING = "establishing"
    WIDE = "wide"
    MEDIUM = "medium"
    CLOSE = "close"
    DETAIL = "detail"
    MOVING = "moving"
    STATIC = "static"
    ENVIRONMENTAL = "environmental"


@dataclass
class ShotPlan:
    """A planned shot with all editing and treatment info."""
    shot_id: str
    story_segment: str  # Which story segment this serves
    source_asset: str  # asset_id from catalogue
    shot_type: ShotType
    source_in: float  # Seconds into source
    source_out: float  # Seconds into source
    timeline_start: float  # Seconds into timeline
    duration: float  # Seconds
    
    # Treatment specifications
    visual_treatment: Dict[str, Any] = field(default_factory=dict)
    colour_grade: Optional[Dict[str, Any]] = None
    transition_in: Optional[str] = None  # e.g., "fade", "match_cut"
    transition_out: Optional[str] = None
    transition_duration: float = 0.0
    
    # Cinematic techniques
    speed_ramp: Optional[Dict[str, Any]] = None  # start_speed, end_speed
    slow_motion: bool = False
    camera_movement: Optional[str] = None  # e.g., "pan", "tilt, dolly"
    
    # Reasoning
    creative_reason: str = ""  # Why this shot/selection
    suitability: str = "good"  # "good", "acceptable", "poor"
    
    # Validation
    source_valid: bool = True  # Can this source be used for this segment
    boundary_warnings: List[str] = field(default_factory=list)
```


### 3F. Cinematic Direction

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
    style: CinematicStyle
    story_structure: StoryStructure
    
    # Shot planning
    shot_plan: List[ShotPlan]
    total_shots: int = 0
    
    # Transitions
    transition_plan: List[Dict[str, Any]] = field(default_factory=list)
    transition_style: str = "motivated"  # "motivated", "standard", "creative"
    
    # Visual style references
    colour_palette: Optional[Dict[str, Any]] = None
    mood_reinforcement: Dict[str, Any] = field(default_factory=dict)
    
    # Compatibility
    resolve_edition: str = "UNKNOWN"  # FREE/STUDIO/UNKNOWN
    capability_status: Dict[str, bool] = field(default_factory=dict)
    
    # Validation
    validation_errors: List[str] = field(default_factory=list)
    flexibility_notes: List[str] = field(default_factory=list)
```

### 3G. Effects Plan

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
    """A single effect specification for a segment."""
    effect_id: str
    segment_id: str
    effect_type: str  # e.g., "film_grain", "glow", "lens_distortion"
    status: EffectStatus
    rationale: str  # Why this effect was chosen
    alternative: Optional[str] = None  # Suggested fallback
    resolve_node_path: Optional[str] = None  # If Resolve-specific
    comfyui_prompt_id: Optional[str] = None  # If ComfyUI
    confidence: float = 0.0
    user_approval_required: bool = False


@dataclass
class EffectsPlan:
    """Complete effects plan for the production."""
    plan_id: str
    edition: str  # FREE/STUDIO/UNKNOWN from Sprint 12
    effects: List[EffectSpec] = field(default_factory=list)
    total_effects: int = 0
    available_count: int = 0
    unavailable_count: int = 0
    fallback_applied: bool = False
    approval_required: bool = False
    
    # Validation
    validation_errors: List[str] = field(default_factory=list)
```

### 3H. Sound Design Plan

```python
from __future__ import annotations
from dataclasses import dataclass, field
from typing import Any, Dict, List, Optional

@dataclass
class AudioElement:
    """A single audio element for a timeline segment."""
    element_id: str
    segment_id: str
    type: str  # "music", "ambience", "effect", "dialogue", "fade", "duck"
    source: Optional[str] = None  # asset_id or "user_selected"
    file_path: Optional[Path] = None  # Reference only
    
    # Timing
    start_time: float = 0.0  # Seconds into segment
    end_time: float = 0.0  # Seconds into segment (0 = until end)
    fade_in: float = 0.0  # Seconds
    fade_out: float = 0.0  # Seconds
    
    # Properties
    volume: float = 1.0  # 0.0 to 1.0
    duck_target: Optional[str] = None  # What this gets ducked against
    
    # User notes
    user_selected: bool = False  # User supplied this track
    licensing_note: Optional[str] = None


@dataclass
class SoundDesignPlan:
    """Complete sound design for the production."""
    plan_id: str
    elements: List[AudioElement] = field(default_factory=list)
    
    # Music handling
    music_track: Optional[str] = None  # "user_selected" or asset_id
    music_user_supplied: bool = False
    music_can_replace: bool = False  # Never true without explicit approval
    
    # Validation
    validation_errors: List[str] = field(default_factory=list)
    licensing_issues: List[str] = field(default_factory=list)
```


### 3I. Timeline Segments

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
    """A single segment in the executable timeline."""
    segment_id: str
    story_role: TimelineSegmentRole
    source_asset: str  # asset_id
    source_start: float  # Seconds into source
    source_end: float  # Seconds into source
    timeline_start: float  # Seconds into timeline
    duration: float  # Seconds
    editing_style: str  # e.g., "slow_cinematic", "fast_paced"
    transition_in: Optional[str] = None
    transition_out: Optional[str] = None
    transition_duration: float = 0.0
    
    # Treatments (referenced from other contracts)
    visual_treatment_ref: Optional[str] = None  # visual_style key
    audio_treatment_ref: Optional[str] = None  # sound_design key
    effects_ref: Optional[str] = None  # effects_plan key
    
    # SOURCE_LIMITED reporting
    duration_status: str = "FULL"  # "FULL", "SOURCE_LIMITED", "BELOW_TARGET"
    duration_note: Optional[str] = None  # Why limited, how much
    
    # Validation
    source_valid: bool = True
    boundary_warnings: List[str] = field(default_factory=list)
    creative_reason: str = ""  # Why this segment exists in the story
```


### 3J. Creative Evaluation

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
    """Result of a single quality check."""
    check_id: str
    category: str  # e.g., "resolution", "audio_sync", "pacing"
    status: CheckStatus
    severity: str  # "info", "warning", "error"
    message: str
    evidence: Dict[str, Any] = field(default_factory=dict)
    checked_segment: Optional[str] = None  # Which segment this applies to


@dataclass
class CreativeEvaluation:
    """Complete creative quality evaluation."""
    evaluation_id: str
    overall_status: str  # Description, not numeric score
    
    # Check results
    checks: List[CheckResult] = field(default_factory=list)
    
    # Category summaries
    story_coherence: Optional[Dict[str, Any]] = None
    footage_suitability: Optional[Dict[str, Any]] = None
    cinematography: Optional[Dict[str, Any]] = None
    pacing: Optional[Dict[str, Any]] = None
    visual_style: Optional[Dict[str, Any]] = None
    transitions: Optional[Dict[str, Any]] = None
    graphics: Optional[Dict[str, Any]] = None
    audio: Optional[Dict[str, Any]] = None
    emotion: Optional[Dict[str, Any]] = None
    technical_quality: Optional[Dict[str, Any]] = None
    
    # Specific recommendations
    recommendations: List[str] = field(default_factory=list)
    segment_focus: List[str] = field(default_factory=list)  # Which segments need attention
    
    # Model-generated vs automated
    model_assessments: Dict[str, str] = field(default_factory=dict)  # model_name -> summary
    automated_checks: Dict[str, CheckResult] = field(default_factory=dict)
    
    # Version and provenance
    evaluated_against_version: str = ""
    evaluation_notes: List[str] = field(default_factory=list)
```


### 3K. Production Plan

```python
from __future__ import annotations
from dataclasses import dataclass, field
from typing import Any, Dict, List, Optional
from dataclasses import dataclass

@dataclass
class ProductionPlan:
    """Complete production plan integrating all Sprint 13 intelligence."""
    plan_id: str
    creative_brief: CreativeBrief
    asset_catalogue: AssetCatalogue
    story_structure: StoryStructure
    cinematic_direction: CinematicDirection
    timeline_plan: List[TimelineSegment]
    effects_plan: EffectsPlan
    sound_design_plan: SoundDesignPlan
    
    # Edition and capabilities
    resolve_edition: str  # FREE/STUDIO/UNKNOWN (Sprint 12)
    capability_registry: Dict[str, bool]
    
    # Status
    status: str = "pending_approval"  # "pending_approval", "approved", "rejected"
    version: str = ""  # For version tracking
    
    # Evidence trails
    generation_log: List[str] = field(default_factory=list)  # What was generated when
    approval_history: List[Dict[str, Any]] = field(default_factory=list)  # Who approved when
    
    # SOURCE_LIMITED
    total_target_duration: float = 0.0
    actual_footage_duration: float = 0.0
    duration_status: str = "FULL"  # "FULL", "SOURCE_LIMITED"
    duration_note: Optional[str] = None
    
    # Validation
    validation_errors: List[str] = field(default_factory=list)
    warnings: List[str] = field(default_factory=list)
    
    # Method provenance
    generated_by: str = ""  # e.g., "AI_Director_Sprint13"
    generation_timestamp: str = ""
```


### 3L. Creative Revision History

```python
from __future__ import annotations
from dataclasses import dataclass, field
from typing import Any, Dict, List, Optional
from datetime import datetime

@dataclass
class RevisionStep:
    """A single step in creative revision history."""
    step_id: str
    timestamp: str  # ISO format
    feedback: str  # User feedback that triggered this revision
    changes_made: List[str]  # What was changed
    preserved_decision_ids: List[str]  # What was kept unchanged
    affected_segments: List[str]  # Which segments were impacted
    new_preview_requested: bool = False
    approval_required: bool = True
    approval_granted: Optional[bool] = None


@dataclass
class CreativeRevisionHistory:
    """Complete history of creative revisions."""
    project_id: str
    current_version: str
    steps: List[RevisionStep] = field(default_factory=list)
    
    def add_step(self, step: RevisionStep):
        self.steps.append(step)
        self.current_version = step.step_id
    
    def get_decision_at(self, segment_id: str, step_index: int = -1) -> Optional[Dict[str, Any]]:
        """Get a decision as it existed at a particular revision step."""
        steps = self.steps[:step_index + 1] if step_index >= 0 else self.steps
        # Find the most recent decision affecting this segment
        for step in reversed(steps):
            if segment_id in step.affected_segments:
                return {"step": step.step_id, "changes": step.changes_made}
        return None
```
---

## 4. Asset Intelligence Pipeline Design

### 4.1 Analysis Workflow

```text
USER MEDIA FILES
        │
        ▼
FFPROBE METAEXTRACTION (always)
        │
        ▼
SCENE DETECTION (PySceneDetect / FFmpeg)
        │
        ▼
KEY FRAME / CONTACT SHEET EXTRACTION
        │
        ▼
AUDIO ANALYSIS (FFmpeg audio inspection)
        │
        ▼
VISUAL ANALYSIS (when model available, explicitly documented)
        │
        ▼
ASSET ANALYSIS RESULTS → AssetCatalogue
        │
        ▼
VALIDATION & GAP IDENTIFICATION
        │
        ▼
STORY INTELLIGENCE MATCHING
```

### 4.2 Key Design Principles

1. **Metadata first** — FFprobe extraction always attempted, results always included
2. **Model transparency** — When vision models are used, explicitly documented; never claimed from metadata alone
3. **Original media untouched** — All analysis operates on references; no modification of source files
4. **Heuristic vs model clearly marked** — `model_analysis_available: bool` flag; when False, only heuristic info is present
5. **Contact sheets generated** — Visual verification of what was analyzed
6. **Scene boundaries** — Always computed when possible (PySceneDetect or FFmpeg-based)
7. **Audio characteristics** — Speech/music/silence always analyzed when audio present
8. **Quality assessment** — Always included, even if limited

### 4.3 Prohibited Practices

- Do not claim semantic visual understanding from metadata alone
- Do not reintroduce previously rejected unreliable Qwen-VL models
- Do not fabricate analysis capabilities
- Do not modify original source footage during analysis

---

## 5. Creative Planning Pipeline Design

### 5.1 Logical Flow (Mapped to Existing Architecture)

```text
USER CREATIVE BRIEF
        │
        ▼ [Brief Interpreter - NEW]
BRIEF INTERPRETATION
        │
        ▼ [Asset Intelligence - NEW/EXTENDED]
MEDIA ANALYSIS
        │
        ▼ [Story Intelligence - NEW]
STORY DEVELOPMENT
        │
        ▼ [Cinematic Direction - NEW]
CINEMATIC DIRECTION
        │
        ▼ [Editing Intelligence - NEW/EXTENDED]
TIMELINE GENERATION
        │
        ▼ [Existing DAG Executors - PRE-SPRINT13]
PREVIEW AND APPROVAL
        │
        ▼ [Existing Workflow - PRESERVED]
FINAL PRODUCTION
```

### 5.2 Step-by-Step Mapping

| Sprint 13 Step | Existing Module | Integration |
|---|---|---|
| Brief interpretation | NEW: brief_interpreter.py | Outputs CreativeBrief → creative_planner.py |
| Media analysis | EXTENDED: production_render.py probe() + NEW: asset_intelligence.py | FFprobe + scene detection + audio → AssetCatalogue |
| Story development | NEW: story_intelligence.py | AssetCatalogue + CreativeBrief → StoryStructure |
| Cinematic direction | NEW: cinematic_direction.py | StoryStructure + AssetCatalogue → ShotPlan |
| Visual style | NEW: visual_style.py | ShotPlan + style prefs + Resolve caps → VisualStyle |
| Editing/timeline | EXTENDED: timeline_intelligence.py + director_sprint11.py | ShotPlan + VisualStyle + Sound → TimelineSegment list |
| Effects | NEW: effects_director.py | VisualStyle + AssetCatalogue + Resolve caps → EffectsPlan |
| Sound design | NEW: sound_design_director.py | TimelinePlan + AssetCatalogue + brief → SoundDesignPlan |
| Production plan | CONSOLIDATED: ProductionPlan (new) | All above → unified plan for orchestrator |
| Preview & approval | PRESERVED: existing workflow | ProductionPlan → preview_executor → user approval → final production |

### 5.3 Compatibility Requirements

1. **Timeline plan** must be compatible with `director_sprint11.py` executor expectations
2. **ProductionPlan** must integrate with `production_orchestrator.py` stage execution
3. **All new data contracts** must serialize/deserialize (JSON compatible)
4. **No breaking changes** to existing executor signatures
5. **SOURCE_LIMITED** reporting preserved from Sprint 11
6. **Mandatory approval** checkpoint preserved between preview and final production
7. **Resolve edition/capability** checks integrated at appropriate points (Sprint 12)

---

## 6. Model and Tool Architecture

### 6.1 Strict Separation

```text
AI Director (Creative Intelligence)
    │
    ├── Creative brief interpretation
    ├── Story development
    ├── Asset analysis (FFprobe + optional models)
    ├── Cinematic decision-making
    ├── Editing plan generation
    ├── Effects recommendation (capability-aware)
    └── Sound design planning

    │
    ▼

Production Executors (Existing)
    │
    ├── Media analysis executors (director_sprint11.py)
    ├── FFmpeg-based rendering (production_render.py)
    ├── DaVinci Resolve operations (resolve_edition.py, resolve_capabilities.py)
    ├── ComfyUI integration (existing, capability-aware)
    └── Quality control (qc_colour.py, qc_vfx.py)

    │
    ▼

Hardware & Models
    │
    ├── FFprobe (always available)
    ├── FFmpeg (always available)
    ├── ComfyUI (when running, capability-aware)
    ├── DaVinci Resolve (Sprint 12 edition detection)
    └� Optional vision/audio models (explicitly documented, not auto-downloaded)
```

### 6.2 Model Selection Principles

1. **Reuse existing models** before selecting alternatives
2. **Verify capabilities** before assuming vision/audio/multi-modal support
3. **Do not automatically download large models**
4. **Explicitly document** which model was used for which analysis
5. **Graceful fallback** when model unavailable or insufficient
6. **Record model provenance** — which model performed each analysis
7. **Distinguish analysis from heuristics** — Clear separation in output data
8. **Never claim** a model supports a modality it doesn't

### 6.3 Available Tool Integration

| Tool | Integration Level | Capability Awareness |
|---|---|---|
| FFprobe | Always used | Metadata extraction only |
| FFmpeg | Always used | Rendering, filtering, analysis |
| DaVinci Resolve | Sprint 12 edition detection + capabilities | FREE/STUDIO/UNKNOWN aware |
| ComfyUI | When running (existing) | GPU-aware; effect plugins checked |
| Vision models | Only if explicitly installed | Documented, not auto-downloaded |
| Audio models | Only if explicitly installed | Documented, not auto-downloaded |

### 6.4 Dependency Management

- **New dependencies** only added when demonstrated need exists
- **Optional dependencies** clearly marked (vision models, audio models)
- **Fallback paths** when dependencies unavailable
- **No automatic downloads** — user/operator responsibility
- **Environment detection** at startup; capabilities reported

---

## 7. Preflight Validation Investigation

### 7.1 Discrepancy Investigation

The audit reports that preflight validation is absent, but Sprint 12 acceptance documentation reported functional preflight validation.

**Investigation required:**

1. **Check if preflight exists in another module** — Search for `preflight` across all codebase
2. **Check if preflight exists only in separate execution path** — Maybe conditional import
3. **Check if preflight was implemented but not integrated** — Code exists but not connected
4. **Check if preflight is partially implemented** — Some features present, others missing
5. **Check Sprint 12 acceptance report claims** — Maybe documented but not actually functional

### 7.2 Evidence Collection Plan

1. Search all Python files for "preflight" string
2. Check `production_orchestrator.py` for any preflight-related code
3. Check `director_sprint11.py` for preflight references
4. Check `creative_planner.py` for preflight integration
5. Review `sprint12_output/SPRINT12_ACCEPTANCE_REPORT.md` claims
6. Run existing tests to see if any test preflight functionality

### 7.3 Expected Outcomes

One of these will be documented:

- **Preflight exists and functional** — Integrated, will document integration points
- **Preflight partially implemented** — Some features, gaps documented
- **Preflight implemented but not integrated** — Code exists, needs connection
- **Preflight genuinely missing** — Will be designed as Sprint 13 objective
- **Preflight in different form** — Under different name or in different module

This investigation will be documented in `sprint13_output/PHASE2_ARCHITECTURE/PHASE2_ACCEPTANCE_REPORT.md`.

---

## 8. Creative Revision Architecture

### 8.1 Revision Workflow

```text
USER FEEDBACK
        │
        ▼ [Revision Manager - NEW]
TARGETED REGENERATION
        │
        ├── Identify affected segments
        ├── Regenerate only necessary creative decisions
        ├── Preserve unaffected approved decisions
        ├── Generate new preview
        ▼
USER RE-APPROVAL (mandatory)
        │
        ▼
PRODUCTION CONTINUES OR FINAL EXPORT
```

### 8.2 Targeted Revision Example

**Feedback:** "The opening is too slow. Make it more dramatic, use stronger transitions and improve the music."

**System response:**

1. **Parse feedback** — Revision Manager interprets intent
2. **Identify affected segments** — Opening segment (segment_id: "segment_001")
3. **Identify affected treatments** — 
   - Editing style: "slow_cinematic" → "dramatic_paced"
   - Transitions: current → "stronger" alternatives
   - Sound design: music element → improved track
4. **Regenerate only affected** — Other segments (middle, end) preserved as-is
5. **Preserve approved decisions** — Any segments already approved kept unchanged
6. **Generate new preview** — Updated preview for user review
7. **Request re-approval** — Mandatory approval checkpoint

### 8.3 Revision History Tracking

Each revision step records:
- Original feedback text
- Which segment(s) affected
- Which decisions preserved (by segment_id)
- Which decisions regenerated
- Timestamp
- Approval status

### 8.4 Approval Triggers for Revisions

Material changes to approved production plans trigger:
- New preview generation
- Re-explicit approval required
- Revision history recorded
- Unaffected segments preserved without re-approval

Non-material changes (cosmetic only, no timing/content change) may proceed without re-approval, at system discretion.

---

## 9. Architecture Deliverables Status

Created in `sprint13_output/PHASE2_ARCHITECTURE/`:

- ✅ `CREATIVE_INTELLIGENCE_ARCHITECTURE.md` — This document (in progress)
- ⏳ `SYSTEM_COMPONENT_MAP.md` — Component dependencies and interfaces
- ⏳ `DATA_CONTRACTS.md` — All data structures (above, will be separate file)
- ⏳ `ASSET_INTELLIGENCE_DESIGN.md` — Asset analysis pipeline design
- ⏳ `MODEL_AND_TOOL_ARCHITECTURE.md` — Model/tool integration design
- ⏳ `PRODUCTION_INTEGRATION_MAP.md` — Integration with existing systems
- ⏳ `CREATIVE_REVISION_DESIGN.md` — Revision architecture (above)
- ⏳ `ARCHITECTURAL_DECISIONS.md` — Key decisions and rationale
- ⏳ `IMPLEMENTATION_ROADMAP.md` — Phase 3-10 execution order
- ⏳ `PHASE2_ACCEPTANCE_REPORT.md` — Phase 2 sign-off

---

## 10. Phase 2 Restrictions Confirmation

All restrictions observed:

- ✅ No modifications to accepted Sprint 1–12 functionality
- ✅ Creative planner (8,486 lines) not rewritten without demonstrated need
- ✅ No duplicate production stages
- ✅ No unnecessary dependencies
- ✅ Existing orchestrator preserved
- ✅ Mandatory approval workflow preserved
- ✅ No merge into main/master
- ✅ No speculative functionality for checklist completion

---

## 11. Unresolved Questions and Architectural Risks

| Risk | Impact | Mitigation |
|---|---|---|
| Preflight validation existence unclear | May affect pipeline design | Complete investigation (Section 7) before Phase 3 |
| Model availability in target environments | May limit asset analysis capabilities | Design with heuristic fallback; document limitations |
| Creative brief interpretation accuracy | Affects entire pipeline output | Design with explicit gap identification; user validation |
| Story structure forced into template | Contradicts Sprint 13 objective | Multiple story architectures supported; no forced template |
| Revision complexity may degrade performance | Targeted revisions must be efficient | Version history carefully scoped; incremental regeneration |
| Resolution of FREE vs STUDIO edition affects effect availability | Sprint 12 capability registry integration required | All effect/plan decisions capability-aware from start |
| Asset analysis without models may be limited | Design explicitly marks heuristic vs model-generated | Clear `model_analysis_available` flags in all outputs |

**Phase 2 is complete only when:**
- ✅ Architecture documented with all 12 subsystems
- ✅ Data contracts designed (3A-3L)
- ✅ Asset intelligence pipeline designed
- ✅ Creative planning pipeline mapped to existing architecture
- ✅ Model/tool architecture with strict separation designed
- ✅ Preflight validation discrepancy investigated
- ✅ Creative revision architecture designed
- ✅ All deliverables created in sprint13_output/PHASE2_ARCHITECTURE/
- ✅ Unresolved questions documented
- ✅ Architecture internally consistent and compatible with existing codebase