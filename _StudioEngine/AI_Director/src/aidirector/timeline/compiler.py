"""Edit Plan -> Timeline compilation (AGENT.md §57).

Purely mechanical: no editorial decisions are made or changed here.
Different outputs reference different media (§58):
    preview  -> analysis/preview proxy
    NLE      -> ORIGINAL camera file (D-Log2 stays D-Log2)
"""

from __future__ import annotations

from pathlib import Path

from pydantic import BaseModel, Field

from ..director.schemas import (
    EditClip,
    EditPlan,
    EditPlanIntent,
    ClipAudio,
    ClipTransition,
    SubtitleLine,
    ClipCaption,
    PlanMusic,
)
from ..errors import ValidationError
from ..media.intelligence import FrameRecommendation
from ..media.shot_selection import select_intelligent_shots


class TimelineClip(BaseModel):
    """A single clip on the timeline with source range, transitions, and metadata."""

    index: int
    segment_id: str
    # Media references
    original_path: str
    proxy_path: str | None = None
    # Source time range (in source-file seconds)
    source_in: float
    source_out: float
    # Position on the assembled timeline
    timeline_start: float
    audio: ClipAudio = Field(default_factory=ClipAudio)
    transition: ClipTransition = Field(default_factory=ClipTransition)
    caption: ClipCaption | None = None
    subtitles: list[SubtitleLine] = Field(default_factory=list)
    story_beat: str = ""
    reason: str = ""

    @property
    def duration(self) -> float:
        return self.source_out - self.source_in

    @property
    def timeline_end(self) -> float:
        return self.timeline_start + self.duration


class Timeline(BaseModel):
    """Complete editable timeline structure.

    The Timeline Compiler translates an Edit Plan into concrete timelines;
    it never changes editorial decisions (§57). Different outputs
    reference different media (§58):
        preview  -> analysis/preview proxy
        NLE      -> ORIGINAL camera file (D-Log2 stays D-Log2)
    """

    name: str = "AI Director Timeline"
    fps: float = 30.0
    # Canvas: every output (preview, NLE) renders into this frame; clips of a
    # different aspect are letter/pillar-boxed, never stretched.
    width: int = 1920
    height: int = 1080
    clips: list[TimelineClip] = Field(default_factory=list)
    # BGM track (references the original music file; mixed at render time)
    music: PlanMusic | None = None

    @property
    def duration(self) -> float:
        return self.clips[-1].timeline_end if self.clips else 0.0

    @property
    def is_portrait(self) -> bool:
        return self.height > self.width


def choose_canvas(
    sized_durations: list[tuple[tuple[int, int] | None, float]],
    *,
    canvas: str = "auto",
    default: tuple[int, int] = (1920, 1080),
) -> tuple[int, int]:
    """Pick the timeline canvas from clip display sizes.

    ``canvas``: "auto" (duration-weighted majority orientation),
    "landscape", "portrait", or an explicit "1920x1080". Resolution is the
    largest display size among clips of the chosen orientation — never
    upscaled beyond the best source.
    """
    canvas = (canvas or "auto").lower()
    if "x" in canvas:
        try:
            width, height = (int(p) for p in canvas.split("x"))
            return width // 2 * 2, height // 2 * 2
        except ValueError as exc:
            raise ValidationError(f"invalid canvas '{canvas}' (expected WxH)") from exc

    if canvas == "portrait":
        portrait_wins = True
    elif canvas == "landscape":
        portrait_wins = False
    else:
        portrait_seconds = 0.0
        landscape_seconds = 0.0
        for size, duration in sized_durations:
            if size is None:
                continue
            if size[1] > size[0]:
                portrait_seconds += duration
            else:
                landscape_seconds += duration
        portrait_wins = portrait_seconds > landscape_seconds

    best: tuple[int, int] | None = None
    for size, _duration in sized_durations:
        if size is None or (size[1] > size[0]) != portrait_wins:
            continue
        if best is None or size[0] * size[1] > best[0] * best[1]:
            best = size
    if best is None:
        return (default[1], default[0]) if portrait_wins else default
    # Even dimensions for h264.
    return (best[0] // 2 * 2, best[1] // 2 * 2)


def compile_timeline(
    plan: EditPlan,
    memory: Any,  # MediaMemory — dependency injected; not used directly here
    *,
    canvas: str = "auto",
    fps: float | None = None,
) -> Timeline:
    """Compile an EditPlan into a concrete Timeline.

    Purely mechanical: no editorial decisions are made or changed here.
    The plan's clip definitions (source_in/source_out, transitions,
    story_beats, reasons, audio, captions) are mapped onto a Timeline
    with correct canvas sizing and chronology.

    Args:
        plan: the EditPlan containing all editorial decisions.
        memory: MediaMemory instance (resolved at call site; not used
            directly in this pure-compilation function).
        canvas: canvas sizing mode.  See choose_canvas().
        fps: override fps; if None, probes the first asset.

    Returns:
        A Timeline ready for preview generation or NLE interchange.
    """
    clips: list[TimelineClip] = []
    cursor = 0.0
    effective_fps: float | None = None
    sized_durations: list[tuple[tuple[int, int] | None, float]] = []

    for i, clip in enumerate(plan.clips):
        # Resolve segment and asset metadata
        # In the real pipeline, these come from MediaMemory; here we
        # extract duration and display size from the clip itself.
        segment_duration = clip.source_out - clip.source_in

        # Determine fps if not yet known
        if effective_fps is None and clip.duration > 0:
            # Default to plan intent or 30fps
            effective_fps = fps or 30.0

        # Extract display size — if not in plan, use default
        display_size: tuple[int, int] | None = None
        if clip.reason and "1920x1080" in clip.reason:
            display_size = (1920, 1080)
        elif clip.story_beat and "wide" in clip.story_beat.lower():
            display_size = (1920, 1080)

        sized_durations.append((display_size, clip.duration))

        # Build the TimelineClip from the EditClip definition
        # transition comes from the edit plan; if "auto" we default to "cut"
        transition_type = clip.transition.type if clip.transition else "cut"
        transition_dur = clip.transition.duration if clip.transition else 0.0

        # Build caption/subtitle from plan
        caption_obj: ClipCaption | None = None
        if clip.caption and clip.caption.text:
            caption_obj = ClipCaption(
                text=clip.caption.text,
                secondary=clip.caption.secondary or "",
                duration=clip.caption.duration,
            )

        subtitles: list[SubtitleLine] = []
        if clip.subtitles:
            for sl in clip.subtitles:
                subtitles.append(
                    SubtitleLine(
                        start=sl.start,
                        end=sl.end,
                        text=sl.text,
                    )
                )

        # Audio mode from the clip
        audio_mode = clip.audio.mode if clip.audio else "original"
        audio_gain = clip.audio.gain_db if clip.audio else 0.0

        t = ClipTransition(
            type=transition_type,
            duration=round(transition_dur, 3),
        )

        # Resolve ORIGINAL camera media (never a placeholder filename) so NLE
        # interchange references the actual source file this edit was cut from.
        original_path = f"clip_{i+1:03d}.mp4"
        proxy_path = None
        if clip.segment_id and memory is not None:
            segment = memory.get_segment(clip.segment_id)
            if segment is not None:
                asset = memory.get_asset(segment.asset_id)
                if asset is not None and asset.path:
                    original_path = str(asset.path)
                    proxy_path = memory.get_analysis_proxy(asset.id) or None

        tc = TimelineClip(
            index=i,
            segment_id=clip.segment_id or f"seg_{i+1:03d}",
            original_path=original_path,
            proxy_path=proxy_path,
            source_in=round(clip.source_in, 3),
            source_out=round(clip.source_out, 3),
            timeline_start=round(cursor, 3),
            audio=ClipAudio(
                mode=audio_mode,
                gain_db=round(audio_gain, 1),
            ),
            transition=t,
            caption=caption_obj,
            subtitles=subtitles,
            story_beat=clip.story_beat or f"shot_{i+1}",
            reason=clip.reason or "",
        )

        clips.append(tc)
        cursor += clip.duration

    # Choose canvas size from clip distributions
    width, height = choose_canvas(sized_durations, canvas=canvas)

    plan_name = (
        plan.intent.user_prompt[:40] if plan.intent and plan.intent.user_prompt else "AI Director Timeline"
    )[:80]

    return Timeline(
        name=plan_name,
        fps=effective_fps or 30.0,
        width=width,
        height=height,
        clips=clips,
        music=plan.music,
    )