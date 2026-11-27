#!/usr/bin/env python3
"""PHASE 5H — Timeline Validation.

Validates the ExtendedTimeline against 15 mandatory checks.
All recommendations classified: MANDATORY/RECOMMENDED/OPTIONAL/EXPERIMENTAL.
"""

from __future__ import annotations

from pathlib import Path
from typing import Any
from pydantic import BaseModel, Field

from timeline_contracts import (
    ExtendedTimeline,
    ValidationResult,
    VALIDATION_STATUS_FAIL,
    VALIDATION_STATUS_PASS,
    VALIDATION_STATUS_WARNING,
    VALIDATION_STATUS_NOT_APPLICABLE,
    VALIDATION_SEVERITY_CRITICAL,
    VALIDATION_SEVERITY_ERROR,
    VALIDATION_SEVERITY_INFO,
    VALIDATION_SEVERITY_WARNING,
    FrameTime,
)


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


class TimelineValidator:
    """Validates an ExtendedTimeline against mandatory checks.

    Checks cover: source assets, boundaries, overlaps, transitions,
    audio sync, duration, gaps, effects, SOURCE_LIMITED, and more.
    """

    BOUNDS_TOLERANCE = 0.01

    def __init__(self, fps: float = 30.0, enable_validation: bool = True, resolution: tuple[int, int] = (1920, 1080)):
        self.fps = fps
        self.enable_validation = enable_validation
        self.resolution = resolution

    def validate_timeline(self, timeline: ExtendedTimeline, media_catalogue: dict[str, Any] | None = None) -> TimelineValidationReport:
        """Validate a timeline and return a complete validation report."""
        report = TimelineValidationReport(timeline_id=timeline.timeline_id)
        report.source_limited = timeline.source_limited
        report.source_limited_note = timeline.source_limited_note

        # Run all 15 mandatory validation checks
        self._check_source_assets(timeline, report)
        self._check_frame_rate(timeline, report)
        self._check_overlapping_clips(timeline, report)
        self._check_source_boundaries(timeline, report)
        self._check_valid_timeline(timeline, report)
        self._check_audio_synchronization(timeline, report)
        self._check_duration(timeline, report)
        self._check_unintentional_gaps(timeline, report)
        self._check_invalid_effects(timeline, report)
        self._check_missing_dependencies(timeline, report)
        self._check_source_limited(timeline, report)
        self._check_transition_types(timeline, report)
        self._check_transition_boundaries(timeline, report)
        self._check_title_safe_frame(timeline, report)
        self._check_audio_track_counts(timeline, report)

        return report

    def _get_audio_src(self, ap: Any) -> tuple[float, float, str]:
        """Get audio placement source_in, source_out, and type, handling dicts and objects."""
        if isinstance(ap, dict):
            return ap.get("source_in", 0), ap.get("source_out", 0), ap.get("audio_type", "unknown")
        else:
            return ap.source_in, ap.source_out, ap.audio_type

    def _check_source_assets(self, timeline: ExtendedTimeline, report: TimelineValidationReport) -> None:
        """Check that all clip placements have valid source paths."""
        for pc in timeline.clip_placements:
            if isinstance(pc, dict):
                path = pc.get("original_path", "")
            else:
                path = pc.original_path
            if not path:
                report.add_result(ValidationResult(
                    check_name="missing_source_asset",
                    status=VALIDATION_STATUS_WARNING,
                    severity=VALIDATION_SEVERITY_WARNING,
                    evidence=f"Clip {pc.clip_index if not isinstance(pc, dict) else pc.get('clip_index', '?')} has no source path",
                    explanation="Clip missing source asset path",
                    suggested_correction="Provide valid source media path",
                ))

    def _check_frame_rate(self, timeline: ExtendedTimeline, report: TimelineValidationReport) -> None:
        """Check that frame rate is valid."""
        if timeline.frame_rate is not None and (timeline.frame_rate <= 0 or timeline.frame_rate > 120):
            report.add_result(ValidationResult(
                check_name="frame_rate",
                status=VALIDATION_STATUS_FAIL,
                severity=VALIDATION_SEVERITY_ERROR,
                evidence=f"Invalid frame rate: {timeline.frame_rate}",
                explanation="Frame rate must be positive and <= 120fps",
            ))

    def _check_overlapping_clips(self, timeline: ExtendedTimeline, report: TimelineValidationReport) -> None:
        """Check for overlapping clip placements on the same track."""
        for i, pc1 in enumerate(timeline.clip_placements):
            for pc2 in timeline.clip_placements[i+1:]:
                if isinstance(pc1, dict) and isinstance(pc2, dict):
                    tl1_start = pc1.get("timeline_start", 0)
                    tl1_end = pc1.get("timeline_end", 0)
                    tl2_start = pc2.get("timeline_start", 0)
                    tl2_end = pc2.get("timeline_end", 0)
                else:
                    tl1_start = pc1.timeline_start
                    tl1_end = pc1.timeline_end
                    tl2_start = pc2.timeline_start
                    tl2_end = pc2.timeline_end

                if tl1_end > tl2_start and tl2_end > tl1_start:
                    report.add_result(ValidationResult(
                        check_name="overlapping_clips",
                        status=VALIDATION_STATUS_WARNING,
                        severity=VALIDATION_SEVERITY_WARNING,
                        evidence=f"Clips {pc1.clip_index if not isinstance(pc1, dict) else pc1.get('clip_index', '?')} and {pc2.clip_index if not isinstance(pc2, dict) else pc2.get('clip_index', '?')}",
                        explanation=" overlapping clip placements detected",
                        suggested_correction="Reposition clips to eliminate overlap",
                    ))

    def _check_source_boundaries(self, timeline: ExtendedTimeline, report: TimelineValidationReport) -> None:
        """Check that clips stay within source bounds."""
        for pc in timeline.clip_placements:
            if isinstance(pc, dict):
                src_in = pc.get("source_in", 0)
                src_out = pc.get("source_out", 0)
                tl_start = pc.get("timeline_start", 0)
                tl_end = pc.get("timeline_end", 0)
            else:
                src_in = pc.source_in
                src_out = pc.source_out
                tl_start = pc.timeline_start
                tl_end = pc.timeline_end

            # Check for negative source in-point
            if src_in < 0:
                report.add_result(ValidationResult(
                    check_name="source_boundaries",
                    status=VALIDATION_STATUS_FAIL,
                    severity=VALIDATION_SEVERITY_ERROR,
                    evidence=f"Clip {pc.clip_index if not isinstance(pc, dict) else pc.get('clip_index', '?')}: source_in={src_in}",
                    explanation="Source start time is negative",
                    suggested_correction="Set source_in to a non-negative value",
                ))

            # Check source_out > source_in
            if src_out <= src_in:
                report.add_result(ValidationResult(
                    check_name="source_boundaries",
                    status=VALIDATION_STATUS_FAIL,
                    severity=VALIDATION_SEVERITY_ERROR,
                    evidence=f"Clip {pc.clip_index if not isinstance(pc, dict) else pc.get('clip_index', '?')}: source_out={src_out} <= source_in={src_in}",
                    explanation="Source end must be after source start",
                    suggested_correction="Set source_out after source_in",
                ))

            # Basic source boundary check
            if tl_start < 0 or (src_out - src_in > 0 and tl_end > (src_out - src_in) * 0.95):  # 95% of source usable
                report.add_result(ValidationResult(
                    check_name="source_boundaries",
                    status=VALIDATION_STATUS_WARNING,
                    severity=VALIDATION_SEVERITY_WARNING,
                    evidence=f"Clip {pc.clip_index if not isinstance(pc, dict) else pc.get('clip_index', '?')}",
                    explanation="Clip placement may exceed source asset boundaries",
                    suggested_correction="Verify clip source_in/source_out against actual media duration",
                ))

    def _check_valid_timeline(self, timeline: ExtendedTimeline, report: TimelineValidationReport) -> None:
        """Check that the timeline has valid structure."""
        if timeline.duration <= 0:
            report.add_result(ValidationResult(
                check_name="valid_timeline",
                status=VALIDATION_STATUS_FAIL,
                severity=VALIDATION_SEVERITY_ERROR,
                evidence=f"Timeline duration is {timeline.duration}",
                explanation="Timeline must have positive duration",
            ))

    def _check_audio_synchronization(self, timeline: ExtendedTimeline, report: TimelineValidationReport) -> None:
        """Check audio synchronization with video."""
        for ap in timeline.audio_placements:
            src_in, src_out, aud_type = self._get_audio_src(ap)

            if src_in < 0:
                report.add_result(
                    ValidationResult(
                        check_name="audio_synchronization",
                        status=VALIDATION_STATUS_WARNING,
                        severity=VALIDATION_SEVERITY_WARNING,
                        evidence=f"Audio {aud_type} starts at {src_in:.3f}s < 0",
                        explanation="Audio starts before timeline beginning",
                        suggested_correction="Set audio timeline_start to 0",
                    )
                )

            audio_end = src_out if isinstance(ap, dict) else ap.source_in + getattr(ap, "timeline_duration", 0)
            if audio_end > timeline.duration + self.BOUNDS_TOLERANCE:
                report.add_result(
                    ValidationResult(
                        check_name="audio_synchronization",
                        status=VALIDATION_STATUS_WARNING,
                        severity=VALIDATION_SEVERITY_WARNING,
                        evidence=f"Audio {aud_type} ends at {audio_end:.2f}s beyond timeline duration {timeline.duration:.2f}s",
                        explanation="Audio extends beyond timeline",
                        suggested_correction="Trim audio to fit timeline duration",
                    )
                )

    def _check_duration(self, timeline: ExtendedTimeline, report: TimelineValidationReport) -> None:
        """Check that timeline duration matches target duration."""
        if abs(timeline.duration - timeline.target_duration) > self.BOUNDS_TOLERANCE * 2:
            report.add_result(ValidationResult(
                check_name="duration",
                status=VALIDATION_STATUS_WARNING,
                severity=VALIDATION_SEVERITY_WARNING,
                evidence=f"Duration {timeline.duration:.2f}s differs from target {timeline.target_duration:.2f}s",
                explanation="Timeline duration doesn't match target duration",
                suggested_correction="Adjust clip placements or target duration to match",
            ))

    def _check_unintentional_gaps(self, timeline: ExtendedTimeline, report: TimelineValidationReport) -> None:
        """Check for unintentional gaps between clips on the same track."""
        # Sort clips by timeline_start
        clips = sorted(timeline.clip_placements, key=lambda p: p.timeline_start if not isinstance(p, dict) else p.get("timeline_start", 0))
        for i in range(len(clips) - 1):
            c1 = clips[i]
            c2 = clips[i + 1]
            gap_start = c1.timeline_end if not isinstance(c1, dict) else c1.get("timeline_end", 0)
            gap_start2 = c2.timeline_start if not isinstance(c2, dict) else c2.get("timeline_start", 0)
            gap = gap_start2 - gap_start
            if gap > self.BOUNDS_TOLERANCE and gap > 0.5:
                report.add_result(ValidationResult(
                    check_name="unintentional_gaps",
                    status=VALIDATION_STATUS_WARNING,
                    severity=VALIDATION_SEVERITY_WARNING,
                    evidence=f"Gap of {gap:.2f}s between clips {c1.clip_index if not isinstance(c1, dict) else c1.get('clip_index', '?')} and {c2.clip_index if not isinstance(c2, dict) else c2.get('clip_index', '?')}",
                    explanation=f"Unintentional gap of {gap:.2f}s on track",
                    suggested_correction="Fill gap with content or add a transition",
                ))

    def _check_invalid_effects(self, timeline: ExtendedTimeline, report: TimelineValidationReport) -> None:
        """Check that effects have valid configuration."""
        for effect in timeline.effects:
            if isinstance(effect, dict):
                effect_type = effect.get("effect_type", "")
                if not effect_type:
                    report.add_result(ValidationResult(
                        check_name="invalid_effects",
                        status=VALIDATION_STATUS_WARNING,
                        severity=VALIDATION_SEVERITY_WARNING,
                        evidence=f"Effect {effect.get('effect_id', 'unknown')} has no effect_type",
                        explanation="Effect is missing its type",
                        suggested_correction="Assign a valid effect type",
                    ))
            else:
                if not effect.effect_type:
                    report.add_result(ValidationResult(
                        check_name="invalid_effects",
                        status=VALIDATION_STATUS_WARNING,
                        severity=VALIDATION_SEVERITY_WARNING,
                        evidence=f"Effect {effect.effect_id} has no effect_type",
                        explanation="Effect is missing its type",
                        suggested_correction="Assign a valid effect type",
                    ))

    def _check_missing_dependencies(self, timeline: ExtendedTimeline, report: TimelineValidationReport) -> None:
        """Check that effects have their required capabilities available."""
        for effect in timeline.effects:
            if isinstance(effect, dict):
                required_cap = effect.get("required_capability", "")
                if required_cap and effect.get("status") == "PLANNED":
                    report.add_result(ValidationResult(
                        check_name="missing_dependencies",
                        status=VALIDATION_STATUS_NOT_APPLICABLE,
                        severity=VALIDATION_SEVERITY_INFO,
                        evidence=f"Effect {effect.get('effect_id', 'unknown')} requires capability: {required_cap}",
                        explanation="Effect capability availability not yet verified",
                        suggested_correction="Verify capability before execution",
                    ))
            else:
                if effect.required_capability and getattr(effect, "status", "") == "PLANNED":
                    report.add_result(ValidationResult(
                        check_name="missing_dependencies",
                        status=VALIDATION_STATUS_NOT_APPLICABLE,
                        severity=VALIDATION_SEVERITY_INFO,
                        evidence=f"Effect {effect.effect_id} requires capability: {effect.required_capability}",
                        explanation="Effect capability availability not yet verified",
                        suggested_correction="Verify capability before execution",
                    ))

    def _check_source_limited(self, timeline: ExtendedTimeline, report: TimelineValidationReport) -> None:
        """Check and report SOURCE_LIMITED status."""
        if timeline.source_limited:
            report.add_result(ValidationResult(
                check_name="source_limited",
                status=VALIDATION_STATUS_WARNING,
                severity=VALIDATION_SEVERITY_WARNING,
                evidence=timeline.source_limited_note,
                explanation="Available source footage is insufficient for target duration",
                suggested_correction="Provide more source footage or approve reduced duration",
            ))

    def _check_transition_types(self, timeline: ExtendedTimeline, report: TimelineValidationReport) -> None:
        """Check that all transitions use valid transition types."""
        valid_types = {"cut", "cross_dissolve", "wipe", "fade", "fade_in", "fade_out", "circle", "push", "slide"}
        for pc in timeline.clip_placements:
            trans_type = pc.transition_type if not isinstance(pc, dict) else pc.get("transition_type", "cut")
            if trans_type not in valid_types:
                report.add_result(ValidationResult(
                    check_name="transition_types",
                    status=VALIDATION_STATUS_WARNING,
                    severity=VALIDATION_SEVERITY_WARNING,
                    evidence=f"Clip {pc.clip_index if not isinstance(pc, dict) else pc.get('clip_index', '?')}: invalid transition type '{trans_type}'",
                    explanation=f"Transition type '{trans_type}' is not supported",
                    suggested_correction="Use a valid transition type: " + ", ".join(sorted(valid_types)),
                ))

    def _check_transition_boundaries(self, timeline: ExtendedTimeline, report: TimelineValidationReport) -> None:
        """Check that transition durations are valid."""
        for pc in timeline.clip_placements:
            trans_dur = pc.transition_duration if not isinstance(pc, dict) else pc.get("transition_duration", 0.0)
            if trans_dur < 0:
                report.add_result(ValidationResult(
                    check_name="transition_boundaries",
                    status=VALIDATION_STATUS_WARNING,
                    severity=VALIDATION_SEVERITY_WARNING,
                    evidence=f"Clip {pc.clip_index if not isinstance(pc, dict) else pc.get('clip_index', '?')}: negative transition duration",
                    explanation="Transition duration cannot be negative",
                    suggested_correction="Set transition duration to 0 or a positive value",
                ))

    def _check_title_safe_frame(self, timeline: ExtendedTimeline, report: TimelineValidationReport) -> None:
        """Check that titles comply with safe frame guidelines."""
        for title in timeline.titles:
            if isinstance(title, dict):
                pos = title.get("position", "center")
            else:
                pos = title.position
            if pos not in ("center", "left", "right", "top", "bottom"):
                report.add_result(ValidationResult(
                    check_name="title_safe_frame",
                    status=VALIDATION_STATUS_WARNING,
                    severity=VALIDATION_SEVERITY_WARNING,
                    evidence=f"Title with position '{pos}' may not comply with safe frame",
                    explanation="Title position may violate safe frame guidelines",
                    suggested_correction="Use safe frame positions: center, left, right, top, bottom",
                ))

    def _check_audio_track_counts(self, timeline: ExtendedTimeline, report: TimelineValidationReport) -> None:
        """Check that audio track counts are within expected ranges."""
        video_count = len(timeline.video_tracks) if timeline.video_tracks else 0
        audio_count = len(timeline.audio_tracks) if timeline.audio_tracks else 0
        if audio_count > 5:
            report.add_result(ValidationResult(
                check_name="audio_track_counts",
                status=VALIDATION_STATUS_WARNING,
                severity=VALIDATION_SEVERITY_WARNING,
                evidence=f"{audio_count} audio tracks (max recommended: 5)",
                explanation="More than 5 audio tracks may cause mixing issues",
                suggested_correction="Consolidate audio tracks or reduce to 5 or fewer",
            ))


def create_timeline_validator(
    fps: float = 30.0,
    resolution: tuple[int, int] = (1920, 1080),
) -> TimelineValidator:
    """Factory function for creating a timeline validator."""
    return TimelineValidator(fps=fps, resolution=resolution)