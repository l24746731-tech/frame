#!/usr/bin/env python3
"""PHASE 5I — Timeline Export and Interchange.

Exports ExtendedTimeline to multiple formats:
  - Internal JSON (complete timeline with all metadata)
  - CMX3600 EDL (via existing exporter)
  - FCPXML (via existing exporter)
  - OpenTimelineIO (via existing exporter)

Adapts ExtendedTimeline to the existing Sprint 11 Timeline model for
compatibility with existing exporters.  Only implements formats that can
be genuinely validated against the timeline structure.

Does NOT claim complete Resolve round-trip compatibility without testing
against the installed Resolve environment.
"""

from __future__ import annotations

import json
from pathlib import Path
from typing import Any

# Import existing Sprint 11 timeline model and exporters
# Add src to path so that aidirector.timeline.model can be imported as a package
import sys
_src_dir = str(Path(__file__).resolve().parent.parent.parent / "src")
if _src_dir not in sys.path:
    sys.path.insert(0, _src_dir)

try:
    from aidirector.timeline.model import Timeline as S11Timeline, TimelineClip as S11TimelineClip
    from aidirector.timeline.edl import export_edl as s11_export_edl
    from aidirector.timeline.fcpxml import export_fcpxml as s11_export_fcpxml
    from aidirector.timeline.otio import export_otio as s11_export_otio
    _S11_AVAILABLE = True
except ImportError:
    _S11_AVAILABLE = False
    S11Timeline = None
    S11TimelineClip = None
    s11_export_edl = None
    s11_export_fcpxml = None
    s11_export_otio = None

from timeline_contracts import ExtendedTimeline


def extended_to_s11_timeline(extended: ExtendedTimeline) -> S11Timeline:
    """Convert an ExtendedTimeline to the Sprint 11 Timeline model.

    This adapts the multitrack ExtendedTimeline to the single-track
    S11 Timeline for export compatibility.  Only V1 clips are exported
    to EDL/FCPXML; titles and audio are carried where supported.
    """
    s11_clips = []
    for i, placement in enumerate(extended.clip_placements):
        # Map transition type to S11 format
        trans_type = placement.transition_type
        if trans_type not in ("cut", "crossfade"):
            trans_type = "crossfade" if trans_type in ("cross_dissolve", "dissolve") else "cut"

        # Build caption
        caption = None
        if placement.caption_text:
            from aidirector.timeline.model import ClipCaption as S11ClipCaption
            caption = S11ClipCaption(
                text=placement.caption_text,
                secondary="",
                duration=placement.caption_duration,
            )

        # Build subtitles (empty for now - would come from transcript)
        subtitles = []

        # Build audio
        from aidirector.timeline.model import ClipAudio as S11ClipAudio, ClipTransition as S11ClipTransition
        audio = S11ClipAudio(
            mode=placement.audio_mode,
            gain_db=placement.audio_gain_db,
        )
        transition = S11ClipTransition(
            type=trans_type,
            duration=placement.transition_duration,
        )

        s11_clips.append(S11TimelineClip(
            index=i,
            segment_id=placement.segment_id,
            original_path=placement.original_path,
            proxy_path=placement.proxy_path,
            source_in=placement.source_in,
            source_out=placement.source_out,
            timeline_start=placement.timeline_start,
            audio=audio,
            transition=transition,
            caption=caption,
            subtitles=subtitles,
            story_beat=placement.story_beat,
            reason=placement.reason,
        ))

    # Build music from audio placements
    music = None
    for ap in extended.audio_placements:
        if ap.get("audio_type", "") == "music":
            from aidirector.timeline.model import PlanMusic as S11PlanMusic
            music = S11PlanMusic(
                path=ap.get("source_path", ""),
                file_name=Path(ap.get("source_path", "")).name if ap.get("source_path") else "",
                duration=ap.get("timeline_duration", 0.0) or None,
                enabled=True,
                gain_db=20 * __import__("math").log10(ap.get("volume", 1.0)) if ap.get("volume", 1.0) > 0 else -60.0,
                fade_in=ap.get("fade_in", 1.5),
                fade_out=ap.get("fade_out", 3.0),
                ducking=ap.get("ducking", True),
                reason=ap.get("reason", ""),
            )
            break

    return S11Timeline(
        name=extended.name,
        fps=extended.frame_rate,
        width=extended.resolution_width,
        height=extended.resolution_height,
        clips=s11_clips,
        music=music,
    )


def export_json(timeline: ExtendedTimeline, output: Path) -> Path:
    """Export timeline as internal JSON with full metadata.

    Includes all tracks, placements, effects, titles, validation results,
    and frame-accurate timing information.
    """
    output.parent.mkdir(parents=True, exist_ok=True)

    export_data = {
        "timeline_id": timeline.timeline_id,
        "project_id": timeline.project_id,
        "name": timeline.name,
        "settings": {
            "resolution": f"{timeline.resolution_width}x{timeline.resolution_height}",
            "frame_rate": timeline.frame_rate,
            "aspect_ratio": timeline.aspect_ratio,
            "duration": timeline.duration,
            "target_duration": timeline.target_duration,
            "actual_duration": timeline.actual_duration,
            "source_limited": timeline.source_limited,
            "source_limited_note": timeline.source_limited_note,
        },
        "tracks": {
            "video": [
                {
                    "track_id": t.track_id,
                    "track_type": t.track_type,
                    "name": t.name,
                    "clip_count": len(t.clips),
                }
                for t in timeline.video_tracks
            ],
            "audio": [
                {
                    "track_id": t.track_id,
                    "track_type": t.track_type,
                    "name": t.name,
                    "clip_count": len(t.clips),
                }
                for t in timeline.audio_tracks
            ],
        },
        "clip_placements": [
            {
                "clip_index": p.clip_index,
                "segment_id": p.segment_id,
                "original_path": p.original_path,
                "proxy_path": p.proxy_path,
                "source_in": p.source_in,
                "source_out": p.source_out,
                "timeline_start": p.timeline_start,
                "timeline_end": p.timeline_end,
                "duration": p.duration,
                "story_beat": p.story_beat,
                "reason": p.reason,
                "priority": p.priority,
                "playback_speed": p.playback_speed,
                "track_id": p.track_id,
                "transition_type": p.transition_type,
                "transition_duration": p.transition_duration,
                "caption_text": p.caption_text,
                "caption_duration": p.caption_duration,
                "audio_mode": p.audio_mode,
                "audio_gain_db": p.audio_gain_db,
                "effects": [
                    {
                        "effect_id": e.effect_id,
                        "effect_type": e.effect_type,
                        "target_type": e.target_type,
                        "target_id": e.target_id,
                        "start_frame": e.start_frame,
                        "end_frame": e.end_frame,
                        "parameters": e.parameters,
                        "required_capability": e.required_capability,
                        "execution_method": e.execution_method,
                        "fallback": e.fallback,
                        "processing_cost": e.processing_cost,
                        "status": e.status,
                    }
                    for e in p.effects
                ],
            }
            for p in timeline.clip_placements
        ],
        "audio_placements": [ap.model_dump() if hasattr(ap, "model_dump") else ap for ap in timeline.audio_placements],
        "transitions": timeline.transitions,
        "titles": timeline.titles,
        "effects": [e.model_dump() if hasattr(e, "model_dump") else e for e in timeline.effects],
        "keyframes": timeline.keyframes,
        "audio_automation": timeline.audio_automation,
        "validation": {
            "status": timeline.validation_status,
            "report": timeline.validation_report.model_dump() if timeline.validation_report else None,
        },
        "metadata": {
            "creative_brief_id": timeline.creative_brief_id,
            "story_structure_id": timeline.story_structure_id,
            "generation_method": timeline.generation_method,
            "created_at": timeline.created_at,
        },
    }

    output.write_text(json.dumps(export_data, indent=2, ensure_ascii=False), encoding="utf-8")
    return output


def export_edl(timeline: ExtendedTimeline, output: Path) -> Path:
    """Export timeline as CMX3600 EDL.

    Adapts ExtendedTimeline to S11 Timeline and uses existing EDL exporter.
    Only V1 clips are exported.
    """
    s11_timeline = extended_to_s11_timeline(timeline)
    return s11_export_edl(s11_timeline, output)


def export_fcpxml(timeline: ExtendedTimeline, output: Path) -> Path:
    """Export timeline as FCPXML.

    Adapts ExtendedTimeline to S11 Timeline and uses existing FCPXML exporter.
    Includes titles as connected clips and BGM as connected audio.
    """
    s11_timeline = extended_to_s11_timeline(timeline)
    return s11_export_fcpxml(s11_timeline, output)


def export_otio(timeline: ExtendedTimeline, output: Path) -> Path:
    """Export timeline as OpenTimelineIO JSON.

    Adapts ExtendedTimeline to S11 Timeline and uses existing OTIO exporter.
    """
    s11_timeline = extended_to_s11_timeline(timeline)
    return s11_export_otio(s11_timeline, output)


def export_all_formats(
    timeline: ExtendedTimeline,
    output_dir: Path,
) -> dict[str, Path]:
    """Export timeline to all supported formats.

    Returns a dict mapping format name to output path.
    """
    output_dir.mkdir(parents=True, exist_ok=True)

    results: dict[str, Path] = {}

    # Internal JSON (complete)
    json_path = output_dir / f"{timeline.timeline_id}_timeline.json"
    results["json"] = export_json(timeline, json_path)

    # EDL
    edl_path = output_dir / f"{timeline.timeline_id}.edl"
    results["edl"] = export_edl(timeline, edl_path)

    # FCPXML
    fcpxml_path = output_dir / f"{timeline.timeline_id}.fcpxml"
    results["fcpxml"] = export_fcpxml(timeline, fcpxml_path)

    # OTIO
    otio_path = output_dir / f"{timeline.timeline_id}.otio"
    results["otio"] = export_otio(timeline, otio_path)

    return results


def validate_export(
    timeline: ExtendedTimeline,
    export_path: Path,
    format_name: str,
) -> dict[str, Any]:
    """Validate an exported timeline file.

    Checks that the file exists, is non-empty, and contains expected
    structure for the format.
    """
    result: dict[str, Any] = {
        "format": format_name,
        "path": str(export_path),
        "exists": False,
        "non_empty": False,
        "valid_structure": False,
        "errors": [],
    }

    if not export_path.is_file():
        result["errors"].append(f"Export file not found: {export_path}")
        return result

    result["exists"] = True
    size = export_path.stat().st_size
    result["file_size_bytes"] = size

    if size == 0:
        result["errors"].append("Export file is empty")
        return result

    result["non_empty"] = True

    # Format-specific validation
    if format_name == "json":
        try:
            data = json.loads(export_path.read_text(encoding="utf-8"))
            if "timeline_id" in data and "clip_placements" in data:
                result["valid_structure"] = True
            else:
                result["errors"].append("JSON missing required fields: timeline_id, clip_placements")
        except json.JSONDecodeError as exc:
            result["errors"].append(f"Invalid JSON: {exc}")

    elif format_name == "edl":
        content = export_path.read_text(encoding="utf-8")
        if "TITLE:" in content and "FCM:" in content:
            result["valid_structure"] = True
        else:
            result["errors"].append("EDL missing required headers: TITLE, FCM")

    elif format_name == "fcpxml":
        content = export_path.read_text(encoding="utf-8")
        if "<fcpxml" in content and "<sequence" in content:
            result["valid_structure"] = True
        else:
            result["errors"].append("FCPXML missing required elements: fcpxml, sequence")

    elif format_name == "otio":
        try:
            data = json.loads(export_path.read_text(encoding="utf-8"))
            if data.get("OTIO_SCHEMA") == "Timeline.1":
                result["valid_structure"] = True
            else:
                result["errors"].append("OTIO missing required schema: Timeline.1")
        except json.JSONDecodeError as exc:
            result["errors"].append(f"Invalid JSON: {exc}")

    return result


def create_timeline_exporter() -> dict[str, Any]:
    """Factory returning export functions."""
    return {
        "json": export_json,
        "edl": export_edl,
        "fcpxml": export_fcpxml,
        "otio": export_otio,
        "all": export_all_formats,
        "validate": validate_export,
    }
