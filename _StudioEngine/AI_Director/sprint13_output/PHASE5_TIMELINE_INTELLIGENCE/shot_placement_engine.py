#!/usr/bin/env python3
"""PHASE 5D — Shot Placement and Pacing Engine.

Determines precise source in/out points, timeline positions, playback speed,
and transition requirements for each selected shot.  Respects source
boundaries and never selects ranges beyond available footage.

Pacing profiles:
  slow_cinematic   - longer shots, contemplative
  documentary      - natural, truthful pacing
  fast_montage     - rapid cuts, energetic
  emotional        - variable, feeling-driven
  adventure        - dynamic, forward-moving
  commercial       - tight, brand-focused
  music_driven     - cut to beat/energy
"""

from __future__ import annotations

from dataclasses import dataclass, field
from typing import Any

from timeline_contracts import (
    EffectPlacement,
        ExtendedTimeline,
    TimelineClipPlacement,
)


@dataclass
class ShotPlacementDecision:
    """A single shot placement decision with full rationale."""

    clip_index: int
    segment_id: str
    source_asset: str
    source_in: float
    source_out: float
    timeline_start: float
    timeline_duration: float
    story_beat: str
    story_role: str  # opening, development, climax, resolution
    priority: str  # mandatory, recommended, optional, experimental
    playback_speed: float = 1.0
    transition_type: str = "cut"
    transition_duration: float = 0.0
    track_id: str = "V1"
    story_relevance: float = 0.5
    composition_score: float = 0.5
    technical_score: float = 0.5
    reason: str = ""


@dataclass
class PacingProfile:
    """Pacing configuration for a project type."""

    name: str
    base_shot_duration: float
    min_shot_duration: float
    max_shot_duration: float
    transition_preference: str
    importance_weight: float  # how much story relevance affects duration
    climax_multiplier: float  # duration multiplier for climax shots
    opening_multiplier: float  # duration multiplier for opening shots


PACING_PROFILES: dict[str, PacingProfile] = {
    "slow_cinematic": PacingProfile(
        name="Slow Cinematic",
        base_shot_duration=6.0,
        min_shot_duration=4.0,
        max_shot_duration=12.0,
        transition_preference="cross_dissolve",
        importance_weight=0.4,
        climax_multiplier=1.5,
        opening_multiplier=1.3,
    ),
    "documentary": PacingProfile(
        name="Documentary",
        base_shot_duration=5.0,
        min_shot_duration=3.0,
        max_shot_duration=10.0,
        transition_preference="cut",
        importance_weight=0.3,
        climax_multiplier=1.2,
        opening_multiplier=1.1,
    ),
    "fast_montage": PacingProfile(
        name="Fast Montage",
        base_shot_duration=2.0,
        min_shot_duration=1.0,
        max_shot_duration=4.0,
        transition_preference="cut",
        importance_weight=0.2,
        climax_multiplier=1.1,
        opening_multiplier=0.9,
    ),
    "emotional": PacingProfile(
        name="Emotional",
        base_shot_duration=5.0,
        min_shot_duration=3.0,
        max_shot_duration=10.0,
        transition_preference="cross_dissolve",
        importance_weight=0.5,
        climax_multiplier=1.6,
        opening_multiplier=1.4,
    ),
    "adventure": PacingProfile(
        name="Adventure",
        base_shot_duration=4.0,
        min_shot_duration=2.5,
        max_shot_duration=8.0,
        transition_preference="wipe",
        importance_weight=0.3,
        climax_multiplier=1.3,
        opening_multiplier=1.0,
    ),
    "commercial": PacingProfile(
        name="Commercial",
        base_shot_duration=3.0,
        min_shot_duration=1.5,
        max_shot_duration=6.0,
        transition_preference="cut",
        importance_weight=0.2,
        climax_multiplier=1.2,
        opening_multiplier=0.8,
    ),
    "music_driven": PacingProfile(
        name="Music Driven",
        base_shot_duration=3.5,
        min_shot_duration=2.0,
        max_shot_duration=7.0,
        transition_preference="cut",
        importance_weight=0.25,
        climax_multiplier=1.4,
        opening_multiplier=1.0,
    ),
}


class ShotPlacementEngine:
    """Engine for intelligent shot placement with story-aware pacing."""

    def __init__(self, profile: str = "slow_cinematic"):
        self.profile = PACING_PROFILES.get(profile, PACING_PROFILES["slow_cinematic"])

    def place_shots(
        self,
        shots: list[dict[str, Any]],
        target_duration: float,
        story_arc: str = "linear",
        act_breaks: list[float] | None = None,
    ) -> list[ShotPlacementDecision]:
        """Place shots on the timeline following narrative structure.

        Args:
            shots: List of shot dicts from shot selection (must include
                segment_id, source_in, source_out, duration, story_relevance,
                quality, shot_type, description).
            target_duration: Desired timeline duration in seconds.
            story_arc: Narrative arc type (linear, hero_journey, three_act).
            act_breaks: Act break positions as fractions (0.0-1.0).

        Returns:
            List of ShotPlacementDecision objects sorted by timeline order.
        """
        if not shots:
            return []

        if act_breaks is None:
            act_breaks = [0.33, 0.66, 1.0]

        decisions: list[ShotPlacementDecision] = []
        num_shots = len(shots)

        # Distribute shots across narrative acts
        shots_per_act = self._distribute_across_acts(num_shots, act_breaks)

        # Calculate base duration per shot
        base_duration = target_duration / num_shots

        cursor = 0.0
        shot_idx = 0

        for act_index, act_shot_count in enumerate(shots_per_act):
            # Determine story role for this act
            story_role = self._story_role_for_act(act_index, len(shots_per_act), story_arc)

            for _ in range(act_shot_count):
                if shot_idx >= num_shots:
                    break

                shot = shots[shot_idx]
                shot_idx += 1

                # Calculate shot duration with pacing and importance
                shot_duration = self._calculate_shot_duration(
                    shot, base_duration, story_role, target_duration
                )

                # Respect source boundaries
                source_in = float(shot.get("source_in", 0.0))
                source_out = float(shot.get("source_out", source_in + shot.get("duration", shot_duration)))
                available_duration = source_out - source_in

                if available_duration <= 0:
                    # No available source; skip with minimal placement
                    shot_duration = 0.5
                else:
                    shot_duration = min(shot_duration, available_duration)
                    # Clamp source_out to available
                    source_out = min(source_in + shot_duration, source_out)

                decision = ShotPlacementDecision(
                    clip_index=shot.get("clip_index", shot_idx - 1),
                    segment_id=shot.get("segment_id", f"shot_{shot_idx - 1:03d}"),
                    source_asset=shot.get("original_path", ""),
                    source_in=round(source_in, 3),
                    source_out=round(source_out, 3),
                    timeline_start=round(cursor, 3),
                    timeline_duration=round(shot_duration, 3),
                    story_beat=shot.get("story_beat", f"act_{act_index + 1}"),
                    story_role=story_role,
                    priority=shot.get("priority", "recommended"),
                    playback_speed=1.0,
                    transition_type=self._determine_transition(shot_idx, num_shots),
                    transition_duration=self._determine_transition_duration(shot_idx, num_shots),
                    track_id="V1",
                    story_relevance=float(shot.get("story_relevance", 0.5)),
                    composition_score=float(shot.get("composition_score", 0.5)),
                    technical_score=float(shot.get("technical_score", 0.5)),
                    reason=shot.get("reason", ""),
                )

                decisions.append(decision)
                cursor += shot_duration

        return decisions

    def _distribute_across_acts(
        self, num_shots: int, act_breaks: list[float]
    ) -> list[int]:
        """Distribute shots across narrative acts proportionally."""
        if num_shots == 0 or not act_breaks:
            return [num_shots]

        num_acts = len(act_breaks)
        # Calculate relative sizes of acts
        act_sizes = []
        prev = 0.0
        for brk in act_breaks:
            act_sizes.append(brk - prev)
            prev = brk
        # Last act goes to 1.0
        act_sizes.append(1.0 - prev)

        # Distribute shots proportionally
        distribution = []
        remaining = num_shots
        for i, size in enumerate(act_sizes):
            if i == len(act_sizes) - 1:
                count = remaining  # last act gets all remaining
            else:
                count = round(num_shots * size)
                count = max(0, min(count, remaining))
            distribution.append(count)
            remaining -= count

        return distribution

    def _story_role_for_act(
        self, act_index: int, total_acts: int, story_arc: str
    ) -> str:
        """Determine story role for an act based on narrative arc."""
        if story_arc == "hero_journey":
            roles = ["opening", "ordinary_world", "trials", "climax", "resolution"]
        elif story_arc == "three_act":
            roles = ["setup", "confrontation", "resolution"]
        elif story_arc == "linear":
            roles = ["opening", "development", "climax", "resolution"]
        else:
            roles = ["opening", "development", "climax", "resolution"]

        if act_index < len(roles):
            return roles[act_index]
        return roles[-1]

    def _calculate_shot_duration(
        self,
        shot: dict[str, Any],
        base_duration: float,
        story_role: str,
        target_duration: float,
    ) -> float:
        """Calculate shot duration based on pacing, importance, and role."""
        duration = base_duration

        # Apply story relevance weighting
        relevance = float(shot.get("story_relevance", 0.5))
        importance_adjust = 1.0 + (relevance - 0.5) * self.profile.importance_weight
        duration *= importance_adjust

        # Apply role-based multiplier
        role_multipliers = {
            "opening": self.profile.opening_multiplier,
            "climax": self.profile.climax_multiplier,
            "resolution": 0.9,
            "ordinary_world": 1.0,
            "trials": 1.0,
            "setup": 1.0,
            "confrontation": 1.1,
            "development": 1.0,
        }
        duration *= role_multipliers.get(story_role, 1.0)

        # Clamp to profile bounds
        duration = max(self.profile.min_shot_duration, min(self.profile.max_shot_duration, duration))

        # Respect available source duration
        available = float(shot.get("duration", duration))
        duration = min(duration, available)

        # Minimum viable duration
        duration = max(0.5, duration)

        return duration

    def _determine_transition(self, shot_index: int, total_shots: int) -> str:
        """Determine transition type for a shot."""
        if shot_index == 0:
            return "cut"
        if shot_index == total_shots - 1:
            return "fade_out"
        return self.profile.transition_preference

    def _determine_transition_duration(
        self, shot_index: int, total_shots: int
    ) -> float:
        """Determine transition duration."""
        if shot_index == 0:
            return 0.0
        base = {
            "cut": 0.0,
            "cross_dissolve": 1.0,
            "fade": 0.5,
            "fade_out": 1.0,
            "wipe": 0.8,
            "dip_to_black": 0.8,
            "dip_to_white": 0.8,
        }
        return base.get(self.profile.transition_preference, 1.0)

    def apply_to_timeline(
        self,
        timeline: ExtendedTimeline,
        decisions: list[ShotPlacementDecision],
    ) -> ExtendedTimeline:
        """Apply placement decisions to an ExtendedTimeline.

        Updates clip_placements in place.
        """
        placements = []
        for i, decision in enumerate(decisions):
            placement = TimelineClipPlacement(
                clip_index=decision.clip_index,
                segment_id=decision.segment_id,
                original_path=decision.source_asset,
                source_in=decision.source_in,
                source_out=decision.source_out,
                timeline_start=decision.timeline_start,
                story_beat=decision.story_beat,
                reason=decision.reason,
                priority=decision.priority,
                playback_speed=decision.playback_speed,
                track_id=decision.track_id,
                transition_type=decision.transition_type,
                transition_duration=decision.transition_duration,
                caption_text="",
                caption_duration=0.0,
                audio_mode="original",
                audio_gain_db=0.0,
            )
            placements.append(placement)

        timeline.clip_placements = placements
        if placements:
            timeline.duration = max(p.timeline_end for p in placements)
            timeline.actual_duration = timeline.duration

        return timeline


def create_shot_placement_engine(profile: str = "slow_cinematic") -> ShotPlacementEngine:
    """Factory function for creating a shot placement engine."""
    return ShotPlacementEngine(profile)
