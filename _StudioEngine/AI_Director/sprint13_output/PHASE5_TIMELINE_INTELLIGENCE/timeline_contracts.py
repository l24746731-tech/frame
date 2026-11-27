#!/usr/bin/env python3
"""PHASE 5B — Timeline Data Contracts.

Extends the existing Sprint 11 timeline model (src/aidirector/timeline/model.py)
with multitrack structure, frame-based timing, keyframes, audio automation,
validation results, and SOURCE_LIMITED reporting.

All timeline objects are pydantic BaseModels: serializable and persistable.
Frame-based timing is used internally to avoid floating-point inaccuracies.
"""

from __future__ import annotations

from enum import Enum
from fractions import Fraction
from pathlib import Path
from typing import Any, Optional

from pydantic import BaseModel, Field, field_validator

# ---------------------------------------------------------------------------
# Frame / Timecode utilities
# ---------------------------------------------------------------------------


class FrameTime:
    """Frame-based time representation to avoid float inaccuracies.

    Stores time as an integer number of frames at a given rate.  Supports
    conversion to/from seconds and timecode strings.
    """

    def __init__(self, frames: int, fps: float):
        self.frames = frames
        self.fps = fps

    @classmethod
    def from_seconds(cls, seconds: float, fps: float) -> "FrameTime":
        return cls(round(seconds * fps), fps)

    @classmethod
    def from_timecode(cls, timecode: str, fps: float) -> "FrameTime":
        """Parse HH:MM:SS:FF timecode."""
        parts = timecode.strip().split(":")
        if len(parts) != 4:
            raise ValueError(f"Invalid timecode: {timecode}")
        hours, minutes, seconds, frames = (int(p) for p in parts)
        total_frames = ((hours * 60 + minutes) * 60 + seconds) * round(fps) + frames
        return cls(total_frames, fps)

    def to_seconds(self) -> float:
        return self.frames / self.fps

    def to_timecode(self, drop_frame: bool = False) -> str:
        fps_int = round(self.fps)
        total = self.frames
        frames = total % fps_int
        total_seconds = total // fps_int
        secs = total_seconds % 60
        minutes = (total_seconds // 60) % 60
        hours = total_seconds // 3600
        return f"{hours:02d}:{minutes:02d}:{secs:02d}:{frames:02d}"

    def __add__(self, other: "FrameTime") -> "FrameTime":
        if self.fps != other.fps:
            raise ValueError("Cannot add FrameTimes with different fps")
        return FrameTime(self.frames + other.frames, self.fps)

    def __sub__(self, other: "FrameTime") -> "FrameTime":
        if self.fps != other.fps:
            raise ValueError("Cannot subtract FrameTimes with different fps")
        return FrameTime(self.frames - other.frames, self.fps)

    def __eq__(self, other: object) -> bool:
        if not isinstance(other, FrameTime):
            return NotImplemented
        return self.frames == other.frames and self.fps == other.fps

    def __repr__(self) -> str:
        return f"FrameTime(frames={self.frames}, fps={self.fps}, tc={self.to_timecode()})"


# ---------------------------------------------------------------------------
# Validation result model
# ---------------------------------------------------------------------------


# Validation severity levels (string constants)
VALIDATION_SEVERITY_INFO = "info"
VALIDATION_SEVERITY_WARNING = "warning"
VALIDATION_SEVERITY_ERROR = "error"
VALIDATION_SEVERITY_CRITICAL = "critical"

# Validation status values (string constants)
VALIDATION_STATUS_PASS = "PASS"
VALIDATION_STATUS_WARNING = "WARNING"
VALIDATION_STATUS_FAIL = "FAIL"
VALIDATION_STATUS_NOT_APPLICABLE = "NOT_APPLICABLE"


def _validate_severity(v: str) -> str:
    allowed = {"info", "warning", "error", "critical"}
    if v not in allowed:
        raise ValueError(f"Invalid severity: {v}. Must be one of {allowed}")
    return v


def _validate_status(v: str) -> str:
    allowed = {"PASS", "WARNING", "FAIL", "NOT_APPLICABLE"}
    if v not in allowed:
        raise ValueError(f"Invalid status: {v}. Must be one of {allowed}")
    return v


class ValidationResult(BaseModel):
    """A single validation check result."""

    check_name: str
    status: str  # PASS, WARNING, FAIL, NOT_APPLICABLE
    severity: str  # info, warning, error, critical
    evidence: str = ""
    explanation: str = ""
    suggested_correction: str = ""

    @field_validator("status")
    @classmethod
    def _validate_status(cls, v: str) -> str:
        return _validate_status(v)

    @field_validator("severity")
    @classmethod
    def _validate_severity(cls, v: str) -> str:
        return _validate_severity(v)


class TimelineValidationReport(BaseModel):
    """Complete validation report for a timeline."""

    timeline_id: str
    overall_status: str = VALIDATION_STATUS_PASS
    results: list[ValidationResult] = Field(default_factory=list)
    source_limited: bool = False
    source_limited_note: str = ""

    def add_result(self, result: ValidationResult) -> None:
        self.results.append(result)
        if result.status == VALIDATION_STATUS_FAIL:
            self.overall_status = VALIDATION_STATUS_FAIL
        elif result.status == VALIDATION_STATUS_WARNING and self.overall_status == VALIDATION_STATUS_PASS:
            self.overall_status = VALIDATION_STATUS_WARNING

    @property
    def has_errors(self) -> bool:
        return any(r.status == VALIDATION_STATUS_FAIL for r in self.results)

    @property
    def has_warnings(self) -> bool:
        return any(r.status == VALIDATION_STATUS_WARNING for r in self.results)


# ---------------------------------------------------------------------------
# Effect placement model
# ---------------------------------------------------------------------------


# Effect placement status values (string constants)
EFFECT_STATUS_PLANNED = "PLANNED"
EFFECT_STATUS_AVAILABLE = "AVAILABLE"
EFFECT_STATUS_EXECUTED = "EXECUTED"
EFFECT_STATUS_FAILED = "FAILED"
EFFECT_STATUS_FALLBACK_APPLIED = "FALLBACK_APPLIED"


class EffectPlacement(BaseModel):
    """A visual effect applied to a timeline element."""

    effect_id: str
    effect_type: str  # film_grain, glow, vignette, colour_grade, motion_blur, etc.
    target_type: str  # clip, track, timeline
    target_id: str  # clip index or track name
    start_frame: int
    end_frame: int
    parameters: dict[str, Any] = Field(default_factory=dict)
    required_capability: str = ""
    execution_method: str = ""
    fallback: str = ""
    processing_cost: str = "medium"
    status: str = EFFECT_STATUS_PLANNED


# ---------------------------------------------------------------------------
# Track and clip placement models
# ---------------------------------------------------------------------------


# Track type values (string constants)
TRACK_TYPE_VIDEO = "video"
TRACK_TYPE_AUDIO = "audio"


class TimelineTrack(BaseModel):
    """A single video or audio track."""

    track_id: str  # e.g. "V1", "A2"
    track_type: str  # "video" or "audio"
    name: str = ""
    clips: list[dict] = Field(default_factory=list)  # lightweight clip refs


class TimelineClipPlacement(BaseModel):
    """A clip placed on the timeline with full placement metadata."""

    clip_index: int
    segment_id: str
    # Media references
    original_path: str
    proxy_path: Optional[str] = None
    # Source time range (in source-file seconds)
    source_in: float
    source_out: float
    # Timeline position (in seconds on timeline)
    timeline_start: float
    # Story metadata
    story_beat: str = ""
    reason: str = ""
    priority: str = "recommended"  # mandatory, recommended, optional, experimental
    # Playback
    playback_speed: float = 1.0
    # Track assignment
    track_id: str = "V1"
    # Transition at the start of this clip
    transition_type: str = "cut"
    transition_duration: float = 0.0
    # Caption / title
    caption_text: str = ""
    caption_duration: float = 0.0
    # Audio
    audio_mode: str = "original"  # original, muted, ducked
    audio_gain_db: float = 0.0
    # Effects applied to this clip
    effects: list[EffectPlacement] = Field(default_factory=list)

    @property
    def duration(self) -> float:
        return self.source_out - self.source_in

    @property
    def timeline_end(self) -> float:
        return self.timeline_start + self.duration

    @property
    def is_valid(self) -> bool:
        return self.source_out > self.source_in and self.timeline_start >= 0


# ---------------------------------------------------------------------------
# Audio placement model
# ---------------------------------------------------------------------------


class AudioPlacement(BaseModel):
    """An audio element placed on the timeline."""

    track_id: str  # e.g. "A2"
    audio_type: str  # music, ambience, sfx, voiceover, original
    source_path: str
    source_in: float = 0.0
    source_out: float = 0.0
    timeline_start: float = 0.0
    timeline_duration: float = 0.0
    volume: float = 1.0
    fade_in: float = 0.0
    fade_out: float = 0.0
    ducking: bool = False
    sync_reference: str = ""  # clip index or timeline time to sync to


# ---------------------------------------------------------------------------
# Extended timeline model (multitrack)
# ---------------------------------------------------------------------------


class ExtendedTimeline(BaseModel):
    """Complete multitask timeline structure.

    Extends the Sprint 11 Timeline model with multitrack support,
    keyframes, audio automation, validation results, and SOURCE_LIMITED
    reporting.  All fields are serializable via model_dump()/model_dump_json().
    """

    timeline_id: str
    project_id: str
    name: str = "AI Director Timeline"
    # Settings
    resolution_width: int = 1920
    resolution_height: int = 1080
    frame_rate: float = 30.0
    aspect_ratio: str = "16:9"
    # Timing
    duration: float = 0.0
    target_duration: float = 0.0
    actual_duration: float = 0.0
    source_limited: bool = False
    source_limited_note: str = ""
    # Tracks
    video_tracks: list[TimelineTrack] = Field(default_factory=list)
    audio_tracks: list[TimelineTrack] = Field(default_factory=list)
    # Clip placements (flat list for export compatibility)
    clip_placements: list[TimelineClipPlacement] = Field(default_factory=list)
    # Audio placements
    audio_placements: list[AudioPlacement] = Field(default_factory=list)
    # Transitions
    transitions: list[dict] = Field(default_factory=list)
    # Titles / graphics
    titles: list[dict] = Field(default_factory=list)
    # Effects
    effects: list[EffectPlacement] = Field(default_factory=list)
    # Keyframes
    keyframes: list[dict] = Field(default_factory=list)
    # Audio automation
    audio_automation: list[dict] = Field(default_factory=list)
    # Validation
    validation_report: Optional[TimelineValidationReport] = None
    validation_status: str = "PENDING"  # PENDING, PASSED, FAILED, NEEDS_REVIEW
    # Metadata
    creative_brief_id: str = ""
    story_structure_id: str = ""
    generation_method: str = "timeline_engine"
    created_at: str = ""

    def model_dump_frames(self) -> dict[str, Any]:
        """Return a frame-accurate representation using FrameTime."""
        fps = self.frame_rate
        return {
            "timeline_id": self.timeline_id,
            "frame_rate": fps,
            "duration_frames": round(self.duration * fps),
            "target_duration_frames": round(self.target_duration * fps),
            "actual_duration_frames": round(self.actual_duration * fps),
            "clips": [
                {
                    "clip_index": c.clip_index,
                    "segment_id": c.segment_id,
                    "source_in_frame": round(c.source_in * fps),
                    "source_out_frame": round(c.source_out * fps),
                    "timeline_start_frame": round(c.timeline_start * fps),
                    "duration_frames": round(c.duration * fps),
                    "track_id": c.track_id,
                    "transition_type": c.transition_type,
                    "transition_duration_frames": round(c.transition_duration * fps),
                }
                for c in self.clip_placements
            ],
        }

    def add_validation_result(self, result: ValidationResult) -> None:
        if self.validation_report is None:
            self.validation_report = TimelineValidationReport(timeline_id=self.timeline_id)
        self.validation_report.add_result(result)
        self.validation_status = self.validation_report.overall_status.value

    @property
    def is_valid(self) -> bool:
        return (
            self.validation_status in ("PASSED", "PENDING")
            and self.validation_report is not None
            and not self.validation_report.has_errors
        )

    def to_dict(self) -> dict[str, Any]:
        return self.model_dump()

    def to_json(self) -> str:
        return self.model_dump_json(indent=2)


# ---------------------------------------------------------------------------
# Creative plan input model
# ---------------------------------------------------------------------------


class CreativePlanInput(BaseModel):
    """Input to the timeline generation pipeline (aggregates Phase 4 outputs)."""

    creative_brief: dict[str, Any]
    story_structure: dict[str, Any]
    shot_selection: dict[str, Any]
    cinematic_direction: dict[str, Any]
    visual_style: dict[str, Any]
    effects_plan: dict[str, Any]
    sound_design_plan: dict[str, Any]
    media_catalogue: dict[str, Any]  # asset_id -> metadata
    target_duration: float = 60.0
    profile: str = "cinematic_travel"
    fps: float = 30.0
    resolution: tuple[int, int] = (1920, 1080)
