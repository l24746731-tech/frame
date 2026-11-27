#!/usr/bin/env python3
"""PHASE 5E — Transition Engine.

Plans and places transitions on the timeline based on Effects Director
recommendations and pacing profile.  Supports multiple transition types
with correct timing and source boundary checks.

Transition types:
  cut           - Instant cut (no overlap)
  cross_dissolve - Gradual blend between clips
  fade_in       - Fade from black at timeline start
  fade_out      - Fade to black at timeline end
  dip_to_black  - Dip to black between clips
  dip_to_white  - Dip to white between clips
  wipe          - Directional wipe
  speed_transition - Speed-based transition
  motion_transition - Motion-matched transition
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
class TransitionPlan:
    """A planned transition between two clips or at timeline boundaries."""

    transition_id: str
    transition_type: str
    from_clip_index: int | None  # None for fade_in at start
    to_clip_index: int | None  # None for fade_out at end
    start_time: float  # timeline seconds
    duration: float  # seconds
    from_clip_end: float  # source end of outgoing clip
    to_clip_start: float  # source start of incoming clip
    parameters: dict[str, Any] = field(default_factory=dict)
    priority: str = "recommended"  # mandatory, recommended, optional, experimental
    reason: str = ""
    status: str = "PLANNED"  # PLANNED, AVAILABLE, EXECUTED, FAILED, FALLBACK_APPLIED


class TransitionEngine:
    """Engine for transition planning and placement on the timeline."""

    # Supported transition types and their capabilities
    SUPPORTED_TRANSITIONS = {
        "cut": {
            "min_duration": 0.0,
            "max_duration": 0.0,
            "requires_overlap": False,
            "description": "Instant cut between clips",
        },
        "cross_dissolve": {
            "min_duration": 0.25,
            "max_duration": 3.0,
            "requires_overlap": True,
            "description": "Gradual blend between outgoing and incoming",
        },
        "fade_in": {
            "min_duration": 0.5,
            "max_duration": 3.0,
            "requires_overlap": False,
            "description": "Fade from black at timeline start",
        },
        "fade_out": {
            "min_duration": 0.5,
            "max_duration": 3.0,
            "requires_overlap": False,
            "description": "Fade to black at timeline end",
        },
        "dip_to_black": {
            "min_duration": 0.5,
            "max_duration": 2.0,
            "requires_overlap": True,
            "description": "Dip to black between clips",
        },
        "dip_to_white": {
            "min_duration": 0.5,
            "max_duration": 2.0,
            "requires_overlap": True,
            "description": "Dip to white between clips",
        },
        "wipe": {
            "min_duration": 0.5,
            "max_duration": 2.0,
            "requires_overlap": True,
            "description": "Directional wipe between clips",
        },
        "speed_transition": {
            "min_duration": 0.5,
            "max_duration": 2.0,
            "requires_overlap": False,
            "description": "Speed-based transition with ramp",
        },
        "motion_transition": {
            "min_duration": 0.5,
            "max_duration": 2.0,
            "requires_overlap": True,
            "description": "Motion-matched transition",
        },
    }

    def __init__(self, fps: float = 30.0):
        self.fps = fps

    def plan_transitions(
        self,
        placements: list[TimelineClipPlacement],
        effects_plan: dict[str, Any] | None = None,
        pacing: str = "moderate",
    ) -> list[TransitionPlan]:
        """Plan transitions between all clips on the timeline.

        Args:
            placements: List of clip placements in timeline order.
            effects_plan: Effects Director output (may include transition
                preferences).
            pacing: Pacing profile name.

        Returns:
            List of TransitionPlan objects.
        """
        transitions: list[TransitionPlan] = []

        if not placements:
            return transitions

        # Determine transition preferences from effects plan
        transition_prefs = self._extract_transition_prefs(effects_plan, pacing)

        # Plan transitions between consecutive clips
        for i in range(len(placements) - 1):
            from_clip = placements[i]
            to_clip = placements[i + 1]

            # Determine transition type
            transition_type = self._select_transition_type(
                from_clip, to_clip, transition_prefs, i, len(placements)
            )

            # Calculate transition duration
            duration = self._calculate_transition_duration(
                transition_type, from_clip, to_clip, pacing
            )

            # Check source boundaries for overlap-based transitions
            if self.SUPPORTED_TRANSITIONS[transition_type]["requires_overlap"]:
                available_overlap = self._calculate_available_overlap(from_clip, to_clip)
                if duration > available_overlap:
                    # Reduce duration to fit available overlap
                    duration = available_overlap
                    if duration < self.SUPPORTED_TRANSITIONS[transition_type]["min_duration"]:
                        # Not enough overlap; fall back to cut
                        transition_type = "cut"
                        duration = 0.0

            transition = TransitionPlan(
                transition_id=f"trans_{i:03d}",
                transition_type=transition_type,
                from_clip_index=from_clip.clip_index,
                to_clip_index=to_clip.clip_index,
                start_time=from_clip.timeline_end - duration,
                duration=duration,
                from_clip_end=from_clip.source_out,
                to_clip_start=to_clip.source_in,
                parameters=self._build_transition_params(transition_type, duration),
                priority="recommended" if transition_type != "cut" else "optional",
                reason=self._transition_reason(transition_type, from_clip, to_clip),
                status="PLANNED",
            )
            transitions.append(transition)

        # Add fade_in at timeline start if pacing calls for it
        if len(placements) > 0 and transition_prefs.get("opening_fade", False):
            fade_in = TransitionPlan(
                transition_id="trans_fade_in",
                transition_type="fade_in",
                from_clip_index=None,
                to_clip_index=placements[0].clip_index,
                start_time=0.0,
                duration=min(1.0, placements[0].duration * 0.25),
                from_clip_end=placements[0].source_in,
                to_clip_start=placements[0].source_in,
                parameters={"fade_type": "in", "color": "black"},
                priority="optional",
                reason="Opening fade-in from black",
                status="PLANNED",
            )
            transitions.insert(0, fade_in)

        # Add fade_out at timeline end
        if len(placements) > 0:
            fade_out = TransitionPlan(
                transition_id="trans_fade_out",
                transition_type="fade_out",
                from_clip_index=placements[-1].clip_index,
                to_clip_index=None,
                start_time=placements[-1].timeline_end - min(1.0, placements[-1].duration * 0.25),
                duration=min(1.0, placements[-1].duration * 0.25),
                from_clip_end=placements[-1].source_out,
                to_clip_start=placements[-1].source_out,
                parameters={"fade_type": "out", "color": "black"},
                priority="optional",
                reason="Closing fade-out to black",
                status="PLANNED",
            )
            transitions.append(fade_out)

        return transitions

    def apply_to_timeline(
        self,
        timeline: ExtendedTimeline,
        transitions: list[TransitionPlan],
    ) -> ExtendedTimeline:
        """Apply transition plans to the timeline.

        Updates clip_placements with transition info and stores transitions.
        """
        # Build a lookup of clip_index -> placement
        clip_lookup = {p.clip_index: p for p in timeline.clip_placements}

        for trans in transitions:
            if trans.from_clip_index is not None and trans.from_clip_index in clip_lookup:
                from_clip = clip_lookup[trans.from_clip_index]
                from_clip.transition_type = trans.transition_type
                from_clip.transition_duration = trans.duration

            if trans.to_clip_index is not None and trans.to_clip_index in clip_lookup:
                # The incoming clip's transition is already set by the
                # outgoing clip's transition_type; we record it here too
                pass

        # Store transitions on timeline
        timeline.transitions = [
            {
                "transition_id": t.transition_id,
                "transition_type": t.transition_type,
                "from_clip_index": t.from_clip_index,
                "to_clip_index": t.to_clip_index,
                "start_time": t.start_time,
                "duration": t.duration,
                "from_clip_end": t.from_clip_end,
                "to_clip_start": t.to_clip_start,
                "parameters": t.parameters,
                "priority": t.priority,
                "reason": t.reason,
                "status": t.status,
            }
            for t in transitions
        ]

        return timeline

    def validate_transitions(
        self, transitions: list[TransitionPlan], placements: list[TimelineClipPlacement]
    ) -> list[dict[str, Any]]:
        """Validate all transitions for correctness.

        Returns a list of validation result dicts.
        """
        results: list[dict[str, Any]] = []

        clip_lookup = {p.clip_index: p for p in placements}

        for trans in transitions:
            result: dict[str, Any] = {
                "transition_id": trans.transition_type,
                "check": "transition_validity",
                "status": "PASS",
                "evidence": "",
                "explanation": "",
                "suggested_correction": "",
            }

            # Check transition type is supported
            if trans.transition_type not in self.SUPPORTED_TRANSITIONS:
                result["status"] = "FAIL"
                result["evidence"] = f"Unsupported transition type: {trans.transition_type}"
                result["explanation"] = f"Transition {trans.transition_id} uses unsupported type {trans.transition_type}"
                result["suggested_correction"] = f"Change to one of: {', '.join(self.SUPPORTED_TRANSITIONS.keys())}"
                results.append(result)
                continue

            # Check duration bounds
            spec = self.SUPPORTED_TRANSITIONS[trans.transition_type]
            if trans.duration < spec["min_duration"]:
                result["status"] = "WARNING"
                result["evidence"] = f"Duration {trans.duration:.2f}s below minimum {spec['min_duration']:.2f}s"
                result["explanation"] = f"Transition {trans.transition_id} duration is too short for {trans.transition_type}"
                result["suggested_correction"] = f"Increase duration to at least {spec['min_duration']:.2f}s or use 'cut'"
                results.append(result)
                continue

            if trans.duration > spec["max_duration"]:
                result["status"] = "WARNING"
                result["evidence"] = f"Duration {trans.duration:.2f}s above maximum {spec['max_duration']:.2f}s"
                result["explanation"] = f"Transition {trans.transition_id} duration exceeds maximum for {trans.transition_type}"
                result["suggested_correction"] = f"Reduce duration to at most {spec['max_duration']:.2f}s"
                results.append(result)
                continue

            # Check clip references exist
            if trans.from_clip_index is not None and trans.from_clip_index not in clip_lookup:
                result["status"] = "FAIL"
                result["evidence"] = f"From clip {trans.from_clip_index} not found in placements"
                result["explanation"] = f"Transition {trans.transition_id} references non-existent clip"
                result["suggested_correction"] = "Correct the from_clip_index reference"
                results.append(result)
                continue

            if trans.to_clip_index is not None and trans.to_clip_index not in clip_lookup:
                result["status"] = "FAIL"
                result["evidence"] = f"To clip {trans.to_clip_index} not found in placements"
                result["explanation"] = f"Transition {trans.transition_id} references non-existent clip"
                result["suggested_correction"] = "Correct the to_clip_index reference"
                results.append(result)
                continue

            # Check overlap-based transitions have enough overlap
            if spec["requires_overlap"] and trans.from_clip_index is not None and trans.to_clip_index is not None:
                from_clip = clip_lookup[trans.from_clip_index]
                to_clip = clip_lookup[trans.to_clip_index]
                overlap = self._calculate_available_overlap(from_clip, to_clip)
                if trans.duration > overlap:
                    result["status"] = "FAIL"
                    result["evidence"] = f"Transition duration {trans.duration:.2f}s exceeds available overlap {overlap:.2f}s"
                    result["explanation"] = f"Not enough source material for {trans.transition_type} between clips"
                    result["suggested_correction"] = f"Reduce duration to {overlap:.2f}s or use 'cut'"
                    results.append(result)
                    continue

            result["evidence"] = f"Transition {trans.transition_type} duration {trans.duration:.2f}s valid"
            result["explanation"] = f"Transition {trans.transition_id} is valid and correctly positioned"
            results.append(result)

        return results

    # ------------------------------------------------------------------
    # Private helpers
    # ------------------------------------------------------------------

    def _extract_transition_prefs(
        self, effects_plan: dict[str, Any] | None, pacing: str
    ) -> dict[str, Any]:
        """Extract transition preferences from effects plan and pacing."""
        prefs: dict[str, Any] = {}

        if effects_plan and isinstance(effects_plan, dict):
            # Look for transition recommendations
            transitions = effects_plan.get("transitions", [])
            if transitions:
                # Use the first transition's type as preference
                first = transitions[0]
                if isinstance(first, dict):
                    prefs["default_type"] = first.get("transition_type", "cross_dissolve")
                    prefs["default_duration"] = first.get("duration", 1.0)
                prefs["opening_fade"] = False
            else:
                prefs["default_type"] = "cross_dissolve"
                prefs["default_duration"] = 1.0
                prefs["opening_fade"] = False
        else:
            # Pacing-based defaults
            pacing_defaults = {
                "slow_cinematic": {"default_type": "cross_dissolve", "default_duration": 1.5, "opening_fade": True},
                "documentary": {"default_type": "cut", "default_duration": 0.0, "opening_fade": False},
                "fast_montage": {"default_type": "cut", "default_duration": 0.0, "opening_fade": False},
                "emotional": {"default_type": "cross_dissolve", "default_duration": 1.2, "opening_fade": True},
                "adventure": {"default_type": "wipe", "default_duration": 0.8, "opening_fade": False},
                "commercial": {"default_type": "cut", "default_duration": 0.0, "opening_fade": False},
                "music_driven": {"default_type": "cut", "default_duration": 0.0, "opening_fade": False},
                "moderate": {"default_type": "cross_dissolve", "default_duration": 1.0, "opening_fade": False},
            }
            prefs = pacing_defaults.get(pacing, pacing_defaults["moderate"])

        return prefs

    def _select_transition_type(
        self,
        from_clip: TimelineClipPlacement,
        to_clip: TimelineClipPlacement,
        prefs: dict[str, Any],
        index: int,
        total: int,
    ) -> str:
        """Select the transition type between two clips."""
        # Default from pacing
        default_type = prefs.get("default_type", "cross_dissolve")

        # Check if either clip specifies a transition
        if from_clip.transition_type and from_clip.transition_type != "cut":
            return from_clip.transition_type

        # Story-beat based transitions
        if from_clip.story_beat in ("climax", "resolution"):
            return "cross_dissolve"

        return default_type

    def _calculate_transition_duration(
        self,
        transition_type: str,
        from_clip: TimelineClipPlacement,
        to_clip: TimelineClipPlacement,
        pacing: str,
    ) -> float:
        """Calculate transition duration based on type and pacing."""
        if transition_type == "cut":
            return 0.0

        # Base duration from pacing
        pacing_durations = {
            "slow_cinematic": 1.5,
            "documentary": 0.5,
            "fast_montage": 0.2,
            "emotional": 1.2,
            "adventure": 0.8,
            "commercial": 0.4,
            "music_driven": 0.5,
        }
        base = pacing_durations.get(pacing, 1.0)

        # Clamp to transition type bounds
        spec = self.SUPPORTED_TRANSITIONS[transition_type]
        return max(spec["min_duration"], min(base, spec["max_duration"]))

    def _calculate_available_overlap(
        self, from_clip: TimelineClipPlacement, to_clip: TimelineClipPlacement
    ) -> float:
        """Calculate available source overlap for a transition."""
        # Overlap is limited by the shorter of the two clips' durations
        from_duration = from_clip.duration
        to_duration = to_clip.duration
        return min(from_duration, to_duration) * 0.5  # Max 50% of shorter clip

    def _build_transition_params(
        self, transition_type: str, duration: float
    ) -> dict[str, Any]:
        """Build transition effect parameters."""
        params: dict[str, Any] = {"duration": duration}
        if transition_type == "cross_dissolve":
            params["ease"] = "linear"
        elif transition_type in ("dip_to_black", "dip_to_white"):
            params["color"] = "black" if transition_type == "dip_to_black" else "white"
        elif transition_type == "wipe":
            params["direction"] = "left_to_right"
        return params

    def _transition_reason(
        self, transition_type: str, from_clip: TimelineClipPlacement, to_clip: TimelineClipPlacement
    ) -> str:
        """Generate a human-readable reason for the transition."""
        if transition_type == "cut":
            return f"Direct cut from {from_clip.segment_id} to {to_clip.segment_id}"
        elif transition_type == "cross_dissolve":
            return f"Smooth cross dissolve from {from_clip.story_beat} to {to_clip.story_beat}"
        elif transition_type == "fade_out":
            return f"Fade out at end of {from_clip.segment_id}"
        elif transition_type == "wipe":
            return f"Directional wipe from {from_clip.segment_id} to {to_clip.segment_id}"
        else:
            return f"{transition_type} between {from_clip.segment_id} and {to_clip.segment_id}"


def create_transition_engine(fps: float = 30.0) -> TransitionEngine:
    """Factory function for creating a transition engine."""
    return TransitionEngine(fps)
