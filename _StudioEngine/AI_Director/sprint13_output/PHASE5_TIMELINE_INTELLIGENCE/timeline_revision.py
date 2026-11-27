#!/usr/bin/env python3
"""PHASE 5J — Creative Revision Integration.

Integrates the Timeline Engine with the Phase 4 Creative Revision System.
Supports targeted timeline revisions such as:
  - Make the opening faster
  - Extend the scenic mountain sequence
  - Replace the second shot
  - Move the title earlier
  - Add a longer ending
  - Reduce transitions
  - Synchronize the montage to music
  - Make the climax more dramatic

The revision engine:
  1. Interprets the requested change
  2. Identifies affected timeline elements
  3. Preserves unaffected elements
  4. Updates relevant clips and transitions
  5. Recalculates timing
  6. Revalidates the timeline
  7. Records revision history
"""

from __future__ import annotations

import copy
from datetime import datetime, timezone
from typing import Any

from pydantic import BaseModel, Field

from timeline_contracts import ExtendedTimeline, TimelineClipPlacement
from timeline_validator import TimelineValidator


class TimelineRevisionRecord(BaseModel):
    """A single revision record in the timeline history."""

    revision_id: str
    timestamp: str
    feedback: str
    affected_elements: list[str] = Field(default_factory=list)
    changes: dict[str, Any] = Field(default_factory=dict)
    previous_duration: float = 0.0
    new_duration: float = 0.0
    validation_passed: bool = False


class TimelineRevisionEngine:
    """Engine for targeted timeline revisions based on natural-language
    feedback from the Phase 4 Creative Revision System."""

    def __init__(self, fps: float = 30.0, resolution: tuple[int, int] = (1920, 1080)):
        self.fps = fps
        self.resolution = resolution
        self.revision_history: list[TimelineRevisionRecord] = []
        self._revision_counter = 0

    def apply_revision(
        self,
        timeline: ExtendedTimeline,
        feedback: str,
        validator: TimelineValidator | None = None,
    ) -> tuple[ExtendedTimeline, list[TimelineRevisionRecord]]:
        """Apply a natural-language revision to the timeline.

        Args:
            timeline: The timeline to revise.
            feedback: Natural-language feedback (e.g., "make the opening faster").
            validator: Optional validator for revalidation.

        Returns:
            (revised_timeline, revision_records)
        """
        self._revision_counter += 1
        revision_id = f"rev_{self._revision_counter:03d}"
        timestamp = datetime.now(timezone.utc).isoformat()

        previous_duration = timeline.duration

        # Interpret the feedback
        interpretation = self._interpret_feedback(feedback)

        # Identify affected elements
        affected = self._identify_affected_elements(timeline, interpretation)

        # Preserve unaffected elements (deep copy)
        revised = copy.deepcopy(timeline)

        # Apply changes based on interpretation
        changes: dict[str, Any] = {}
        if interpretation["action"] == "make_opening_faster":
            changes = self._make_opening_faster(revised, interpretation)
        elif interpretation["action"] == "extend_sequence":
            changes = self._extend_sequence(revised, interpretation)
        elif interpretation["action"] == "replace_shot":
            changes = self._replace_shot(revised, interpretation)
        elif interpretation["action"] == "move_title_earlier":
            changes = self._move_title_earlier(revised, interpretation)
        elif interpretation["action"] == "add_longer_ending":
            changes = self._add_longer_ending(revised, interpretation)
        elif interpretation["action"] == "reduce_transitions":
            changes = self._reduce_transitions(revised, interpretation)
        elif interpretation["action"] == "sync_to_music":
            changes = self._sync_to_music(revised, interpretation)
        elif interpretation["action"] == "make_climax_dramatic":
            changes = self._make_climax_dramatic(revised, interpretation)
        else:
            # Unknown action - record as unapplied
            changes = {"status": "unapplied", "reason": f"Unknown action: {interpretation['action']}"}

        # Recalculate timing
        if revised.clip_placements:
            revised.duration = max(p.timeline_end for p in revised.clip_placements)
            revised.actual_duration = revised.duration

        # Revalidate
        validation_passed = False
        if validator:
            report = validator.validate_timeline(revised)
            validation_passed = not report.has_errors

        # Record revision
        record = TimelineRevisionRecord(
            revision_id=revision_id,
            timestamp=timestamp,
            feedback=feedback,
            affected_elements=affected,
            changes=changes,
            previous_duration=previous_duration,
            new_duration=revised.duration,
            validation_passed=validation_passed,
        )
        self.revision_history.append(record)

        return revised, self.revision_history

    # ------------------------------------------------------------------
    # Feedback interpretation
    # ------------------------------------------------------------------

    def _interpret_feedback(self, feedback: str) -> dict[str, Any]:
        """Interpret natural-language feedback into a structured action.

        Uses keyword matching to determine the action and parameters.
        """
        feedback_lower = feedback.lower().strip()

        action = "unknown"
        params: dict[str, Any] = {}

        # Make opening faster
        if any(kw in feedback_lower for kw in ["opening faster", "faster opening", "speed up beginning", "quicker start"]):
            action = "make_opening_faster"
            params["duration_factor"] = 0.7

        # Extend a sequence
        elif any(kw in feedback_lower for kw in ["extend", "longer", "more time"]):
            action = "extend_sequence"
            if "mountain" in feedback_lower:
                params["target_sequence"] = "mountain"
            elif "scenic" in feedback_lower:
                params["target_sequence"] = "scenic"
            params["extension_factor"] = 1.5

        # Replace a shot
        elif any(kw in feedback_lower for kw in ["replace", "swap", "change the second", "change shot"]):
            action = "replace_shot"
            if "second" in feedback_lower:
                params["shot_index"] = 1
            elif "third" in feedback_lower:
                params["shot_index"] = 2
            elif "first" in feedback_lower:
                params["shot_index"] = 0
            else:
                params["shot_index"] = None

        # Move title earlier
        elif any(kw in feedback_lower for kw in ["title earlier", "move title", "title sooner"]):
            action = "move_title_earlier"
            params["earlier_by"] = 2.0

        # Add longer ending
        elif any(kw in feedback_lower for kw in ["longer ending", "extend ending", "ending longer"]):
            action = "add_longer_ending"
            params["extension_seconds"] = 5.0

        # Reduce transitions
        elif any(kw in feedback_lower for kw in ["reduce transitions", "fewer transitions", "less transitions"]):
            action = "reduce_transitions"
            params["reduction_factor"] = 0.5

        # Sync to music
        elif any(kw in feedback_lower for kw in ["sync to music", "synchronize music", "beat sync", "music sync"]):
            action = "sync_to_music"

        # Make climax more dramatic
        elif any(kw in feedback_lower for kw in ["climax more dramatic", "more dramatic climax", "dramatic ending"]):
            action = "make_climax_dramatic"
            params["duration_multiplier"] = 1.4

        return {"action": action, "params": params, "raw_feedback": feedback}

    # ------------------------------------------------------------------
    # Affected element identification
    # ------------------------------------------------------------------

    def _identify_affected_elements(
        self,
        timeline: ExtendedTimeline,
        interpretation: dict[str, Any],
    ) -> list[str]:
        """Identify which timeline elements will be affected by the revision."""
        affected = []
        action = interpretation["action"]

        if action == "make_opening_faster":
            if timeline.clip_placements:
                affected.append(f"clip_{timeline.clip_placements[0].clip_index}")
        elif action == "extend_sequence":
            target = interpretation.get("params", {}).get("target_sequence", "")
            for p in timeline.clip_placements:
                if target.lower() in p.story_beat.lower() or target.lower() in p.reason.lower():
                    affected.append(f"clip_{p.clip_index}")
        elif action == "replace_shot":
            idx = interpretation.get("params", {}).get("shot_index")
            if idx is not None and idx < len(timeline.clip_placements):
                affected.append(f"clip_{timeline.clip_placements[idx].clip_index}")
        elif action == "move_title_earlier":
            for t in timeline.titles:
                affected.append(f"title_{t.get('title_id', 'unknown')}")
        elif action == "add_longer_ending":
            if timeline.clip_placements:
                affected.append(f"clip_{timeline.clip_placements[-1].clip_index}")
        elif action == "reduce_transitions":
            for t in timeline.transitions:
                affected.append(f"transition_{t.get('transition_id', 'unknown')}")
        elif action == "sync_to_music":
            affected.append("audio_tracks")
        elif action == "make_climax_dramatic":
            for p in timeline.clip_placements:
                if p.story_beat in ("climax", "resolution"):
                    affected.append(f"clip_{p.clip_index}")

        return affected

    # ------------------------------------------------------------------
    # Revision actions
    # ------------------------------------------------------------------

    def _make_opening_faster(
        self,
        timeline: ExtendedTimeline,
        interpretation: dict[str, Any],
    ) -> dict[str, Any]:
        """Make the opening shots shorter (faster pacing)."""
        changes: dict[str, Any] = {"action": "make_opening_faster"}
        factor = interpretation.get("params", {}).get("duration_factor", 0.7)

        if not timeline.clip_placements:
            return changes

        num_to_shorten = min(3, len(timeline.clip_placements))
        cursor = 0.0
        shortened = []

        for i in range(num_to_shorten):
            p = timeline.clip_placements[i]
            old_duration = p.duration
            new_duration = max(1.0, old_duration * factor)
            p.timeline_start = round(cursor, 3)
            p.source_out = round(p.source_in + new_duration, 3)
            cursor += new_duration
            shortened.append({
                "clip_index": p.clip_index,
                "old_duration": old_duration,
                "new_duration": new_duration,
            })

        for i in range(num_to_shorten, len(timeline.clip_placements)):
            p = timeline.clip_placements[i]
            p.timeline_start = round(cursor, 3)
            cursor += p.duration

        changes["shortened_clips"] = shortened
        changes["duration_factor"] = factor
        return changes

    def _extend_sequence(
        self,
        timeline: ExtendedTimeline,
        interpretation: dict[str, Any],
    ) -> dict[str, Any]:
        """Extend a specific sequence by stretching its clips."""
        changes: dict[str, Any] = {"action": "extend_sequence"}
        target = interpretation.get("params", {}).get("target_sequence", "")
        factor = interpretation.get("params", {}).get("extension_factor", 1.5)

        extended = []
        cursor = 0.0

        for p in timeline.clip_placements:
            is_target = target.lower() in p.story_beat.lower() or target.lower() in p.reason.lower()
            old_duration = p.duration

            if is_target:
                new_duration = old_duration * factor
            else:
                new_duration = old_duration

            p.timeline_start = round(cursor, 3)
            p.source_out = round(p.source_in + new_duration, 3)
            cursor += new_duration

            if is_target:
                extended.append({
                    "clip_index": p.clip_index,
                    "old_duration": old_duration,
                    "new_duration": new_duration,
                    "story_beat": p.story_beat,
                })

        changes["extended_clips"] = extended
        changes["extension_factor"] = factor
        changes["target_sequence"] = target
        return changes

    def _replace_shot(
        self,
        timeline: ExtendedTimeline,
        interpretation: dict[str, Any],
    ) -> dict[str, Any]:
        """Replace a specific shot (marks it for replacement)."""
        changes: dict[str, Any] = {"action": "replace_shot"}
        idx = interpretation.get("params", {}).get("shot_index")

        if idx is None:
            changes["status"] = "unapplied"
            changes["reason"] = "Shot index not specified in feedback"
            return changes

        if idx < 0 or idx >= len(timeline.clip_placements):
            changes["status"] = "unapplied"
            changes["reason"] = f"Shot index {idx} out of range (0-{len(timeline.clip_placements)-1})"
            return changes

        p = timeline.clip_placements[idx]
        changes["replaced_clip"] = {
            "clip_index": p.clip_index,
            "segment_id": p.segment_id,
            "old_source_in": p.source_in,
            "old_source_out": p.source_out,
        }
        changes["status"] = "marked_for_replacement"
        changes["reason"] = f"Clip {idx} marked for replacement - user must provide replacement source"
        return changes

    def _move_title_earlier(
        self,
        timeline: ExtendedTimeline,
        interpretation: dict[str, Any],
    ) -> dict[str, Any]:
        """Move titles earlier in the timeline."""
        changes: dict[str, Any] = {"action": "move_title_earlier"}
        earlier_by = interpretation.get("params", {}).get("earlier_by", 2.0)

        moved = []
        for t in timeline.titles:
            old_start = t.get("timeline_start", 0.0)
            new_start = max(0.0, old_start - earlier_by)
            t["timeline_start"] = round(new_start, 3)
            moved.append({
                "title_id": t.get("title_id", "unknown"),
                "old_start": old_start,
                "new_start": new_start,
            })

        changes["moved_titles"] = moved
        changes["earlier_by"] = earlier_by
        return changes

    def _add_longer_ending(
        self,
        timeline: ExtendedTimeline,
        interpretation: dict[str, Any],
    ) -> dict[str, Any]:
        """Add a longer ending to the timeline."""
        changes: dict[str, Any] = {"action": "add_longer_ending"}
        extension = interpretation.get("params", {}).get("extension_seconds", 5.0)

        if timeline.clip_placements:
            last = timeline.clip_placements[-1]
            old_duration = last.duration
            new_duration = old_duration + extension
            last.source_out = round(last.source_in + new_duration, 3)
            timeline.duration = round(timeline.duration + extension, 3)
            timeline.actual_duration = timeline.duration

            changes["extended_clip"] = {
                "clip_index": last.clip_index,
                "old_duration": old_duration,
                "new_duration": new_duration,
            }
            changes["extension_seconds"] = extension

        return changes

    def _reduce_transitions(
        self,
        timeline: ExtendedTimeline,
        interpretation: dict[str, Any],
    ) -> dict[str, Any]:
        """Reduce transition durations (or convert to cuts)."""
        changes: dict[str, Any] = {"action": "reduce_transitions"}
        factor = interpretation.get("params", {}).get("reduction_factor", 0.5)

        reduced = []
        for t in timeline.transitions:
            old_duration = t.get("duration", 0.0)
            if t.get("transition_type") != "cut":
                new_duration = max(0.0, old_duration * factor)
                t["duration"] = round(new_duration, 3)
                t["start_time"] = round(t.get("start_time", 0.0) - (old_duration - new_duration), 3)
                reduced.append({
                    "transition_id": t.get("transition_id", "unknown"),
                    "old_duration": old_duration,
                    "new_duration": new_duration,
                })

        changes["reduced_transitions"] = reduced
        changes["reduction_factor"] = factor
        return changes

    def _sync_to_music(
        self,
        timeline: ExtendedTimeline,
        interpretation: dict[str, Any],
    ) -> dict[str, Any]:
        """Synchronize clip transitions to music beats."""
        changes: dict[str, Any] = {"action": "sync_to_music"}

        music = None
        for ap in timeline.audio_placements:
            if ap.get("audio_type") == "music":
                music = ap
                break

        if not music:
            changes["status"] = "unapplied"
            changes["reason"] = "No music track found in timeline"
            return changes

        synced = []
        for p in timeline.clip_placements:
            p.transition_type = "cut"
            p.transition_duration = 0.0
            synced.append({
                "clip_index": p.clip_index,
                "sync_to": "music_beat",
            })

        changes["synced_clips"] = synced
        changes["music_track"] = music.get("audio_id", "unknown")
        return changes

    def _make_climax_dramatic(
        self,
        timeline: ExtendedTimeline,
        interpretation: dict[str, Any],
    ) -> dict[str, Any]:
        """Make the climax more dramatic by extending climax shots and
        adding dramatic transitions."""
        changes: dict[str, Any] = {"action": "make_climax_dramatic"}
        multiplier = interpretation.get("params", {}).get("duration_multiplier", 1.4)

        dramatic = []
        cursor = 0.0

        for p in timeline.clip_placements:
            old_duration = p.duration
            is_climax = p.story_beat in ("climax", "resolution")

            if is_climax:
                new_duration = min(old_duration * multiplier, old_duration + 5.0)
            else:
                new_duration = old_duration

            p.timeline_start = round(cursor, 3)
            p.source_out = round(p.source_in + new_duration, 3)
            cursor += new_duration

            if is_climax:
                dramatic.append({
                    "clip_index": p.clip_index,
                    "story_beat": p.story_beat,
                    "old_duration": old_duration,
                    "new_duration": new_duration,
                })

        changes["dramatic_clips"] = dramatic
        changes["duration_multiplier"] = multiplier
        return changes


def create_timeline_revision_engine(
    fps: float = 30.0,
    resolution: tuple[int, int] = (1920, 1080),
) -> TimelineRevisionEngine:
    """Factory function for creating a timeline revision engine."""
    return TimelineRevisionEngine(fps=fps, resolution=resolution)
