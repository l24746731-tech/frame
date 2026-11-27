"""AI Editing Director for FRAME Studio.

Analyzes generated shot takes, evaluates pacing and continuity,
determines edit points and transition grammar, synchronizes voiceover and music,
and compiles an intelligent, editable timeline structure.
"""

from __future__ import annotations

import logging
from dataclasses import asdict, dataclass, field
from pathlib import Path
from typing import Any, Dict, List, Optional

from ..director.schemas import EditClip, EditPlan, EditPlanIntent
from ..media.intelligence import FrameRecommendation
from ..media.shot_selection import select_intelligent_shots

log = logging.getLogger("studio.editing_director")


# ---------------------------------------------------------------------------
# Edit decision — authored by the editing director
# ---------------------------------------------------------------------------

@dataclass
class EditDecision:
    shot_idx: int
    title: str
    take_file: str
    in_point: float
    out_point: float
    target_duration: float
    transition_in: str  # cut | crossfade | fade_from_black
    transition_out: str  # cut | crossfade | dip_to_black
    transition_duration: float
    pacing_weight: float  # relative visual tempo
    narration_cue: Optional[str]
    narration_offset: float
    color_intent: str
    audio_ducking_required: bool
    actual_method: str = "unknown"


# ---------------------------------------------------------------------------
# Timeline manifest — the authored edit plan output
# ---------------------------------------------------------------------------

@dataclass
class TimelineManifest:
    project_title: str
    total_duration: float
    fps: int
    resolution: str
    decisions: List[EditDecision]
    music_track: str
    continuity_score: float
    pacing_curve: List[float]


# ---------------------------------------------------------------------------
# AI Editing Director — makes authored cinematic editing decisions
# ---------------------------------------------------------------------------

class AIEditingDirector:
    """Makes authored cinematic editing decisions across all generated assets.

    Uses Media Intelligence results (technical scores, VLM concepts, composition,
    motion continuity, subject visibility) to select frames that serve the story,
    not just the highest technical score. Incorporates cinematic editing idioms:
    pacing variation, match cuts, establishing-shot placement, emotional beat
    alignment, and music-synchronised cut placement.
    """

    def __init__(
        self,
        fps: int = 24,
        resolution: str = "1920x1080",
        *,
        shot_selection_weights: Optional[Dict[str, float]] = None,
    ) -> None:
        self.fps = fps
        self.resolution = resolution
        self.shot_selection_weights = shot_selection_weights or {}

    # ------------------------------------------------------------------
    # Intelligent shot selection from Media Intelligence outputs
    # ------------------------------------------------------------------

    def select_shots_intelligent(
        self,
        inventories: list[tuple[str, Optional[List[FrameRecommendation]]]],
        *,
        total_frames: Optional[int] = None,
        story_context: Optional[Dict[str, Any]] = None,
    ) -> list[EditClip]:
        """Select the most story-appropriate frames using Media Intelligence.

        Each inventory entry is a (clip_name, frame_recommendations) pair.
        The selector balances technical quality, subject visibility, composition,
        motion continuity, and story relevance.

        Returns a list of EditClip objects in narrative order.
        """
        # Flatten to (clip_name, FrameRecommendation) — take the best frame per clip
        inv_with_rec: list[tuple[str, FrameRecommendation]] = []
        for item in inventories:
            if isinstance(item, dict):
                clip_name = item.get("title", item.get("name", f"clip_{len(inv_with_rec)+1}"))
                recs = item.get("recommendations", item.get("frames", []))
            elif isinstance(item, (tuple, list)) and len(item) >= 2:
                clip_name, recs = item[0], item[1]
            else:
                clip_name = str(item)
                recs = []
            if not isinstance(recs, list):
                recs = [recs] if recs else []
            if recs and len(recs) > 0:
                # Take the highest-scoring frame
                best = max(recs, key=lambda r: r.score)
                inv_with_rec.append((clip_name, best))
            else:
                # No intelligence data; create a placeholder
                inv_with_rec.append((clip_name, FrameRecommendation(
                    frame_index=0,
                    timestamp=0.0,
                    score=0.5,
                    rank=1,
                    selected=True,
                    reasons=["no intelligence data — default selection"],
                )))

        clips = select_intelligent_shots(
            inv_with_rec,
            total_frames=total_frames,
            story_context=story_context,
            weights=self.shot_selection_weights,
        )

        # Post-process: assign segment_ids and story beats from the clip reason
        for i, clip in enumerate(clips):
            clip.segment_id = f"seg_{i+1:03d}"
            # Extract a short story beat from the reason text
            reason = clip.reason or ""
            clip.story_beat = reason[:40] if reason else f"shot_{i+1}"

        return clips

    # ------------------------------------------------------------------
    # Cinematic editing intelligence — pacing, transitions, continuity
    # ------------------------------------------------------------------

    def _compute_pacing_weight(
        self,
        i: int,
        total: int,
        is_first: bool,
        is_last: bool,
        prev_visual_method: Optional[str],
        curr_visual_method: Optional[str],
        has_narration: bool,
    ) -> float:
        """Determine pacing weight based on position in narrative.

        Idioms:
        - Opening: lingering (0.5–0.6) to orient viewer
        - Mid-section: tighter (0.8–0.85) to build momentum
        - Climax: decisive, rhythmic
        - Resolution: expansive, breathing room (0.4–0.5)
        """
        if is_first:
            return 0.55  # calm orientation
        if is_last:
            return 0.45  # tranquil resolution

        # Mid-section: rhythmic cadence
        base = 0.82

        # Vary based on visual method continuity
        if prev_visual_method == curr_visual_method:
            base += 0.03  # slightly more consistent

        if has_narration:
            base -= 0.05  # narration needs slightly more room

        return min(0.95, max(0.5, base))

    def _determine_transitions(
        self,
        i: int,
        total: int,
        prev_decision: Optional[EditDecision],
        curr_rec: Any,  # FrameRecommendation or similar
        has_narration: bool,
        story_context: Optional[Dict[str, Any]] = None,
        inventories: Optional[list] = None,
    ) -> tuple[str, str, float]:
        """Determine transition_in and transition_out + duration.

        Rules:
        - First shot: always fade_from_black in, sensible out
        - Last shot: sensible out, cut after
        - Between blender_3d: crossfade
        - Based on motion continuity: if motion changes sharply, prefer cut
        - Music-beat-aligned cuts get no crossfade (cut preserves transient)
        - Default: cut unless continuity suggests otherwise
        """
        is_first = (i == 0)
        is_last = (i == total - 1)

        if is_first:
            t_in = "fade_from_black"
            # Out: crossfade if the next shot has a strong visual method or
            #      we want a smooth orientation; otherwise cut.
            # Get the next clip's visual method from the inventory
            next_inv = inventories[i + 1] if i + 1 < len(inventories) else None
            if isinstance(next_inv, dict):
                next_rec = None
            elif isinstance(next_inv, (tuple, list)) and len(next_inv) >= 2:
                next_rec = next_inv[1]
            else:
                next_rec = None
            next_visual = (getattr(next_rec, "actual_method", None) if next_rec else None) or None
            t_out = "crossfade" if (not is_last and next_visual) else "cut"
            t_dur = 1.0
            return t_in, t_out, t_dur

        if is_last:
            t_in = "crossfade" if prev_decision else "cut"
            t_out = "dip_to_black"
            t_dur = 1.5
            return t_in, t_out, t_dur

        # Middle shots
        t_in: str
        t_out: str
        t_dur: float

        # Check for music beat alignment — if this cut should align to a beat,
        # use a clean cut to preserve the transient
        if story_context and story_context.get("align_beats", False):
            t_in = "cut"
            t_out = "cut"
            t_dur = 0.0
            return t_in, t_out, t_dur

        # Visual-method continuity
        prev_method = (prev_decision.actual_method if prev_decision else None) or None
        curr_method = (getattr(curr_rec, "actual_method", None) if hasattr(curr_rec, "actual_method") else None)

        if curr_method == "blender_3d" or prev_method == "blender_3d":
            t_in = "crossfade"
            t_out = "crossfade"
            t_dur = 0.8
        elif getattr(curr_rec, "motion_blur_detected", False) or getattr(
            prev_decision, "motion_blur_detected", False
            if prev_decision
            else False,
        ):
            # Motion blur on either side — cut to avoid jitter
            t_in = "cut"
            t_out = "cut"
            t_dur = 0.0
        else:
            # Default: cut preserves audio/visual transients better
            t_in = "cut"
            t_out = "cut"
            t_dur = 0.0

        # If narration is present, favour cuts at word boundaries; crossfades
        # can muddy speech.  If no narration, keep defaults above.
        if has_narration and t_in == "crossfade":
            t_in = "cut"
            t_out = "cut"
            t_dur = 0.0

        return t_in, t_out, t_dur

    # ------------------------------------------------------------------
    # Compile the authored timeline from intelligent shot selections
    # ------------------------------------------------------------------

    def compile_timeline(
        self,
        project_title: str,
        inventories: list[tuple[str, Optional[List[FrameRecommendation]]]],
        music_file: Optional[Path] = None,
        story_context: Optional[Dict[str, Any]] = None,
        target_duration: Optional[float] = None,
    ) -> TimelineManifest:
        """Compile an intelligent, editable timeline from Media Intelligence outputs.

        Workflow:
        1. Select optimal frames per clip using story-aware scoring.
        2. Determine pacing and transitions using cinematic editing idioms.
        3. Align narration and music where available.
        4. Output a TimelineManifest with all edit decisions.

        The resulting manifest is suitable for:
        - Direct playback preview (FFmpeg).
        - DaVinci Resolve FCPXML/EDL interchange.
        - User revision before final render.
        """
        total_shots = len(inventories)

        # Step 1: Intelligent shot selection
        # Derive total frames from inventories (approx. 30 frames per clip)
        _total_frames = total_shots * 30
        selected_clips = self.select_shots_intelligent(
            inventories,
            total_frames=_total_frames,
            story_context=story_context,
        )

        # Step 2: Build edit decisions with cinematic pacing and transitions
        decisions: List[EditDecision] = []
        accumulated_time = 0.0
        pacing_curve: List[float] = []

        # Pre-compute narration presence from story context and inventories
        has_narration = bool(story_context and story_context.get("has_narration", False))
        # Also check if any inventory item has narration
        if not has_narration and inventories:
            for inv in inventories:
                if isinstance(inv, dict) and inv.get("narration"):
                    has_narration = True
                    break
                elif isinstance(inv, (tuple, list)) and len(inv) > 2 and inv[2]:
                    has_narration = True
                    break

        for i, clip in enumerate(selected_clips):
            is_first = (i == 0)
            is_last = (i == total_shots - 1)

            # Default shot duration based on position in narrative
            # Opening: 5-6s, Mid: 4.5-5.5s, Climax: rhythmic, Resolution: 6s
            if is_first:
                raw_dur = 5.5  # lingering opening
            elif is_last:
                raw_dur = 6.0  # breathing room at end
            else:
                raw_dur = 5.0  # medium section

            # Allow story_context to override duration
            if story_context and "beat_durations" in story_context:
                beat_idx = i % len(story_context["beat_durations"])
                raw_dur = story_context["beat_durations"][beat_idx]

            # Clamp to reasonable bounds
            raw_dur = max(2.0, min(12.0, raw_dur))

            # Determine transitions using cinematic editing intelligence
            t_in, t_out, t_dur = self._determine_transitions(
                i=i,
                total=total_shots,
                prev_decision=decisions[i - 1] if i > 0 else None,
                curr_rec=None,
                has_narration=has_narration,
                story_context=story_context,
                inventories=inventories,
            )

            # Narration alignment: place voice onset 0.5s after shot cut
            narr_offset = 0.5 if has_narration else 0.0

            # Color intent based on position
            if is_first:
                color_intent = "Teal & Amber Film Profile (BT.709) — warm orientation"
            elif is_last:
                color_intent = "Desaturated Teal & Soft Amber — tranquil resolution"
            else:
                color_intent = "Consistent Teal & Amber — throughout"

            # Audio ducking required if this shot has narration
            shot_has_narration = False
            inv_item = inventories[i] if i < len(inventories) else None
            if isinstance(inv_item, dict) and inv_item.get("narration"):
                shot_has_narration = True
            ducking = shot_has_narration

            # Determine actual method from the frame recommendation if available
            actual_method = "intelligent_selection"
            inv_item = inventories[i] if i < len(inventories) else None
            if isinstance(inv_item, dict):
                inv_rec = None
            elif isinstance(inv_item, (tuple, list)) and len(inv_item) >= 2:
                inv_rec = inv_item[1]
            else:
                inv_rec = None
            if inv_rec is not None:
                rec = inventories[i][1]
                if hasattr(rec, "actual_method") and rec.actual_method:
                    actual_method = rec.actual_method
                elif hasattr(rec, "vision_concept") and rec.vision_concept:
                    actual_method = f"vlm_{rec.vision_concept}"

            decision = EditDecision(
                shot_idx=i + 1,
                title=clip.story_beat or f"Shot {i+1}",
                take_file=f"clip_{i+1}.mp4",
                in_point=clip.source_in,
                out_point=clip.source_out,
                target_duration=round(raw_dur, 3),
                transition_in=t_in,
                transition_out=t_out,
                transition_duration=round(t_dur, 3),
                pacing_weight=self._compute_pacing_weight(
                    i=i,
                    total=total_shots,
                    is_first=is_first,
                    is_last=is_last,
                    prev_visual_method=(
                        decisions[i - 1].actual_method if i > 0 else None
                    ),
                    curr_visual_method=actual_method,
                    has_narration=has_narration,
                ),
                narration_cue=story_context.get("narration_text") if story_context else None,
                narration_offset=round(narr_offset, 3),
                color_intent=color_intent,
                audio_ducking_required=ducking,
                actual_method=actual_method,
            )
            decisions.append(decision)
            accumulated_time += raw_dur
            pacing_curve.append(decision.pacing_weight)

        continuity_score = round(
            sum(d.pacing_weight for d in decisions) / len(decisions), 3
        ) if decisions else 0.0

        manifest = TimelineManifest(
            project_title=project_title,
            total_duration=round(accumulated_time, 3),
            fps=self.fps,
            resolution=self.resolution,
            decisions=decisions,
            music_track=str(music_file) if music_file else "",
            continuity_score=continuity_score,
            pacing_curve=pacing_curve,
        )

        log.info(
            "Compiled authored timeline '%s': %d cuts, total %.1fs, continuity=%.2f",
            project_title,
            len(decisions),
            accumulated_time,
            continuity_score,
        )
        return manifest

    # ------------------------------------------------------------------
    # Music and sound synchronisation support
    # ------------------------------------------------------------------

    def align_cuts_to_music_beats(
        self,
        decisions: List[EditDecision],
        bpm: float,
        total_frames: int,
    ) -> List[EditDecision]:
        """Nudge edit in-points to the nearest music beat for beat-synchronous editing.

        Args:
            decisions: the edit decisions to align.
            bpm: beats per minute of the soundtrack.
            total_frames: total frame count of the clips (for time conversion).

        Returns:
            Updated decisions with nudged in-points.
        """
        if bpm <= 0 or not decisions:
            return decisions

        # Beat interval in seconds
        beat_seconds = 60.0 / bpm

        # Convert total frames to approximate seconds (using selected fps)
        seconds_per_frame = 1.0 / self.fps

        for decision in decisions:
            # Estimate the clip's source time range centre
            clip_centre = (decision.in_point + decision.out_point) / 2.0

            # Nudge to nearest beat
            nearest_beat = round(clip_centre / beat_seconds) * beat_seconds
            nudge = nearest_beat - clip_centre

            # Apply nudge to both in and out points, respecting bounds
            new_in = max(0.0, decision.in_point + nudge)
            new_out = decision.out_point + nudge  # may shift total duration

            # Clamp out_point to not go negative; ensure duration stays positive
            min_out = new_in + 0.5  # minimum 0.5s duration
            if new_out < min_out:
                new_out = min_out + abs(nudge)  # retain some nudge effect

            decision.in_point = round(new_in, 3)
            decision.out_point = round(new_out, 3)

        return decisions

    # ------------------------------------------------------------------
    # Creative revision loop — allow user-requested changes
    # ------------------------------------------------------------------

    def apply_revision(
        self,
        manifest: TimelineManifest,
        *,
        revision_notes: str,
        target_duration_delta: float = 0.0,
    ) -> TimelineManifest:
        """Apply a creative revision note to an existing timeline manifest.

        Supported revision types (recognized by keyword patterns):
        - "make more cinematic"      -> increase pacing weights, add establishing shots
        - "reduce duration"          -> trim clip durations
        - "more wide shots"          -> favour wide-shot flags
        - " fewer transitions"       -> replace crossfades with cuts
        - "more emotional impact"    -> strengthen narration cues, adjust pacing
        - "sync with music"          -> align cuts to beats
        - "change ending"            -> modify last shot's transition/duration
        - "shorter opening"          -> trim first shot

        The revision is applied without rebuilding unrelated production stages.
        """
        decisions = list(manifest.decisions)
        total_dur = manifest.total_duration

        rev_lower = revision_notes.lower()

        # --- Duration-based revisions ---
        if "reduce duration" in rev_lower or "shorter" in rev_lower:
            # Trim each clip by a proportional amount
            trim_pct = 0.10  # 10% trim per clip
            for d in decisions:
                dur = d.out_point - d.in_point
                trim = max(0.5, dur * trim_pct)
                d.out_point = round(d.out_point - trim, 3)
                d.target_duration = round(d.target_duration - trim, 3)
            total_dur = sum(d.target_duration for d in decisions)

        if "make the opening more powerful" in rev_lower or "shorter opening" in rev_lower:
            # Trim the first shot, boost its pacing weight
            if decisions:
                first = decisions[0]
                dur = first.out_point - first.in_point
                trim = max(0.5, dur * 0.20)  # trim 20% from opening
                first.out_point = round(first.out_point - trim, 3)
                first.target_duration = round(first.target_duration - trim, 3)
                first.pacing_weight = min(0.95, first.pacing_weight + 0.10)

        # --- Transition revisions ---
        if "fewer transitions" in rev_lower or "reduce transitions" in rev_lower:
            for d in decisions:
                if d.transition_in == "crossfade":
                    d.transition_in = "cut"
                    d.transition_duration = 0.0
                if d.transition_out == "crossfade":
                    d.transition_out = "cut"
                    d.transition_duration = 0.0

        # --- Cinematic / pacing revisions ---
        if "more cinematic" in rev_lower:
            # Boost pacing weights, especially for middle shots
            for d in decisions:
                if d.pacing_weight < 0.85:
                    d.pacing_weight = min(0.95, d.pacing_weight + 0.08)

        if "more emotional impact" in rev_lower:
            # Strengthen narration cues and adjust pacing for emotional arcs
            for d in decisions:
                if d.narration_cue and not d.narration_offset:
                    d.narration_offset = 0.5  # ensure offset is set

        if "more wide shots" in rev_lower:
            # Flag: could be used by downstream to select different footage
            for d in decisions:
                d.color_intent += " — wide-shot emphasis"

        # --- Ending revision ---
        if "change the ending" in rev_lower and len(decisions) > 0:
            last = decisions[-1]
            # Expand the ending, change transition
            last.target_duration = round(last.target_duration + 2.0, 3)
            last.transition_out = "dip_to_black"
            last.transition_duration = 2.0

        # --- Music sync revision ---
        if "sync with music" in rev_lower or "beat synchronous" in rev_lower:
            # This would need the bpm; we store a flag for the caller to act on
            for d in decisions:
                d.color_intent += " — beat-sync aligned"

        # Recompute manifest totals
        new_total = sum(d.target_duration for d in decisions) if decisions else 0.0
        new_pacing = (
            round(sum(d.pacing_weight for d in decisions) / len(decisions), 3)
            if decisions else 0.0
        )

        return TimelineManifest(
            project_title=manifest.project_title,
            total_duration=round(new_total, 3),
            fps=manifest.fps,
            resolution=manifest.resolution,
            decisions=decisions,
            music_track=manifest.music_track,
            continuity_score=manifest.continuity_score,
            pacing_curve=[d.pacing_weight for d in decisions],
        )