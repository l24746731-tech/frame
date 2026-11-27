#!/usr/bin/env python3
"""PHASE 5F — Multitrack Audio and Video Engine.

Builds a multitrack timeline structure with separate video and audio tracks.
Supports track assignments, overlap prevention, and audio preservation.

Track layout:
  V1: Main footage
  V2: Overlays
  V3: Titles and graphics
  V4: Additional cinematic elements

  A1: Original footage audio
  A2: Background music
  A3: Environmental ambience
  A4: Sound effects
  A5: Voice-over
"""

from __future__ import annotations

from typing import Any

from timeline_contracts import (
    AudioPlacement,
    EffectPlacement,
        ExtendedTimeline,
    TimelineClipPlacement,
    TimelineTrack,
)


class MultitrackEngine:
    """Engine for building and managing multitrack timelines."""

    # Default track configuration
    VIDEO_TRACKS = [
        ("V1", "Main footage", "video"),
        ("V2", "Overlays", "video"),
        ("V3", "Titles and graphics", "video"),
        ("V4", "Additional cinematic elements", "video"),
    ]

    AUDIO_TRACKS = [
        ("A1", "Original footage audio", "audio"),
        ("A2", "Background music", "audio"),
        ("A3", "Environmental ambience", "audio"),
        ("A4", "Sound effects", "audio"),
        ("A5", "Voice-over", "audio"),
    ]

    def __init__(self, fps: float = 30.0):
        self.fps = fps

    def build_tracks(self) -> tuple[list[TimelineTrack], list[TimelineTrack]]:
        """Build the default video and audio track configuration.

        Returns:
            (video_tracks, audio_tracks)
        """
        video_tracks = [
            TimelineTrack(track_id=tid, track_type="video", name=name)
            for tid, name, _ in self.VIDEO_TRACKS
        ]
        audio_tracks = [
            TimelineTrack(track_id=tid, track_type="audio", name=name)
            for tid, name, _ in self.AUDIO_TRACKS
        ]
        return video_tracks, audio_tracks

    def assign_clips_to_tracks(
        self,
        timeline: ExtendedTimeline,
        placements: list[TimelineClipPlacement],
    ) -> tuple[ExtendedTimeline, list[TimelineTrack], list[TimelineTrack]]:
        """Assign clip placements to appropriate tracks and build track structures.

        V1 gets main footage.  V2 gets overlays and cinematic elements.
        V3 gets titles and graphics.  V4 gets additional elements.

        Audio clips go to appropriate audio tracks based on audio_type.

        Args:
            timeline: The timeline to update.
            placements: Clip placements to assign.

        Returns:
            (timeline, video_tracks, audio_tracks)
        """
        video_tracks, audio_tracks = self.build_tracks()

        # Assign video clips to tracks
        for placement in placements:
            track_id = self._select_video_track(placement)
            placement.track_id = track_id

            # Add clip ref to track
            for track in video_tracks:
                if track.track_id == track_id:
                    track.clips.append({
                        "clip_index": placement.clip_index,
                        "segment_id": placement.segment_id,
                        "timeline_start": placement.timeline_start,
                        "timeline_end": placement.timeline_end,
                        "duration": placement.duration,
                    })
                    break

        # Assign audio placements to tracks
        audio_placements = getattr(timeline, "audio_placements", []) or []
        for ap in audio_placements:
            track_id = getattr(ap, "track_id", "")
            # Add to audio track
            for track in audio_tracks:
                if track.track_id == track_id:
                    track.clips.append({
                        "audio_id": getattr(ap, "audio_id", ""),
                        "audio_type": getattr(ap, "audio_type", ""),
                        "timeline_start": getattr(ap, "timeline_start", 0.0),
                        "timeline_end": getattr(ap, "timeline_start", 0.0) + getattr(ap, "timeline_duration", 0.0),
                        "duration": getattr(ap, "timeline_duration", 0.0),
                        "volume": getattr(ap, "volume", 1.0),
                    })
                    break

        # Update timeline
        timeline.video_tracks = video_tracks
        timeline.audio_tracks = audio_tracks

        return timeline, video_tracks, audio_tracks

    def check_track_conflicts(
        self,
        timeline: ExtendedTimeline,
    ) -> list[dict[str, Any]]:
        """Check for overlapping clips on the same track.

        Returns a list of conflict descriptions.
        """
        conflicts: list[dict[str, Any]] = []

        # Check video track conflicts
        for track in timeline.video_tracks:
            track_conflicts = self._check_single_track_conflicts(track.clips, track.track_id)
            conflicts.extend(track_conflicts)

        # Check audio track conflicts
        for track in timeline.audio_tracks:
            track_conflicts = self._check_single_track_conflicts(track.clips, track.track_id)
            conflicts.extend(track_conflicts)

        return conflicts

    def _check_single_track_conflicts(
        self, clips: list[dict[str, Any]], track_id: str
    ) -> list[dict[str, Any]]:
        """Check for overlaps within a single track's clips."""
        conflicts = []
        # Sort by start time
        sorted_clips = sorted(clips, key=lambda c: c.get("timeline_start", 0.0))

        for i in range(len(sorted_clips) - 1):
            current = sorted_clips[i]
            next_clip = sorted_clips[i + 1]

            current_end = current.get("timeline_end", current.get("timeline_start", 0.0) + current.get("duration", 0.0))
            next_start = next_clip.get("timeline_start", 0.0)

            if current_end > next_start + 0.01:  # Small tolerance for float
                conflicts.append({
                    "track_id": track_id,
                    "conflict_type": "overlap",
                    "clip_1": current.get("segment_id", current.get("audio_id", f"clip_{i}")),
                    "clip_2": next_clip.get("segment_id", next_clip.get("audio_id", f"clip_{i+1}")),
                    "overlap_duration": round(current_end - next_start, 3),
                    "severity": "warning",
                    "suggested_correction": f"Adjust {next_clip.get('segment_id', next_clip.get('audio_id', ''))} start time to {current_end:.3f}s",
                })

        return conflicts

    def _select_video_track(self, placement: TimelineClipPlacement) -> str:
        """Select the appropriate video track for a clip placement."""
        # Main footage goes to V1
        if placement.track_id == "V1" or placement.priority in ("mandatory", "recommended"):
            return "V1"

        # Overlays and cinematic elements to V2/V4
        if "overlay" in placement.reason.lower() or "cinematic" in placement.reason.lower():
            return "V2"

        # Default to V1
        return "V1"

    def assign_effects_to_tracks(
        self,
        timeline: ExtendedTimeline,
        effects: list[EffectPlacement],
    ) -> ExtendedTimeline:
        """Assign effect placements to appropriate tracks.

        Video effects go to V2/V4 tracks as overlays.
        """
        for effect in effects:
            if effect.status == EFFECT_STATUS_PLANNED:
                # Assign to V2 (overlays) for visual effects
                effect.parameters["target_track"] = "V2"

        return timeline

    def prevent_overlaps(
        self,
        placements: list[TimelineClipPlacement],
    ) -> list[TimelineClipPlacement]:
        """Adjust clip placements to prevent track overlaps.

        Shifts later clips forward when overlaps are detected.
        Does not change source in/out points.
        """
        if not placements:
            return placements

        # Sort by timeline start
        sorted_placements = sorted(placements, key=lambda p: p.timeline_start)

        adjusted = [sorted_placements[0]]
        for i in range(1, len(sorted_placements)):
            prev = adjusted[-1]
            current = sorted_placements[i]

            prev_end = prev.timeline_end
            if current.timeline_start < prev_end - 0.01:
                # Shift current clip forward
                current.timeline_start = round(prev_end, 3)

            adjusted.append(current)

        return adjusted

    def preserve_original_audio(
        self,
        timeline: ExtendedTimeline,
        placements: list[TimelineClipPlacement],
    ) -> ExtendedTimeline:
        """Ensure original footage audio is preserved on A1 unless
        the creative plan explicitly requests a change.

        Returns the updated timeline.
        """
        audio_placements: list[AudioPlacement] = []

        for placement in placements:
            if placement.audio_mode == "muted":
                # Don't add original audio for muted clips
                continue

            audio_placements.append(AudioPlacement(
                track_id="A1",
                audio_type="original",
                source_path=placement.original_path,
                source_in=placement.source_in,
                source_out=placement.source_out,
                timeline_start=placement.timeline_start,
                timeline_duration=placement.duration,
                volume=1.0 if placement.audio_gain_db == 0.0 else 10 ** (placement.audio_gain_db / 20.0),
                fade_in=0.0,
                fade_out=0.0,
                ducking=False,
                sync_reference=f"clip_{placement.clip_index}",
            ))

        timeline.audio_placements = audio_placements
        return timeline
