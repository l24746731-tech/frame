#!/usr/bin/env python3
"""PHASE 5 — Intelligent Cinematic Timeline Engine.

Main engine that orchestrates all sub-engines to convert Phase 4 Creative
Intelligence output into a structured, validated, executable editing
timeline.

Pipeline:
  Creative Plan Input
    -> Shot Placement & Pacing (5D)
    -> Transition Engine (5E)
    -> Multitrack Engine (5F)
    -> Titles/Graphics/Effects Placement (5G)
    -> Timeline Validation (5H)
    -> Export & Interchange (5I)
    -> Production Handoff (5K)
"""

from __future__ import annotations

from pathlib import Path
from typing import Any

from plan_to_timeline import CreativePlanToTimelineConverter
from shot_placement_engine import (
    PACING_PROFILES,
    ShotPlacementEngine,
    ShotPlacementDecision,
)
from transition_engine import TransitionEngine, TransitionPlan
from multitrack_engine import MultitrackEngine
from titles_graphics_effects import TitlesGraphicsEffectsPlacer
from timeline_validator import TimelineValidator, create_timeline_validator
from timeline_exporter import export_all_formats, validate_export, create_timeline_exporter
from timeline_revision import TimelineRevisionEngine, create_timeline_revision_engine
from production_handoff import ProductionHandoff, create_production_handoff
from timeline_contracts import (
    CreativePlanInput,
    ExtendedTimeline,
    ValidationResult,
    VALIDATION_SEVERITY_CRITICAL,
    VALIDATION_SEVERITY_ERROR,
    VALIDATION_SEVERITY_INFO,
    VALIDATION_SEVERITY_WARNING,
    VALIDATION_STATUS_FAIL,
    VALIDATION_STATUS_NOT_APPLICABLE,
    VALIDATION_STATUS_PASS,
    VALIDATION_STATUS_WARNING,
)


class IntelligentCinematicTimelineEngine:
    """Main timeline engine for FRAME Studio.

    Converts Phase 4 Creative Intelligence output into structured,
    validated, executable editing timelines.
    """

    def __init__(
        self,
        fps: float = 30.0,
        resolution: tuple[int, int] = (1920, 1080),
        enable_validation: bool = True,
    ):
        self.fps = fps
        self.resolution = resolution
        self.enable_validation = enable_validation

        # Initialize sub-engines
        self.shot_placement = ShotPlacementEngine()
        self.transition = TransitionEngine(fps=fps)
        self.multitrack = MultitrackEngine(fps=fps)
        self.titles_gfx_fx = TitlesGraphicsEffectsPlacer(fps=fps, resolution=resolution)
        self.validator = create_timeline_validator(fps=fps, resolution=resolution)
        self.revision = create_timeline_revision_engine(fps=fps, resolution=resolution)
        self.handoff = create_production_handoff(fps=fps, resolution=resolution)
        self.exporter = create_timeline_exporter()

    def generate_timeline(
        self,
        creative_plan_input: CreativePlanInput,
        media_catalogue: dict[str, Any] | None = None,
        output_dir: Path | None = None,
    ) -> dict[str, Any]:
        """Generate a complete timeline from a creative plan input.

        This is the main entry point.  It runs the full pipeline:
          1. Convert creative plan to ExtendedTimeline
          2. Apply shot placement and pacing
          3. Plan and place transitions
          4. Build multitrack structure
          5. Place titles, graphics, and effects
          6. Validate timeline
          7. Export to all formats (if output_dir provided)
          8. Prepare production handoff

        Args:
            creative_plan_input: Aggregated Phase 4 Creative Intelligence output.
            output_dir: Optional directory for export artifacts.
            media_catalogue: Asset metadata for validation.

        Returns:
            Result dict with timeline, validation report, exports, and handoff.
        """
        # Step 1: Convert creative plan to timeline
        converter = CreativePlanToTimelineConverter(creative_plan_input)
        timeline = converter.convert()

        # Step 2: Apply shot placement and pacing (refine placements)
        shots = self._extract_shots_from_input(creative_plan_input)
        pacing = creative_plan_input.creative_brief.get("pacing", "moderate")
        story_arc = creative_plan_input.story_structure.get(
            "narrative_structure", {}
        ).get("arc_type", "linear")
        act_breaks = creative_plan_input.story_structure.get(
            "narrative_structure", {}
        ).get("act_breaks", [0.33, 0.66, 1.0])

        decisions = self.shot_placement.place_shots(
            shots,
            creative_plan_input.target_duration,
            story_arc=story_arc,
            act_breaks=act_breaks,
        )
        self.shot_placement.apply_to_timeline(timeline, decisions)

        # Step 3: Plan and place transitions
        effects_plan = creative_plan_input.effects_plan
        transitions = self.transition.plan_transitions(
            timeline.clip_placements,
            effects_plan=effects_plan,
            pacing=pacing,
        )
        self.transition.apply_to_timeline(timeline, transitions)

        # Step 4: Build multitrack structure
        video_tracks, audio_tracks = self.multitrack.build_tracks()
        timeline.video_tracks = video_tracks
        timeline.audio_tracks = audio_tracks
        timeline, video_tracks, audio_tracks = self.multitrack.assign_clips_to_tracks(timeline, timeline.clip_placements)

        # Step 5: Place titles, graphics, and effects
        timeline = self.titles_gfx_fx.place_titles(
            timeline, creative_plan_input.visual_style, creative_plan_input.creative_brief,
            timeline.clip_placements,
        )
        timeline = self.titles_gfx_fx.place_graphics(
            timeline, creative_plan_input.visual_style, timeline.clip_placements,
        )
        timeline = self.titles_gfx_fx.place_effects(
            timeline, creative_plan_input.effects_plan, timeline.clip_placements,
        )

        # Step 6: Validate timeline
        if self.enable_validation:
            validation_report = self.validator.validate_timeline(timeline, media_catalogue)
        else:
            validation_report = None
            timeline.validation_status = "SKIPPED"

        # Step 7: Export (if output_dir provided)
        exports = {}
        export_validations = {}
        if output_dir:
            exports = export_all_formats(timeline, output_dir)
            for fmt, path in exports.items():
                if fmt == "all":
                    continue
                export_validations[fmt] = validate_export(timeline, path, fmt)

        # Step 8: Prepare production handoff
        handoff = self.handoff.prepare_handoff(timeline, output_dir or Path("./handoff"), media_catalogue)

        return {
            "timeline": timeline,
            "timeline_id": timeline.timeline_id,
            "validation_report": validation_report.model_dump() if validation_report else None,
            "validation_status": timeline.validation_status,
            "is_valid": timeline.is_valid,
            "source_limited": timeline.source_limited,
            "source_limited_note": timeline.source_limited_note,
            "exports": exports,
            "export_validations": export_validations,
            "handoff": handoff,
            "revision_engine": self.revision,
        }

    def revise_timeline(
        self,
        timeline: ExtendedTimeline,
        feedback: str,
        media_catalogue: dict[str, Any] | None = None,
    ) -> dict[str, Any]:
        """Apply a targeted revision to an existing timeline.

        Args:
            timeline: The timeline to revise.
            feedback: Natural-language revision feedback.
            media_catalogue: Asset metadata for revalidation.

        Returns:
            Result dict with revised timeline and revision record.
        """
        revised, history = self.revision.apply_revision(
            timeline, feedback, validator=self.validator if self.enable_validation else None
        )

        # Re-export if needed
        validation_report = None
        if self.enable_validation:
            validation_report = self.validator.validate_timeline(revised, media_catalogue)

        return {
            "revised_timeline": revised,
            "revision_record": history[-1].model_dump() if history else None,
            "revision_history": history,
            "validation_report": validation_report.model_dump() if validation_report else None,
            "validation_passed": history[-1].validation_passed if history else False,
        }

    def _extract_shots_from_input(
        self,
        input_data: CreativePlanInput,
    ) -> list[dict[str, Any]]:
        """Extract shot list from creative plan input."""
        # Use the converter's extraction logic
        converter = CreativePlanToTimelineConverter(input_data)
        return converter._extract_shots()

    def get_pacing_profiles(self) -> dict[str, Any]:
        """Return available pacing profiles."""
        return {
            name: {
                "name": profile.name,
                "base_shot_duration": profile.base_shot_duration,
                "min_shot_duration": profile.min_shot_duration,
                "max_shot_duration": profile.max_shot_duration,
                "transition_preference": profile.transition_preference,
                "importance_weight": profile.importance_weight,
                "climax_multiplier": profile.climax_multiplier,
                "opening_multiplier": profile.opening_multiplier,
            }
            for name, profile in PACING_PROFILES.items()
        }


def create_timeline_engine(
    fps: float = 30.0,
    resolution: tuple[int, int] = (1920, 1080),
    enable_validation: bool = True,
) -> IntelligentCinematicTimelineEngine:
    """Factory function for creating the timeline engine."""
    return IntelligentCinematicTimelineEngine(
        fps=fps,
        resolution=resolution,
        enable_validation=enable_validation,
    )
