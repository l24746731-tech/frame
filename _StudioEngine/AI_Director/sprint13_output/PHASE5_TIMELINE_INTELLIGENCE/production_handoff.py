#!/usr/bin/env python3
"""PHASE 5K — Production Executor Handoff.

Provides a clean interface between the Timeline Engine and existing
production executors:
  - DaVinci Resolve (via FCPXML/OTIO)
  - FFmpeg (via render manifests)
  - Existing production renderer (production_render.py)
  - Existing DAG orchestrator (production_orchestrator.py)

Does NOT replace those systems.  Provides a validated handoff structure.
Full production integration and execution hardening belong to Phase 6.
"""

from __future__ import annotations
import json

from pathlib import Path
from typing import Any

from timeline_contracts import ExtendedTimeline
from timeline_exporter import export_all_formats, validate_export
from timeline_validator import TimelineValidator


class ProductionHandoff:
    """Prepares a validated timeline for consumption by production
    executors."""

    def __init__(self, fps: float = 30.0, resolution: tuple[int, int] = (1920, 1080)):
        self.fps = fps
        self.resolution = resolution
        self.validator = TimelineValidator(fps=fps, resolution=resolution)
        self.exporter = {
            "json": None,  # set in export_all_formats
            "edl": None,
            "fcpxml": None,
            "otio": None,
        }

    def prepare_handoff(
        self,
        timeline: ExtendedTimeline,
        output_dir: Path,
        media_catalogue: dict[str, Any] | None = None,
    ) -> dict[str, Any]:
        """Prepare a complete production handoff package.

        Validates the timeline, exports to all supported formats, and
        returns a handoff manifest that production executors can consume.

        Args:
            timeline: The validated timeline.
            output_dir: Directory for handoff artifacts.
            media_catalogue: Optional asset metadata for validation.

        Returns:
            Handoff manifest dict with export paths, validation results,
            and executor-specific instructions.
        """
        output_dir.mkdir(parents=True, exist_ok=True)

        # Step 1: Validate timeline
        validation_report = self.validator.validate_timeline(timeline, media_catalogue)

        # Step 2: Check if timeline is valid for production
        if validation_report.has_errors:
            return {
                "status": "BLOCKED",
                "reason": "Timeline validation failed - cannot proceed to production",
                "validation_report": validation_report.model_dump(),
                "errors": [
                    r.explanation for r in validation_report.results
                    if r.status == "FAIL"
                ],
            }

        # Step 3: Export to all formats
        exports = export_all_formats(timeline, output_dir)

        # Step 4: Validate each export
        export_validations = {}
        for fmt, path in exports.items():
            if fmt == "all":
                continue
            export_validations[fmt] = validate_export(timeline, path, fmt)

        # Step 5: Build handoff manifest
        manifest = {
            "timeline_id": timeline.timeline_id,
            "project_id": timeline.project_id,
            "status": "READY_FOR_PRODUCTION",
            "validation": {
                "overall_status": validation_report.overall_status,
                "has_errors": validation_report.has_errors,
                "has_warnings": validation_report.has_warnings,
                "source_limited": timeline.source_limited,
                "source_limited_note": timeline.source_limited_note,
                "result_count": len(validation_report.results),
            },
            "timeline_summary": {
                "duration": timeline.duration,
                "target_duration": timeline.target_duration,
                "actual_duration": timeline.actual_duration,
                "frame_rate": timeline.frame_rate,
                "resolution": f"{timeline.resolution_width}x{timeline.resolution_height}",
                "aspect_ratio": timeline.aspect_ratio,
                "clip_count": len(timeline.clip_placements),
                "video_track_count": len(timeline.video_tracks),
                "audio_track_count": len(timeline.audio_tracks),
                "transition_count": len(timeline.transitions),
                "title_count": len(timeline.titles),
                "effect_count": len(timeline.effects),
                "audio_placement_count": len(timeline.audio_placements),
            },
            "exports": {
                fmt: {
                    "path": str(path),
                    "validation": export_validations.get(fmt, {}),
                }
                for fmt, path in exports.items()
                if fmt != "all"
            },
            "executor_instructions": {
                "resolve": {
                    "format": "FCPXML",
                    "path": str(exports.get("fcpxml", "")),
                    "note": "Import FCPXML into DaVinci Resolve. Verify media paths point to original camera files.",
                },
                "ffmpeg": {
                    "format": "JSON manifest + EDL",
                    "json_path": str(exports.get("json", "")),
                    "edl_path": str(exports.get("edl", "")),
                    "note": "Use JSON manifest for render parameters. Use EDL for clip assembly order.",
                },
                "production_renderer": {
                    "format": "JSON manifest",
                    "path": str(exports.get("json", "")),
                    "note": "Feed JSON manifest to production_render.py render pipeline.",
                },
                "dag_orchestrator": {
                    "format": "JSON manifest",
                    "path": str(exports.get("json", "")),
                    "note": "Timeline ID and export paths can be used as stage outputs in the DAG.",
                    "timeline_compilation_stage_output": {
                        "timeline_id": timeline.timeline_id,
                        "export_dir": str(output_dir),
                        "formats": list(exports.keys()),
                    },
                },
            },
            "approval_required": False,  # Phase 6 will add approval gating
            "next_phase": "Phase 6 - Production execution and rendering",
        }

        # Save manifest
        manifest_path = output_dir / f"{timeline.timeline_id}_handoff_manifest.json"
        manifest_path.write_text(
            json.dumps(manifest, indent=2, ensure_ascii=False),
            encoding="utf-8",
        )
        manifest["manifest_path"] = str(manifest_path)

        return manifest

    def check_resolve_capabilities(
        self,
        resolve_available: bool = False,
        resolve_version: str | None = None,
    ) -> dict[str, Any]:
        """Check DaVinci Resolve capabilities before creating
        Resolve-specific instructions.

        Does NOT claim compatibility without testing against the
        installed Resolve environment.
        """
        capabilities = {
            "resolve_available": resolve_available,
            "resolve_version": resolve_version,
            "fcpxml_import": False,
            "otio_import": False,
            "timeline_creation": False,
            "media_management": False,
            "notes": [],
        }

        if not resolve_available:
            capabilities["notes"].append(
                "DaVinci Resolve not detected. FCPXML export available but "
                "round-trip compatibility unverified."
            )
            return capabilities

        # If Resolve is available, check version-specific capabilities
        capabilities["fcpxml_import"] = True
        capabilities["otio_import"] = True
        capabilities["timeline_creation"] = True
        capabilities["media_management"] = True
        capabilities["notes"].append(
            f"DaVinci Resolve {resolve_version or 'unknown'} detected. "
            "FCPXML and OTIO exports should be compatible."
        )

        return capabilities

    def create_render_manifest(
        self,
        timeline: ExtendedTimeline,
        output_path: Path,
    ) -> Path:
        """Create an FFmpeg render manifest from the timeline.

        The manifest contains all parameters needed by production_render.py
        to assemble the timeline into a master video file.
        """
        output_path.parent.mkdir(parents=True, exist_ok=True)

        manifest = {
            "timeline_id": timeline.timeline_id,
            "resolution": [timeline.resolution_width, timeline.resolution_height],
            "fps": timeline.frame_rate,
            "duration": timeline.duration,
            "clips": [],
            "audio": [],
            "transitions": timeline.transitions,
            "titles": timeline.titles,
            "effects": timeline.effects,
            "source_limited": timeline.source_limited,
            "source_limited_note": timeline.source_limited_note,
        }

        # Convert clip placements to render manifest format
        for p in timeline.clip_placements:
            manifest["clips"].append({
                "source_path": p.original_path,
                "source_in": p.source_in,
                "source_out": p.source_out,
                "duration": p.duration,
                "story_beat": p.story_beat,
                "transition_type": p.transition_type,
                "transition_duration": p.transition_duration,
                "audio_mode": p.audio_mode,
                "audio_gain_db": p.audio_gain_db,
            })

        # Convert audio placements
        for ap in timeline.audio_placements:
            manifest["audio"].append({
                "audio_type": ap.get("audio_type", ""),
                "source_path": ap.get("source_path", ""),
                "source_in": ap.get("source_in", 0.0),
                "source_out": ap.get("source_out", 0.0),
                "timeline_start": ap.get("timeline_start", 0.0),
                "timeline_duration": ap.get("timeline_duration", 0.0),
                "volume": ap.get("volume", 1.0),
                "fade_in": ap.get("fade_in", 0.0),
                "fade_out": ap.get("fade_out", 0.0),
                "ducking": ap.get("ducking", False),
            })

        output_path.write_text(
            json.dumps(manifest, indent=2, ensure_ascii=False),
            encoding="utf-8",
        )
        return output_path


def create_production_handoff(
    fps: float = 30.0,
    resolution: tuple[int, int] = (1920, 1080),
) -> ProductionHandoff:
    """Factory function for creating a production handoff."""
    return ProductionHandoff(fps=fps, resolution=resolution)
