#!/usr/bin/env python3
"""PHASE 5C — Creative Plan to Timeline Conversion.

Converts the aggregated CreativePlanInput (Phase 4 Creative Intelligence
outputs) into an ExtendedTimeline.  This is the bridge between the AI
Director's creative decisions and the concrete timeline structure.

Every timeline decision retains its connection to the original creative
decision via segment_id, story_beat, reason, and effect references.

Does NOT invent source assets or timestamps.  All source ranges come from
the shot selection and media catalogue.
"""

from __future__ import annotations

from pathlib import Path
from typing import Any

from timeline_contracts import (
    CreativePlanInput,
    EffectPlacement,
    ExtendedTimeline,
    TimelineClipPlacement,
    TimelineTrack,
    ValidationResult,
    VALIDATION_SEVERITY_CRITICAL,
    VALIDATION_SEVERITY_ERROR,
    VALIDATION_SEVERITY_INFO,
    VALIDATION_SEVERITY_WARNING,
    VALIDATION_STATUS_FAIL,
    VALIDATION_STATUS_NOT_APPLICABLE,
    VALIDATION_STATUS_PASS,
    VALIDATION_STATUS_WARNING,
    EFFECT_STATUS_PLANNED,
)


class CreativePlanToTimelineConverter:
    """Converts Phase 4 Creative Intelligence output into an ExtendedTimeline."""

    # Default track layout
    DEFAULT_VIDEO_TRACKS = [
        ("V1", "Main footage"),
        ("V2", "Overlays"),
        ("V3", "Titles and graphics"),
        ("V4", "Additional cinematic elements"),
    ]
    DEFAULT_AUDIO_TRACKS = [
        ("A1", "Original footage audio"),
        ("A2", "Background music"),
        ("A3", "Environmental ambience"),
        ("A4", "Sound effects"),
        ("A5", "Voice-over"),
    ]

    def __init__(self, input_data: CreativePlanInput):
        self.input = input_data
        self.fps = input_data.fps
        self.resolution = input_data.resolution
        self.timeline_id = f"timeline_{abs(hash(str(input_data.creative_brief))) % 100000:05d}"
        self.project_id = f"project_{abs(hash(input_data.creative_brief.get('subject', ''))) % 10000:04d}"
        self.media_catalogue = input_data.media_catalogue

        # Extract Phase 4 data
        self.brief = input_data.creative_brief
        self.story = input_data.story_structure
        self.shots = input_data.shot_selection
        self.direction = input_data.cinematic_direction
        self.visual_style = input_data.visual_style
        self.effects = input_data.effects_plan
        self.sound = input_data.sound_design_plan

    def convert(self) -> ExtendedTimeline:
        """Run the full conversion pipeline."""
        timeline = ExtendedTimeline(
            timeline_id=self.timeline_id,
            project_id=self.project_id,
            name=self.brief.get("subject", "AI Director Timeline")[:80],
            resolution_width=self.resolution[0],
            resolution_height=self.resolution[1],
            frame_rate=self.fps,
            aspect_ratio=self.brief.get("aspect_ratio", "16:9"),
            target_duration=self.input.target_duration,
            creative_brief_id=self.brief.get("id", ""),
            story_structure_id=self.story.get("id", ""),
        )

        # Build tracks
        timeline.video_tracks = self._build_video_tracks()
        timeline.audio_tracks = self._build_audio_tracks()

        # Place shots on timeline
        placements, cursor = self._place_shots()
        timeline.clip_placements = placements

        # Calculate duration
        if placements:
            timeline.duration = max(p.timeline_end for p in placements)
            timeline.actual_duration = timeline.duration

        # Check SOURCE_LIMITED
        self._check_source_limited(timeline)

        # Place titles and graphics
        timeline.titles = self._place_titles_and_graphics(placements)

        # Place effects
        timeline.effects = self._place_effects(placements)

        # Place audio
        timeline.audio_placements = self._place_audio(placements)

        return timeline

    # ------------------------------------------------------------------
    # Track building
    # ------------------------------------------------------------------

    def _build_video_tracks(self) -> list[TimelineTrack]:
        tracks = []
        for track_id, name in self.DEFAULT_VIDEO_TRACKS:
            tracks.append(TimelineTrack(track_id=track_id, track_type="video", name=name))
        return tracks

    def _build_audio_tracks(self) -> list[TimelineTrack]:
        tracks = []
        for track_id, name in self.DEFAULT_AUDIO_TRACKS:
            tracks.append(TimelineTrack(track_id=track_id, track_type="audio", name=name))
        return tracks

    # ------------------------------------------------------------------
    # Shot placement
    # ------------------------------------------------------------------

    def _place_shots(self) -> tuple[list[TimelineClipPlacement], float]:
        """Place selected shots on the timeline following story structure.

        Returns (placements, final_cursor).
        """
        placements: list[TimelineClipPlacement] = []

        # Extract shot list from shot selection
        shot_list = self._extract_shots()

        if not shot_list:
            return placements, 0.0

        # Determine pacing and shot durations
        pacing = self.brief.get("pacing", "moderate")
        story_arc = self.story.get("narrative_structure", {}).get("arc_type", "linear")
        act_breaks = self.story.get("narrative_structure", {}).get("act_breaks", [0.33, 0.66, 1.0])

        # Calculate target duration per shot based on pacing
        target_duration = self.input.target_duration
        num_shots = len(shot_list)

        # Pacing modifiers
        pacing_modifiers = {
            "slow": 1.4,      # longer shots
            "moderate": 1.0,
            "fast": 0.6,      # shorter shots
            "fast_montage": 0.4,
            "emotional": 1.2,
            "adventure": 0.9,
            "commercial": 0.7,
            "music_driven": 0.8,
        }
        pace_mod = pacing_modifiers.get(pacing, 1.0)

        # Base duration per shot (adjusted for pacing)
        base_shot_duration = target_duration / num_shots * pace_mod

        # Distribute shots across act breaks
        cursor = 0.0
        shots_per_act = self._distribute_shots_across_acts(num_shots, act_breaks)

        for shot_idx, shot in enumerate(shot_list):
            # Determine which act this shot falls in
            act_index = self._shot_act_index(shot_idx, shots_per_act)

            # Calculate shot duration with pacing
            shot_duration = base_shot_duration

            # Adjust based on story relevance
            story_relevance = shot.get("story_relevance", 0.5)
            if story_relevance > 0.8:
                shot_duration *= 1.2  # longer for important shots
            elif story_relevance < 0.3:
                shot_duration *= 0.8  # shorter for less important

            # Clamp to available source duration
            source_duration = shot.get("source_duration", shot_duration)
            available_duration = shot.get("source_out", source_duration) - shot.get("source_in", 0.0)
            if available_duration > 0:
                shot_duration = min(shot_duration, available_duration)

            # Determine source in/out
            source_in = shot.get("source_in", 0.0)
            source_out = min(source_in + shot_duration, shot.get("source_out", source_in + source_duration))

            # Ensure source_out > source_in
            if source_out <= source_in:
                source_out = source_in + min(2.0, available_duration)

            placement = TimelineClipPlacement(
                clip_index=shot_idx,
                segment_id=shot.get("segment_id", f"shot_{shot_idx:03d}"),
                original_path=shot.get("original_path", ""),
                proxy_path=shot.get("proxy_path"),
                source_in=round(source_in, 3),
                source_out=round(source_out, 3),
                timeline_start=round(cursor, 3),
                story_beat=shot.get("story_beat", f"act_{act_index + 1}"),
                reason=shot.get("reason", ""),
                priority=shot.get("priority", "recommended"),
                playback_speed=1.0,
                track_id="V1",
                transition_type=self._determine_transition(shot_idx, num_shots),
                transition_duration=self._determine_transition_duration(shot_idx, pacing),
                caption_text=shot.get("caption", ""),
                caption_duration=3.0 if shot.get("caption") else 0.0,
                audio_mode=shot.get("audio_mode", "original"),
                audio_gain_db=0.0,
            )

            placements.append(placement)
            cursor += shot_duration

        return placements, cursor

    def _extract_shots(self) -> list[dict[str, Any]]:
        """Extract shot list from shot selection output."""
        shots = self.shots.get("shots", []) if isinstance(self.shots, dict) else []

        # If shots is a list of ShotInfo objects (dataclass), convert to dicts
        result = []
        for s in shots:
            if hasattr(s, "__dataclass_fields__"):
                # Dataclass instance
                d = {
                    "segment_id": getattr(s, "scene_id", ""),
                    "source_in": getattr(s, "timestamp", 0.0),
                    "source_out": getattr(s, "timestamp", 0.0) + getattr(s, "duration", 5.0),
                    "source_duration": getattr(s, "duration", 5.0),
                    "story_relevance": getattr(s, "story_relevance", 0.5),
                    "quality": getattr(s, "quality", "fair"),
                    "shot_type": getattr(s, "shot_type", "medium"),
                    "description": getattr(s, "description", ""),
                    "narrative_value": getattr(s, "narrative_value", ""),
                }
            elif isinstance(s, dict):
                d = s
            else:
                continue
            result.append(d)
        return result

    def _distribute_shots_across_acts(
        self, num_shots: int, act_breaks: list[float]
    ) -> list[int]:
        """Distribute shots across narrative acts."""
        if num_shots == 0:
            return []
        num_acts = len(act_breaks)
        base = num_shots // num_acts
        remainder = num_shots % num_acts
        distribution = []
        for i in range(num_acts):
            count = base + (1 if i < remainder else 0)
            distribution.append(count)
        return distribution

    def _shot_act_index(self, shot_idx: int, shots_per_act: list[int]) -> int:
        """Determine which act a shot index falls into."""
        cumulative = 0
        for act_idx, count in enumerate(shots_per_act):
            cumulative += count
            if shot_idx < cumulative:
                return act_idx
        return len(shots_per_act) - 1

    def _determine_transition(self, shot_idx: int, num_shots: int) -> str:
        """Determine transition type for a shot based on pacing and story."""
        if shot_idx == 0:
            return "cut"  # First shot has no incoming transition
        if shot_idx == num_shots - 1:
            return "fade_out"  # Last shot fades out

        # Use pacing-based transition
        pacing = self.brief.get("pacing", "moderate")
        if pacing in ("fast", "fast_montage"):
            return "cut"
        elif pacing in ("slow", "emotional"):
            return "cross_dissolve"
        else:
            return "cross_dissolve"

    def _determine_transition_duration(self, shot_idx: int, pacing: str) -> float:
        """Determine transition duration."""
        if shot_idx == 0:
            return 0.0
        transition_durations = {
            "slow": 1.5,
            "emotional": 1.2,
            "moderate": 1.0,
            "adventure": 0.8,
            "commercial": 0.6,
            "fast": 0.4,
            "fast_montage": 0.2,
            "music_driven": 0.5,
        }
        return transition_durations.get(pacing, 1.0)

    # ------------------------------------------------------------------
    # SOURCE_LIMITED check
    # ------------------------------------------------------------------

    def _check_source_limited(self, timeline: ExtendedTimeline) -> None:
        """Check if available source footage is insufficient for target duration."""
        available = sum(p.duration for p in timeline.clip_placements)
        target = self.input.target_duration

        if available < target * 0.9:
            timeline.source_limited = True
            timeline.source_limited_note = (
                f"Available source provides {available:.1f}s but target duration is "
                f"{target:.1f}s. Timeline will be {available:.1f}s ({available/target:.0%} of target)."
            )
            timeline.duration = available
            timeline.actual_duration = available

    # ------------------------------------------------------------------
    # Titles and graphics
    # ------------------------------------------------------------------

    def _place_titles_and_graphics(
        self, placements: list[TimelineClipPlacement]
    ) -> list[dict[str, Any]]:
        """Place titles and graphics based on Visual Style Director settings."""
        titles = []

        # Extract typography from visual style
        typography = self.visual_style.get("typography", {}) if isinstance(self.visual_style, dict) else {}
        font_family = typography.get("font_family", "serif")
        font_size = typography.get("font_size", 48)
        font_color = typography.get("font_color", "#FFFFFF")

        # Opening title on first clip
        if placements:
            titles.append({
                "title_id": "title_opening",
                "content": self.brief.get("titles", "Opening Title")[:80] if self.brief.get("titles") else "Opening",
                "track_id": "V3",
                "timeline_start": 0.0,
                "duration": min(3.0, placements[0].duration),
                "entry_animation": "fade",
                "exit_animation": "fade",
                "position": "center",
                "scale": 1.0,
                "font_family": font_family,
                "font_size": font_size,
                "font_color": font_color,
                "safe_frame": True,
                "reason": "Opening title from creative brief",
            })

        # Lower third on clips that have captions
        for p in placements:
            if p.caption_text:
                titles.append({
                    "title_id": f"lower_third_{p.clip_index}",
                    "content": p.caption_text[:80],
                    "track_id": "V3",
                    "timeline_start": p.timeline_start,
                    "duration": p.caption_duration,
                    "entry_animation": "slide_up",
                    "exit_animation": "slide_down",
                    "position": "bottom_left",
                    "scale": 1.0,
                    "font_family": font_family,
                    "font_size": max(24, font_size - 12),
                    "font_color": font_color,
                    "safe_frame": True,
                    "reason": f"Lower third for {p.segment_id}",
                })

        # End credits on last clip
        if placements and self.brief.get("titles"):
            last = placements[-1]
            titles.append({
                "title_id": "title_end",
                "content": self.brief.get("titles", "End Credits")[:80],
                "track_id": "V3",
                "timeline_start": max(0.0, last.timeline_end - 3.0),
                "duration": 3.0,
                "entry_animation": "fade",
                "exit_animation": "fade",
                "position": "center",
                "scale": 1.0,
                "font_family": font_family,
                "font_size": font_size,
                "font_color": font_color,
                "safe_frame": True,
                "reason": "End credits",
            })

        return titles

    # ------------------------------------------------------------------
    # Effects placement
    # ------------------------------------------------------------------

    def _place_effects(
        self, placements: list[TimelineClipPlacement]
    ) -> list[EffectPlacement]:
        """Convert Effects Director recommendations into effect placements."""
        effects = []

        # Extract effects plan
        light_leaks = self.effects.get("light_leaks", []) if isinstance(self.effects, dict) else []
        lens_flares = self.effects.get("lens_flares", []) if isinstance(self.effects, dict) else []
        cinematic_overlays = self.effects.get("cinematic_overlays", []) if isinstance(self.effects, dict) else []
        motion_blur = self.effects.get("motion_blur", {}) if isinstance(self.effects, dict) else {}
        parallax = self.effects.get("parallax", {}) if isinstance(self.effects, dict) else {}

        # Apply light leaks to first clip
        if light_leaks and placements:
            first = placements[0]
            for ll in light_leaks[:1]:  # One light leak per timeline
                effects.append(EffectPlacement(
                    effect_id=f"light_leak_{first.clip_index}",
                    effect_type="light_leak",
                    target_type="clip",
                    target_id=str(first.clip_index),
                    start_frame=round(first.timeline_start * self.fps),
                    end_frame=round((first.timeline_start + min(2.0, first.duration)) * self.fps),
                    parameters={
                        "intensity": ll.get("intensity", 0.3),
                        "color": ll.get("color", "warm"),
                        "position": ll.get("position", "center"),
                    },
                    required_capability="overlay",
                    execution_method="blend_overlay",
                    fallback="none",
                    processing_cost="low",
                    status=EFFECT_STATUS_PLANNED,
                ))

        # Apply lens flares
        if lens_flares and placements:
            for lf in lens_flares[:1]:
                target_idx = min(1, len(placements) - 1)
                target = placements[target_idx]
                effects.append(EffectPlacement(
                    effect_id=f"lens_flare_{target.clip_index}",
                    effect_type="lens_flare",
                    target_type="clip",
                    target_id=str(target.clip_index),
                    start_frame=round(target.timeline_start * self.fps),
                    end_frame=round(target.timeline_end * self.fps),
                    parameters={
                        "intensity": lf.get("intensity", 0.3),
                        "position": lf.get("position", "highlight"),
                        "type": lf.get("type", "optical"),
                        "color": lf.get("color", "white"),
                    },
                    required_capability="optical_flare",
                    execution_method="lens_flare_filter",
                    fallback="none",
                    processing_cost="medium",
                    status=EFFECT_STATUS_PLANNED,
                ))

        # Apply cinematic overlays to last clip
        if cinematic_overlays and placements:
            last = placements[-1]
            for co in cinematic_overlays[:1]:
                effects.append(EffectPlacement(
                    effect_id=f"cinematic_overlay_{last.clip_index}",
                    effect_type=co.get("overlay_type", "vintage"),
                    target_type="clip",
                    target_id=str(last.clip_index),
                    start_frame=round(last.timeline_start * self.fps),
                    end_frame=round(last.timeline_end * self.fps),
                    parameters={
                        "intensity": co.get("intensity", 0.2),
                        "color": co.get("color", "sepia"),
                        "opacity": co.get("opacity", 0.4),
                    },
                    required_capability="color_overlay",
                    execution_method="blend_overlay",
                    fallback="none",
                    processing_cost="low",
                    status=EFFECT_STATUS_PLANNED,
                ))

        # Motion blur on all clips
        if motion_blur and placements:
            shutter_angle = motion_blur.get("shutter_angle", 180.0)
            for p in placements:
                effects.append(EffectPlacement(
                    effect_id=f"motion_blur_{p.clip_index}",
                    effect_type="motion_blur",
                    target_type="clip",
                    target_id=str(p.clip_index),
                    start_frame=round(p.timeline_start * self.fps),
                    end_frame=round(p.timeline_end * self.fps),
                    parameters={
                        "shutter_angle": shutter_angle,
                        "blur_length": motion_blur.get("blur_length", 1.0),
                        "direction": motion_blur.get("direction", "forward"),
                    },
                    required_capability="motion_blur",
                    execution_method="motion_blur_filter",
                    fallback="none",
                    processing_cost="medium",
                    status=EFFECT_STATUS_PLANNED,
                ))

        return effects

    # ------------------------------------------------------------------
    # Audio placement
    # ------------------------------------------------------------------

    def _place_audio(
        self, placements: list[TimelineClipPlacement]
    ) -> list[dict[str, Any]]:
        """Convert Sound Design Director plan into audio placements."""
        audio_placements: list[dict[str, Any]] = []

        # Background music
        bgm = self.sound.get("background_music", {}) if isinstance(self.sound, dict) else {}
        if bgm and bgm.get("title"):
            audio_placements.append({
                "audio_id": "audio_bgm",
                "audio_type": "music",
                "track_id": "A2",
                "source_path": bgm.get("path", ""),
                "source_in": 0.0,
                "source_out": bgm.get("duration", self.input.target_duration),
                "timeline_start": 0.0,
                "timeline_duration": self.input.target_duration,
                "volume": bgm.get("volume", 0.5),
                "fade_in": bgm.get("fade_in", 5.0),
                "fade_out": bgm.get("fade_out", 5.0),
                "ducking": True,
                "sync_reference": "timeline_0",
                "reason": bgm.get("reason", "Background music"),
            })

        # Environmental ambience
        ambience = self.sound.get("environmental_ambience", {}) if isinstance(self.sound, dict) else {}
        if ambience:
            audio_placements.append({
                "audio_id": "audio_ambience",
                "audio_type": "ambience",
                "track_id": "A3",
                "source_path": ambience.get("path", ""),
                "source_in": 0.0,
                "source_out": ambience.get("duration", self.input.target_duration),
                "timeline_start": 0.0,
                "timeline_duration": self.input.target_duration,
                "volume": ambience.get("ambient_level", 0.3),
                "fade_in": 0.0,
                "fade_out": 0.0,
                "ducking": False,
                "sync_reference": "timeline_0",
                "reason": "Environmental ambience",
            })

        return audio_placements
