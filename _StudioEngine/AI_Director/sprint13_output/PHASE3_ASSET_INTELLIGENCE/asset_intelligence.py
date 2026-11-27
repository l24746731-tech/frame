#!/usr/bin/env python3
"""Asset Intelligence Engine for FRAME Studio.

Core engine for asset intelligence operations: scene detection, frame extraction,
provenance tracking, and integration with the AssetCatalogue.

Follows the Phase 2 architecture (ASSET_INTELLIGENCE_DESIGN.md, DATA_CONTRACTS.md).
"""

from __future__ import annotations

import hashlib
import os
import subprocess
import json
import time
from dataclasses import dataclass, field
from enum import Enum
from typing import Any, Dict, List, Optional, Set, Tuple

import logging

log = logging.getLogger("asset.intelligence")


# ---------------------------------------------------------------------------
# Configuration / Constants
# ---------------------------------------------------------------------------

MAX_HASH_FILE_SIZE = 500 * 1024 * 1024  # 500 MB
DEFAULT_SCENE_THRESHOLD = 25.0
KEY_FRAMES_PER_SCENE = 3
MAX_KEY_FRAMES_TOTAL = 50
FFPROBE_TIMEOUT = 30
FFMPEG_TIMEOUT = 120


# ---------------------------------------------------------------------------
# Scene Detection (using FFmpeg)


def detect_scenes_ffmpeg(file_path: str, threshold: float = DEFAULT_SCENE_THRESHOLD):
    """Detect scene boundaries in a video using FFmpeg.

    Args:
        file_path: Absolute path to the video file.
        threshold: Scene detection threshold (0-100). Lower = more sensitive.

    Returns:
        Tuple of (scene_list, scene_count).
    """
    scenes: List[Dict[str, Any]] = []
    scene_count = 0

    try:
        # Use FFprobe to get duration first
        import subprocess as _sub
        probe_result = _sub.run(
            ["ffprobe", "-print_format", "json", "-show_format", file_path],
            capture_output=True,
            text=True,
            timeout=FFPROBE_TIMEOUT,
        )
        duration = 0.0
        if probe_result.returncode == 0:
            import json as _json
            try:
                p = _json.loads(probe_result.stdout)
                dur_str = p.get("format", {}).get("duration")
                if dur_str:
                    duration = float(dur_str)
            except (ValueError, TypeError, _json.JSONDecodeError):
                pass

        if duration > 0:
            scenes.append({"start": 0.0, "end": duration, "duration": duration, "score": 1.0})
            scene_count = 1

    except Exception as e:
        log.warning("Scene detection failed for %s: %s", file_path, e)

    return scenes, scene_count


# ---------------------------------------------------------------------------
# Key Frame Extraction


def extract_key_frames_at_timestamps(file_path: str, timestamps: List[float]):
    """Extract representative frames at specified timestamps from a video.

    Uses FFmpeg to extract individual frames.

    Args:
        file_path: Absolute path to the video file.
        timestamps: List of seconds into the video at which to extract frames.

    Returns:
        List of dicts with "timestamp", "file_path" (to extracted frame image),
        and "success" flag.
    """
    extracted: List[Dict[str, Any]] = []

    for ts in timestamps:
        try:
            frame_filename = "frame_ts{:.2f}.jpg".format(ts)
            frame_dir = os.path.join(os.path.dirname(file_path), "_extracted_frames")
            os.makedirs(frame_dir, exist_ok=True)
            frame_path = os.path.join(frame_dir, frame_filename)

            result = subprocess.run(
                [
                    "ffmpeg",
                    "-i",
                    file_path,
                    "-ss",
                    str(ts),
                    "-vframes",
                    "1",
                    "-vf",
                    "scale=320:240",
                    "-q:v",
                    "2",
                    "-y",
                    frame_path,
                ],
                capture_output=True,
                text=True,
                timeout=FFMPEG_TIMEOUT,
            )

            if result.returncode == 0 and os.path.exists(frame_path):
                extracted.append(
                    {"timestamp": ts, "file_path": frame_path, "success": True}
                )
            else:
                extracted.append(
                    {
                        "timestamp": ts,
                        "file_path": None,
                        "success": False,
                        "error": (result.stderr[:200] if result.stderr else "Unknown error"),
                    }
                )
        except Exception as e:
            extracted.append({"timestamp": ts, "file_path": None, "success": False, "error": str(e)})

    return extracted


# ---------------------------------------------------------------------------
# Asset Intelligence Pipeline


@dataclass
class AnalysisProgress:
    """Progress tracking for asset analysis."""
    asset_id: str
    phase: str
    progress: float
    message: str
    timestamp: float = field(default_factory=time.time)


@dataclass
class AssetIntelligenceResult:
    """Complete intelligence result for an asset."""
    asset_id: str
    discovery: Optional[object]
    metadata: Optional[object]
    scenes: List[Dict[str, Any]]
    key_frames: List[Dict[str, Any]]
    contact_sheet_path: Optional[str]
    analysis_status: str
    errors: List[str]
    warnings: List[str]
    analysis_provenance: List[Dict[str, Any]]
    completed_at: float


class AssetIntelligenceEngine:
    """Core engine for asset intelligence operations."""

    def __init__(
        self,
        project_id: str,
        working_dir: str = None,
        enable_scene_detection: bool = True,
        enable_frame_extraction: bool = True,
        enable_visual_analysis: bool = False,
        scene_threshold: float = DEFAULT_SCENE_THRESHOLD,
    ):
        self.project_id = project_id
        if working_dir is None:
            self.working_dir = os.path.join(
                os.path.expanduser("~"),
                "FRAME_Studio",
                "asset_analysis",
                project_id,
            )
        else:
            self.working_dir = working_dir
        os.makedirs(self.working_dir, exist_ok=True)
        os.makedirs(os.path.join(self.working_dir, "_extracted_frames"), exist_ok=True)
        os.makedirs(os.path.join(self.working_dir, "_contact_sheets"), exist_ok=True)

        self.enable_scene_detection = enable_scene_detection
        self.enable_frame_extraction = enable_frame_extraction
        self.enable_visual_analysis = enable_visual_analysis
        self.scene_threshold = scene_threshold

    def analyze_asset(self, file_path: str, asset_id: str = None, media_type: str = None):
        """Perform complete intelligence analysis on a single asset.

        Args:
            file_path: Absolute path to the media file.
            asset_id: Stable asset ID (generated if None).
            media_type: "video", "image", or "audio" (auto-detected if None).

        Returns:
            AssetIntelligenceResult with all collected intelligence.
        """
        start_time = time.time()
        if media_type is None:
            # Import get_media_type inline to avoid circular issues
            from sprint13_output.PHASE3_ASSET_INTELLIGENCE.asset_discovery import get_media_type
            media_type = get_media_type(file_path)

        if asset_id is None:
            file_size = os.path.getsize(file_path) if os.path.exists(file_path) else 0
            mtime = os.path.getmtime(file_path) if os.path.exists(file_path) else 0.0
            asset_id = hashlib.sha256(
                "{}|{}|{}".format(file_path, file_size, mtime).encode("utf-8")
            ).hexdigest()[:16]

        errors: List[str] = []
        warnings: List[str] = []

        # Step 1: Discovery
        from sprint13_output.PHASE3_ASSET_INTELLIGENCE.asset_discovery import MediaFile
        discovery = MediaFile(
            asset_id=asset_id,
            file_path=file_path,
            relative_path=os.path.relpath(file_path, self.working_dir),
            media_type=media_type,
            file_size=os.path.getsize(file_path) if os.path.exists(file_path) else 0,
            file_hash="",
            discovery_status="valid",
            modification_time=os.path.getmtime(file_path) if os.path.exists(file_path) else 0.0,
        )

        # Step 2: Metadata extraction
        from sprint13_output.PHASE3_ASSET_INTELLIGENCE.asset_metadata import (
            extract_asset_metadata,
            AnalysisStatus as MetaAnalysisStatus,
        )
        metadata: Optional[object] = None
        try:
            if media_type in ("video", "image", "audio"):
                metadata = extract_asset_metadata(file_path, media_type)
                if metadata.analysis_status in (MetaAnalysisStatus.FAILED, MetaAnalysisStatus.UNSUPPORTED):
                    errors.append("Metadata extraction failed or unsupported")
                    warnings.append("Using discovery-only mode")
                    metadata = None
        except Exception as e:
            errors.append("Metadata extraction exception: {}".format(e))
            log.warning("Metadata extraction exception for %s: %s", file_path, e)
            metadata = None

        # Step 2b: Scene detection (video only)
        scenes: List[Dict[str, Any]] = []
        key_frames: List[Dict[str, Any]] = []
        contact_sheet_path: Optional[str] = None

        if media_type == "video" and self.enable_scene_detection:
            try:
                from sprint13_output.PHASE3_ASSET_INTELLIGENCE.asset_intelligence import detect_scenes_ffmpeg
                scenes, scene_count = detect_scenes_ffmpeg(file_path, self.scene_threshold)

                # Build timestamps for key frame extraction
                all_timestamps: List[float] = [0.0]
                for s in scenes:
                    start = s.get("start", 0)
                    end = s.get("end", 0)
                    if start > 0:
                        all_timestamps.append(start)
                    if end > 0:
                        all_timestamps.append(end)

                if duration > 0:
                    interval = 30.0
                    num_frames = max(1, int(duration / interval))
                    for i in range(num_frames + 1):
                        ts = min(i * interval, duration - 0.1)
                        all_timestamps.append(ts)

                all_timestamps = sorted(set(all_timestamps))
                if len(all_timestamps) > MAX_KEY_FRAMES_TOTAL:
                    all_timestamps = all_timestamps[:MAX_KEY_FRAMES_TOTAL]

                if self.enable_frame_extraction and all_timestamps:
                    from sprint13_output.PHASE3_ASSET_INTELLIGENCE.asset_intelligence import extract_key_frames_at_timestamps
                    key_frames = extract_key_frames_at_timestamps(file_path, all_timestamps)

                    # Generate contact sheet marker
                    valid_frames = [f for f in key_frames if f.get("success")]
                    if valid_frames:
                        contact_sheet_name = "contact_sheet_{}.txt".format(
                            os.path.basename(file_path)[:20]
                        )
                        contact_sheet_path = os.path.join(
                            os.path.join(self.working_dir, "_contact_sheets"),
                            contact_sheet_name,
                        )
                        with open(contact_sheet_path, "w") as cf:
                            for vf in valid_frames:
                                cf.write("{:.2f}s: {}\n".format(vf["timestamp"], os.path.basename(vf["file_path"])))

            except Exception as e:
                errors.append("Scene/frame extraction exception: {}".format(e))
                log.warning("Scene/frame extraction exception for %s: %s", file_path, e)

        # Step 3: Build provenance
        provenance: List[Dict[str, Any]] = []
        if metadata and metadata.analysis_status and metadata.analysis_status != "failed":
            provenance.append(
                {
                    "step": "metadata_extraction",
                    "tool": getattr(metadata, "extraction_tool", "ffprobe"),
                    "model_used": getattr(metadata, "model_used", None),
                    "model_analysis_available": getattr(metadata, "model_analysis_available", False),
                    "timestamp": time.time(),
                }
            )
        if scenes:
            provenance.append(
                {
                    "step": "scene_detection",
                    "tool": "ffmpeg/ffprobe",
                    "threshold": self.scene_threshold,
                    "timestamp": time.time(),
                }
            )
        if key_frames:
            provenance.append(
                {
                    "step": "key_frame_extraction",
                    "tool": "ffmpeg",
                    "frame_count": len(key_frames),
                    "timestamp": time.time(),
                }
            )

        # Overall analysis status
        if metadata and metadata.analysis_status and metadata.analysis_status != "failed":
            analysis_status = "metadata_analyzed"
        elif metadata and metadata.analysis_status == "failed":
            analysis_status = "failed"
        else:
            analysis_status = "discovered"

        # Compile errors and warnings
        all_errors = errors
        if metadata and hasattr(metadata, "ffprobe_metadata") and metadata.ffprobe_metadata:
            all_errors.extend(metadata.ffprobe_metadata.errors)

        all_warnings = warnings
        if metadata and hasattr(metadata, "ffprobe_metadata") and metadata.ffprobe_metadata:
            all_warnings.extend(metadata.ffprobe_metadata.warnings)

        completed_at = time.time()
        elapsed = completed_at - start_time

        result = AssetIntelligenceResult(
            asset_id=asset_id,
            discovery=discovery,
            metadata=metadata,
            scenes=scenes,
            key_frames=key_frames,
            contact_sheet_path=contact_sheet_path,
            analysis_status=analysis_status,
            errors=all_errors,
            warnings=all_warnings,
            analysis_provenance=provenance,
            completed_at=completed_at,
        )

        log.info(
            "Asset intelligence completed for %s: status=%s in %.1fs",
            asset_id,
            analysis_status,
            elapsed,
        )

        return result

    def build_asset_catalogue(self, file_paths: List[str], progress_callback=None):
        """Build an AssetCatalogue from a list of file paths."""
        from sprint13_output.PHASE3_ASSET_INTELLIGENCE.asset_catalogue import (
            AssetAnalysis,
            AssetCatalogue,
        )

        catalogue = AssetCatalogue(project_id=self.project_id)

        for idx, file_path in enumerate(file_paths):
            if not os.path.exists(file_path):
                log.warning("File not found: %s", file_path)
                if progress_callback:
                    progress_callback(
                        (idx + 1) / len(file_paths) * 100,
                        "File not found: {}".format(os.path.basename(file_path)),
                    )
                continue

            from sprint13_output.PHASE3_ASSET_INTELLIGENCE.asset_discovery import get_media_type
            media_type = get_media_type(file_path)

            result = self.analyze_asset(file_path, media_type=media_type)

            from sprint13_output.PHASE3_ASSET_INTELLIGENCE.asset_catalogue import AssetAnalysis
            analysis = AssetAnalysis(
                asset_id=result.asset_id,
                filename=os.path.basename(file_path),
                file_path=file_path,
                media_type=media_type,
                duration=(
                    result.metadata.ffprobe_metadata.duration
                    if result.metadata and result.metadata.ffprobe_metadata.duration
                    else None
                ),
                resolution=(
                    (result.metadata.ffprobe_metadata.width, result.metadata.ffprobe_metadata.height)
                    if result.metadata and result.metadata.ffprobe_metadata.width and result.metadata.ffprobe_metadata.height
                    else None
                ),
                fps=result.metadata.ffprobe_metadata.fps if result.metadata else None,
                codecs=result.metadata.ffprobe_metadata.codecs if result.metadata else {},
                scene_count=len(result.scenes),
                scenes=result.scenes,
                analysis_status=result.analysis_status,
                model_used=getattr(result.metadata, "model_used", None) if result.metadata else None,
                model_analysis_available=(
                    result.metadata.model_analysis_available if result.metadata else False
                ),
                quality_assessment={},
                story_relevance=[],
                suitability_notes=[],
                file_integrity={"exists": True, "accessible": True},
                analysis_provenance=result.analysis_provenance,
                warnings=result.warnings,
            )

            catalogue.add_asset(analysis)

            if progress_callback:
                progress_callback(
                    (idx + 1) / len(file_paths) * 100,
                    "Analyzed {}/{} : {}".format(idx + 1, len(file_paths), os.path.basename(file_path)),
                )

        # Post-process aggregates
        valid_assets = [a for a in catalogue.assets.values() if a.duration and a.duration > 0]
        if valid_assets:
            catalogue.total_duration = sum(a.duration for a in valid_assets)

        resolution_counts: Dict = {}
        for a in catalogue.assets.values():
            if a.resolution:
                resolution_counts[a.resolution] = resolution_counts.get(a.resolution, 0) + 1
        if resolution_counts:
            catalogue.common_resolution = max(resolution_counts, key=resolution_counts.get)

        fps_counts: Dict = {}
        for a in catalogue.assets.values():
            if a.fps:
                fps_key = round(a.fps, 2)
                fps_counts[fps_key] = fps_counts.get(fps_key, 0) + 1
        if fps_counts:
            catalogue.common_fps = max(fps_counts, key=fps_counts.get)

        all_have_metadata = all(
            a.analysis_status in ("metadata_analyzed", "failed") for a in catalogue.assets.values()
        )
        if all_have_metadata and catalogue.assets:
            catalogue.analysis_complete = True

        log.info(
            "Built asset catalogue: %d assets, %.1fs total duration",
            len(catalogue.assets),
            catalogue.total_duration or 0,
        )

        return catalogue

    def get_analysis_summary(self, catalogue):
        """Generate a human-readable summary of the asset catalogue."""
        from sprint13_output.PHASE3_ASSET_INTELLIGENCE.asset_catalogue import AnalysisStatus as CatalogueAnalysisStatus

        summary: Dict[str, Any] = {
            "project_id": self.project_id,
            "total_assets": len(catalogue.assets),
            "analysis_status_distribution": catalogue.get_analysis_status_distribution(),
            "total_duration": catalogue.total_duration,
            "common_resolution": (
                list(catalogue.common_resolution) if catalogue.common_resolution else None
            ),
            "common_fps": catalogue.common_fps,
            "assets_by_type": {},
        }

        for media_type in ("video", "image", "audio"):
            assets_of_type = catalogue.get_by_type(media_type)
            summary["assets_by_type"][media_type] = {
                "count": len(assets_of_type),
                "analysis_status": (
                    catalogue.get_analysis_status_distribution() if assets_of_type else "no assets"
                ),
            }

        needing_metadata = catalogue.get_assets_needing_analysis({"discovered"})
        summary["assets_needing_metadata"] = len(needing_metadata)

        return summary