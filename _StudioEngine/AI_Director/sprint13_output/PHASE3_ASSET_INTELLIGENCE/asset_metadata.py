#!/usr/bin/env python3
"""Asset Metadata Extraction using FFprobe.

Extracts technical metadata from video, image, and audio files using FFprobe.

Follows the Phase 2 architecture design for metadata extraction with proper
transparency, error handling, and integration points.

KEY PRINCIPLE: Metadata extraction does NOT imply visual understanding.
All extracted fields are purely technical; semantic claims require model analysis
with explicit model_analysis_available flag.
"""

from __future__ import annotations

import json
import os
import subprocess
from dataclasses import dataclass, field
from enum import Enum
from typing import Any, Dict, List, Optional, Tuple

import logging

log = logging.getLogger("asset.metadata")


class AnalysisStatus(Enum):
    """Status of metadata analysis."""
    METADATA_ANALYZED = "metadata_analyzed"
    PARTIALLY_ANALYZED = "partially_analyzed"
    FAILED = "failed"
    UNSUPPORTED = "unsupported"


@dataclass
class FFprobeMetadata:
    """Raw FFprobe probe result mapped to structured fields."""
    duration: Optional[float] = None
    """Duration in seconds."""

    resolution: Optional[Tuple[int, int]] = None
    """Width, height in pixels (e.g., (1920, 1080))."""

    fps: Optional[float] = None
    """Frame rate (frames per second)."""

    average_fps: Optional[float] = None
    """Average frame rate."""

    codecs: Optional[Dict[str, str]] = field(default_factory=dict)
    """Dict of stream_type -> codec name (e.g., {"video": "h264", "audio": "aac"})."""

    pixel_format: Optional[str] = None
    """Video pixel format (e.g., "yuv420p")."""

    bitrate: Optional[int] = None
    """Overall bitrate in bits per second."""

    audio_codec: Optional[str] = None
    """Audio codec."""

    audio_channels: Optional[int] = None
    """Number of audio channels."""

    audio_sample_rate: Optional[int] = None
    """Sample rate in Hz."""

    audio_bitrate: Optional[int] = None
    """Audio bitrate in bits per second."""

    video_codec: Optional[str] = None
    """Video codec."""

    pixel_aspect_ratio: Optional[str] = None
    """Pixel aspect ratio (e.g., "1:1")."""

    display_aspect_ratio: Optional[str] = None
    """Display aspect ratio (e.g., "16:9")."""

    format_name: Optional[str] = None
    """Container format name."""

    format_duration: Optional[float] = None
    """Format-reported duration."""

    format_size: Optional[int] = None
    """Format-reported file size."""

    image_width: Optional[int] = None
    """Image width in pixels."""

    image_height: Optional[int] = None
    """Image height in pixels."""

    image_format_name: Optional[str] = None
    """Image format name (e.g., "jpeg")."""

    rotation: Optional[int] = None
    """Rotation angle in degrees (90, 180, 270)."""

    errors: List[str] = field(default_factory=list)
    """List of errors encountered during analysis."""

    warnings: List[str] = field(default_factory=list)
    """List of warnings (non-fatal issues)."""


@dataclass
class ExtractedMetadata:
    """Structured metadata extracted from a media file."""
    asset_id: str
    """Asset identifier."""

    file_path: str
    """Path to the file."""

    media_type: str
    """\"video\", \"image\", or \"audio\"."""

    ffprobe_metadata: FFprobeMetadata
    """Parsed FFprobe metadata."""

    analysis_status: AnalysisStatus
    """Status of the analysis."""

    extraction_timestamp: float = field(default_factory=lambda: __import__("time").time())
    """When the metadata was extracted."""

    extraction_tool: str = "ffprobe"
    """Tool used for extraction."""

    model_used: Optional[str] = None
    """If model-assisted analysis, which model."""

    model_analysis_available: bool = False
    """Whether a vision model was used (should normally be False for metadata-only)."""

    def to_dict(self) -> Dict[str, Any]:
        """Serialize to dict for JSON persistence."""
        return {
            "asset_id": self.asset_id,
            "file_path": self.file_path,
            "media_type": self.media_type,
            "ffprobe_metadata": {
                "duration": self.ffprobe_metadata.duration,
                "resolution": (
                    list(self.ffprobe_metadata.resolution)
                    if self.ffprobe_metadata.resolution
                    else None
                ),
                "fps": self.ffprobe_metadata.fps,
                "average_fps": self.ffprobe_metadata.average_fps,
                "codecs": self.ffprobe_metadata.codecs,
                "pixel_format": self.ffprobe_metadata.pixel_format,
                "bitrate": self.ffprobe_metadata.bitrate,
                "audio_codec": self.ffprobe_metadata.audio_codec,
                "audio_channels": self.ffprobe_metadata.audio_channels,
                "audio_sample_rate": self.ffprobe_metadata.audio_sample_rate,
                "audio_bitrate": self.ffprobe_metadata.audio_bitrate,
                "video_codec": self.ffprobe_metadata.video_codec,
                "pixel_aspect_ratio": self.ffprobe_metadata.pixel_aspect_ratio,
                "display_aspect_ratio": self.ffprobe_metadata.display_aspect_ratio,
                "format_name": self.ffprobe_metadata.format_name,
                "format_duration": self.ffprobe_metadata.format_duration,
                "format_size": self.ffprobe_metadata.format_size,
                "image_width": self.ffprobe_metadata.image_width,
                "image_height": self.ffprobe_metadata.image_height,
                "image_format_name": self.ffprobe_metadata.image_format_name,
                "rotation": self.ffprobe_metadata.rotation,
                "analysis_status": self.ffprobe_metadata.analysis_status.value,
                "errors": self.ffprobe_metadata.errors,
                "warnings": self.ffprobe_metadata.warnings,
            },
            "analysis_status": self.analysis_status.value,
            "extraction_timestamp": self.extraction_timestamp,
            "extraction_tool": self.extraction_tool,
            "model_used": self.model_used,
            "model_analysis_available": self.model_analysis_available,
        }

    @classmethod
    def from_dict(cls, data: Dict[str, Any]) -> "ExtractedMetadata":
        """Deserialize from dict."""
        ffprobe_data = data.get("ffprobe_metadata", {})
        metadata = FFprobeMetadata(
            duration=ffprobe_data.get("duration"),
            resolution=(
                tuple(ffprobe_data["resolution"])
                if ffprobe_data.get("resolution")
                else None
            ),
            fps=ffprobe_data.get("fps"),
            average_fps=ffprobe_data.get("average_fps"),
            codecs=ffprobe_data.get("codecs", {}),
            pixel_format=ffprobe_data.get("pixel_format"),
            bitrate=ffprobe_data.get("bitrate"),
            audio_codec=ffprobe_data.get("audio_codec"),
            audio_channels=ffprobe_data.get("audio_channels"),
            audio_sample_rate=ffprobe_data.get("audio_sample_rate"),
            audio_bitrate=ffprobe_data.get("audio_bitrate"),
            video_codec=ffprobe_data.get("video_codec"),
            pixel_aspect_ratio=ffprobe_data.get("pixel_aspect_ratio"),
            display_aspect_ratio=ffprobe_data.get("display_aspect_ratio"),
            format_name=ffprobe_data.get("format_name"),
            format_duration=ffprobe_data.get("format_duration"),
            format_size=ffprobe_data.get("format_size"),
            image_width=ffprobe_data.get("image_width"),
            image_height=ffprobe_data.get("image_height"),
            image_format_name=ffprobe_data.get("image_format_name"),
            rotation=ffprobe_data.get("rotation"),
        )

        return cls(
            asset_id=data.get("asset_id", ""),
            file_path=data.get("file_path", ""),
            media_type=data.get("media_type", "video"),
            ffprobe_metadata=metadata,
            analysis_status=AnalysisStatus(
                data.get("analysis_status", "metadata_analyzed")
            ),
            extraction_timestamp=data.get(
                "extraction_timestamp", __import__("time").time()
            ),
            extraction_tool=data.get("extraction_tool", "ffprobe"),
            model_used=data.get("model_used"),
            model_analysis_available=data.get("model_analysis_available", False),
        )


def run_ffprobe(path: str, cmd: list = None) -> Optional[Dict[str, Any]]:
    """Run FFprobe on a file and return the parsed JSON result.

    Args:
        path: Path to the media file.
        cmd: Additional FFprobe command arguments. If None, uses default
            probe command for metadata.

    Returns:
        Parsed JSON dict from FFprobe, or None if the command fails.
    """
    if cmd is None:
        cmd = ["-print_format", "json", "-show_format", "-show_streams"]

    try:
        result = subprocess.run(
            ["ffprobe"] + cmd + [path],
            capture_output=True,
            text=True,
            timeout=30,
        )

        if result.returncode != 0:
            log.debug("FFprobe failed for %s: stderr=%s", path, result.stderr[:200])
            return None

        # Parse JSON output
        try:
            return json.loads(result.stdout)
        except json.JSONDecodeError as e:
            log.debug("FFprobe JSON parse failed for %s: %s", path, e)
            return None

    except FileNotFoundError:
        log.warning("ffprobe not found - is FFmpeg installed?")
        return None
    except subprocess.TimeoutExpired:
        log.warning("FFprobe timed out for %s", path)
        return None
    except Exception as e:
        log.error("Unexpected error running FFprobe for %s: %s", path, e)
        return None


def extract_video_metadata(file_path: str) -> ExtractedMetadata:
    """Extract technical metadata from a video file using FFprobe.

    Performs a standard FFprobe probe and maps the raw result to structured fields.

    Args:
        file_path: Absolute path to the video file.

    Returns:
        ExtractedMetadata with all available technical fields.
    """
    # Run FFprobe
    probe_result = run_ffprobe(file_path)

    # Initialize with defaults (transparent: no semantic claims)
    errors: List[str] = []
    warnings: List[str] = []

    if probe_result is None:
        # FFprobe completely failed - no analysis_status in FFprobeMetadata
        return ExtractedMetadata(
            asset_id=os.path.basename(file_path),
            file_path=file_path,
            media_type="video",
            ffprobe_metadata=FFprobeMetadata(
                errors=["FFprobe could not extract metadata"],
            ),
            analysis_status=AnalysisStatus.FAILED,
            model_analysis_available=False,
        )

    # Parse the probe result
    metadata = FFprobeMetadata()

    try:
        # Parse format-level information
        format_info = probe_result.get("format", {})

        metadata.format_name = format_info.get("format_name")
        metadata.format_duration = (
            float(format_info.get("duration", 0))
            if format_info.get("duration")
            else None
        )
        metadata.format_size = int(format_info.get("size", 0)) if format_info.get("size") else None

        # Parse stream information
        streams = format_info.get("streams", [])

        for stream in streams:
            stream_type = stream.get("codec_type", "")
            codec_name = stream.get("codec_name", "")

            if stream_type == "video":
                metadata.video_codec = codec_name
                metadata.width = int(stream.get("width", 0)) if stream.get("width") else None
                metadata.height = int(stream.get("height", 0)) if stream.get("height") else None
                r_frame_rate = stream.get("r_frame_rate")
                avg_frame_rate = stream.get("avg_frame_rate")
                if r_frame_rate:
                    try:
                        metadata.fps = float(r_frame_rate)
                    except (ValueError, TypeError):
                        metadata.fps = None
                if avg_frame_rate:
                    try:
                        metadata.average_fps = float(avg_frame_rate)
                    except (ValueError, TypeError):
                        metadata.average_fps = None

                metadata.pixel_format = stream.get("pix_fmt")

                # Pixel aspect ratio
                metadata.pixel_aspect_ratio = stream.get("sample_aspect_ratio")

                # Display aspect ratio
                display_aspect = stream.get("display_aspect_ratio")
                if display_aspect:
                    metadata.display_aspect_ratio = display_aspect

            elif stream_type == "audio":
                metadata.audio_codec = codec_name
                metadata.audio_channels = int(stream.get("channels", 0)) if stream.get("channels") else None
                metadata.audio_sample_rate = int(stream.get("sample_rate", 0)) if stream.get("sample_rate") else None
                metadata.audio_bitrate = int(stream.get("bit_rate", 0)) if stream.get("bit_rate") else None

        # If we have no video stream info but have format info, set basic duration
        if not metadata.video_codec and metadata.format_duration:
            try:
                metadata.duration = float(metadata.format_duration)
            except (ValueError, TypeError):
                pass

        # Duration from format if available
        if format_info.get("duration"):
            try:
                metadata.duration = float(format_info["duration"])
            except (ValueError, TypeError):
                pass

        # Size from format
        if format_info.get("size"):
            try:
                metadata.format_size = int(format_info["size"])
            except (ValueError, TypeError):
                pass

        # Rotation/orientation from tags
        tags = format_info.get("tags", {})
        rotation_value = tags.get("rotate")
        if rotation_value is not None:
            try:
                metadata.rotation = int(rotation_value)
            except (ValueError, TypeError):
                metadata.rotation = None

    except Exception as e:
        errors.append(f"Error parsing FFprobe metadata: {e}")
        log.warning("Error parsing FFprobe metadata for %s: %s", file_path, e)

    # Build the result
    result = ExtractedMetadata(
        asset_id=os.path.basename(file_path),
        file_path=file_path,
        media_type="video",
        ffprobe_metadata=metadata,
        analysis_status=AnalysisStatus.METADATA_ANALYZED if not errors else AnalysisStatus.PARTIALLY_ANALYZED,
        extraction_tool="ffprobe",
        model_analysis_available=False,
    )

    # Append any errors to the metadata errors list
    if errors:
        result.ffprobe_metadata.errors.extend(errors)

    return result


def extract_image_metadata(file_path: str) -> ExtractedMetadata:
    """Extract technical metadata from an image file using FFprobe.

    FFprobe can probe image files and extract basic format/metadata.

    Args:
        file_path: Absolute path to the image file.

    Returns:
        ExtractedMetadata with all available technical fields.
    """
    # Run FFprobe on the image
    probe_result = run_ffprobe(file_path)

    errors: List[str] = []
    warnings: List[str] = []

    if probe_result is None:
        return ExtractedMetadata(
            asset_id=os.path.basename(file_path),
            file_path=file_path,
            media_type="image",
            ffprobe_metadata=FFprobeMetadata(
                errors=["FFprobe could not extract metadata"],
            ),
            analysis_status=AnalysisStatus.FAILED,
            model_analysis_available=False,
        )

    # Parse the probe result
    metadata = FFprobeMetadata()

    try:
        format_info = probe_result.get("format", {})

        metadata.format_name = format_info.get("format_name")
        metadata.format_duration = (
            float(format_info.get("duration", 0)) if format_info.get("duration") else None
        )
        metadata.format_size = int(format_info.get("size", 0)) if format_info.get("size") else None

        # Image-specific streams
        streams = format_info.get("streams", [])
        for stream in streams:
            if stream.get("codec_type") == "video":
                metadata.image_width = int(stream.get("width", 0)) if stream.get("width") else None
                metadata.image_height = int(stream.get("height", 0)) if stream.get("height") else None
                metadata.image_format_name = stream.get("codec_name")
                metadata.pixel_format = stream.get("pix_fmt")

                # Rotate from tags
                tags = format_info.get("tags", {})
                rotation_value = tags.get("rotate")
                if rotation_value is not None:
                    try:
                        metadata.rotation = int(rotation_value)
                    except (ValueError, TypeError):
                        metadata.rotation = None

        # Image format name from format
        if not metadata.image_format_name:
            metadata.image_format_name = format_info.get("format_name")

    except Exception as e:
        errors.append(f"Error parsing FFprobe image metadata: {e}")
        log.warning("Error parsing FFprobe image metadata for %s: %s", file_path, e)

    result = ExtractedMetadata(
        asset_id=os.path.basename(file_path),
        file_path=file_path,
        media_type="image",
        ffprobe_metadata=metadata,
        analysis_status=AnalysisStatus.METADATA_ANALYZED if not errors else AnalysisStatus.PARTIALLY_ANALYZED,
        extraction_tool="ffprobe",
        model_analysis_available=False,
    )

    if errors:
        result.ffprobe_metadata.errors.extend(errors)

    return result


def extract_audio_metadata(file_path: str) -> ExtractedMetadata:
    """Extract technical metadata from an audio file using FFprobe.

    Args:
        file_path: Absolute path to the audio file.

    Returns:
        ExtractedMetadata with all available technical fields.
    """
    probe_result = run_ffprobe(file_path)

    errors: List[str] = []
    warnings: List[str] = []

    if probe_result is None:
        return ExtractedMetadata(
            asset_id=os.path.basename(file_path),
            file_path=file_path,
            media_type="audio",
            ffprobe_metadata=FFprobeMetadata(
                errors=["FFprobe could not extract metadata"],
            ),
            analysis_status=AnalysisStatus.FAILED,
            model_analysis_available=False,
        )

    metadata = FFprobeMetadata()

    try:
        format_info = probe_result.get("format", {})

        metadata.format_name = format_info.get("format_name")
        metadata.format_duration = (
            float(format_info.get("duration", 0)) if format_info.get("duration") else None
        )
        metadata.format_size = int(format_info.get("size", 0)) if format_info.get("size") else None

        # Audio streams
        streams = format_info.get("streams", [])
        for stream in streams:
            if stream.get("codec_type") == "audio":
                metadata.audio_codec = stream.get("codec_name")
                metadata.audio_channels = int(stream.get("channels", 0)) if stream.get("channels") else None
                metadata.audio_sample_rate = int(stream.get("sample_rate", 0)) if stream.get("sample_rate") else None
                metadata.audio_bitrate = int(stream.get("bit_rate", 0)) if stream.get("bit_rate") else None

        # Duration from format
        if format_info.get("duration"):
            try:
                metadata.duration = float(format_info["duration"])
            except (ValueError, TypeError):
                pass

    except Exception as e:
        errors.append(f"Error parsing FFprobe audio metadata: {e}")
        log.warning("Error parsing FFprobe audio metadata for %s: %s", file_path, e)

    result = ExtractedMetadata(
        asset_id=os.path.basename(file_path),
        file_path=file_path,
        media_type="audio",
        ffprobe_metadata=metadata,
        analysis_status=AnalysisStatus.METADATA_ANALYZED if not errors else AnalysisStatus.PARTIALLY_ANALYZED,
        extraction_tool="ffprobe",
        model_analysis_available=False,
    )

    if errors:
        result.ffprobe_metadata.errors.extend(errors)

    return result


def extract_asset_metadata(file_path: str, media_type: str) -> ExtractedMetadata:
    """Extract metadata from a media file based on its type.

    Dispatches to the appropriate extractor based on media type.

    Args:
        file_path: Absolute path to the media file.
        media_type: \"video\", \"image\", or \"audio\".

    Returns:
        ExtractedMetadata with all available technical fields.
    """
    if media_type == "video":
        return extract_video_metadata(file_path)
    elif media_type == "image":
        return extract_image_metadata(file_path)
    elif media_type == "audio":
        return extract_audio_metadata(file_path)
    else:
        # Unknown type - return failed metadata
        return ExtractedMetadata(
            asset_id=os.path.basename(file_path),
            file_path=file_path,
            media_type=media_type,
            ffprobe_metadata=FFprobeMetadata(
                errors=["Unsupported media type for metadata extraction"],
            ),
            analysis_status=AnalysisStatus.UNSUPPORTED,
            model_analysis_available=False,
        )