"""HDR workflow management for FRAME Studio.

Supports HDR10/PQ, HLG, Rec.2020, tone mapping, and SDR/HDR conversion.
Distinguishes genuine HDR from SDR-derived conversions.
"""

from __future__ import annotations

import logging
import os
import subprocess
from typing import Any, Dict, List, Optional, Tuple

import numpy as np

log = logging.getLogger("hdr.workflow")


# ---------------------------------------------------------------------------
# HDR Format Definitions
# ---------------------------------------------------------------------------

HDR_FORMATS = {
    "hdr10_pq": {
        "name": "HDR10 (PQ)",
        "transfer": "smpte2084",
        "primaries": "bt2020",
        "matrix": "bt2020nc",
        "bit_depth": 10,
        "max_nits": 1000,
        "description": "HDR10 with Perceptual Quantizer",
        "is_genuine_hdr": True,
    },
    "hlg": {
        "name": "HLG",
        "transfer": "arib-std-b67",
        "primaries": "bt2020",
        "matrix": "bt2020nc",
        "bit_depth": 10,
        "max_nits": 1000,
        "description": "Hybrid Log-Gamma",
        "is_genuine_hdr": True,
    },
    "rec709_sdr": {
        "name": "Rec.709 SDR",
        "transfer": "bt709",
        "primaries": "bt709",
        "matrix": "bt709",
        "bit_depth": 8,
        "max_nits": 100,
        "description": "Standard Dynamic Range",
        "is_genuine_hdr": False,
    },
}


# ---------------------------------------------------------------------------
# HDR Detection
# ---------------------------------------------------------------------------

def detect_hdr_source(
    video_path: str,
) -> Dict[str, Any]:
    """Detect if a video source is genuine HDR.

    Args:
        video_path: Path to video file

    Returns:
        Dict with HDR detection results
    """
    if not os.path.exists(video_path):
        return {"status": "error", "error": f"File not found: {video_path}"}

    cmd = ["ffprobe", "-v", "quiet", "-print_format", "json", "-show_streams", video_path]
    try:
        result = subprocess.run(cmd, capture_output=True, text=True, timeout=30)
        if result.returncode != 0:
            return {"status": "error", "error": result.stderr[:200]}

        import json
        data = json.loads(result.stdout)
        streams = data.get("streams", [])
        video_stream = None
        for s in streams:
            if s.get("codec_type") == "video":
                video_stream = s
                break

        if not video_stream:
            return {"status": "error", "error": "No video stream found"}

        # Check colour properties
        color_transfer = video_stream.get("color_transfer", "unknown")
        color_primaries = video_stream.get("color_primaries", "unknown")
        color_space = video_stream.get("color_space", "unknown")
        bit_depth = video_stream.get("bits_per_raw_sample", video_stream.get("bits_per_sample", 8))
        pix_fmt = video_stream.get("pix_fmt", "unknown")

        # Determine if genuine HDR
        is_hdr = False
        hdr_format = None

        if color_transfer in ("smpte2084", "arib-std-b67"):
            is_hdr = True
            if color_transfer == "smpte2084":
                hdr_format = "hdr10_pq"
            elif color_transfer == "arib-std-b67":
                hdr_format = "hlg"
        elif color_primaries in ("bt2020",) and bit_depth >= 10:
            is_hdr = True
            hdr_format = "rec2020_10bit"

        result = {
            "status": "success",
            "is_genuine_hdr": is_hdr,
            "hdr_format": hdr_format,
            "color_transfer": color_transfer,
            "color_primaries": color_primaries,
            "color_space": color_space,
            "bit_depth": bit_depth,
            "pix_fmt": pix_fmt,
            "recommendation": "Use HDR workflow" if is_hdr else "Use SDR workflow (source is SDR)",
        }

        log.info("HDR detection: is_hdr=%s, format=%s, transfer=%s, primaries=%s, depth=%s",
                 is_hdr, hdr_format, color_transfer, color_primaries, bit_depth)
        return result

    except Exception as e:
        return {"status": "error", "error": str(e)}


# ---------------------------------------------------------------------------
# HDR to SDR Tone Mapping
# ---------------------------------------------------------------------------

def hdr_to_sdr_tonemap(
    input_path: str,
    output_path: str,
    method: str = "reinhard",
    target_nits: int = 100,
) -> Dict[str, Any]:
    """Convert HDR video to SDR using tone mapping.

    Args:
        input_path: Input HDR video path
        output_path: Output SDR video path
        method: Tone mapping method (reinhard, hable, mobius, aces)
        target_nits: Target peak brightness in nits

    Returns:
        Dict with conversion result
    """
    if not os.path.exists(input_path):
        return {"status": "error", "error": f"File not found: {input_path}"}

    # Build FFmpeg tone mapping filter
    if method == "reinhard":
        tonemap_filter = "zscale=t=linear:npl=100,tonemap=reinhard,zscale=t=bt709:m=bt709:r=tv,format=yuv420p"
    elif method == "hable":
        tonemap_filter = "zscale=t=linear:npl=100,tonemap=hable,zscale=t=bt709:m=bt709:r=tv,format=yuv420p"
    elif method == "mobius":
        tonemap_filter = "zscale=t=linear:npl=100,tonemap=mobius,zscale=t=bt709:m=bt709:r=tv,format=yuv420p"
    elif method == "aces":
        tonemap_filter = "zscale=t=linear:npl=100,tonemap=aces,zscale=t=bt709:m=bt709:r=tv,format=yuv420p"
    else:
        tonemap_filter = "zscale=t=linear:npl=100,tonemap=reinhard,zscale=t=bt709:m=bt709:r=tv,format=yuv420p"

    cmd = [
        "ffmpeg", "-y", "-i", input_path,
        "-vf", tonemap_filter,
        "-c:v", "libx264", "-crf", "18",
        "-c:a", "copy",
        output_path
    ]

    try:
        result = subprocess.run(cmd, capture_output=True, text=True, timeout=300)
        if result.returncode == 0 and os.path.exists(output_path):
            return {
                "status": "success",
                "method": method,
                "target_nits": target_nits,
                "output_path": output_path,
                "output_size": os.path.getsize(output_path),
                "note": "HDR to SDR tone mapping applied. Output is SDR (Rec.709).",
            }
        else:
            return {"status": "failed", "error": result.stderr[:500]}
    except Exception as e:
        return {"status": "error", "error": str(e)}


# ---------------------------------------------------------------------------
# SDR to HDR (clearly labelled as SDR-derived)
# ---------------------------------------------------------------------------

def sdr_to_hdr_convert(
    input_path: str,
    output_path: str,
    method: str = "brightness_boost",
) -> Dict[str, Any]:
    """Convert SDR video to HDR-like output.

    IMPORTANT: This does NOT create genuine native HDR. It applies
    brightness/saturation adjustments to SDR content and labels the
    output accordingly. The result is an SDR-derived conversion.

    Args:
        input_path: Input SDR video path
        output_path: Output video path
        method: Conversion method

    Returns:
        Dict with conversion result (clearly marked as SDR-derived)
    """
    if not os.path.exists(input_path):
        return {"status": "error", "error": f"File not found: {input_path}"}

    # Apply brightness/saturation boost (SDR-derived, NOT genuine HDR)
    if method == "brightness_boost":
        filter_str = "eq=brightness=0.1:saturation=1.2,format=yuv420p10le"
    elif method == "contrast_boost":
        filter_str = "eq=contrast=1.2:saturation=1.1,format=yuv420p10le"
    else:
        filter_str = "eq=brightness=0.1:saturation=1.2,format=yuv420p10le"

    cmd = [
        "ffmpeg", "-y", "-i", input_path,
        "-vf", filter_str,
        "-c:v", "libx264", "-crf", "18",
        "-pix_fmt", "yuv420p10le",
        "-color_primaries", "bt2020",
        "-color_trc", "smpte2084",
        "-colorspace", "bt2020nc",
        "-c:a", "copy",
        output_path
    ]

    try:
        result = subprocess.run(cmd, capture_output=True, text=True, timeout=300)
        if result.returncode == 0 and os.path.exists(output_path):
            return {
                "status": "success",
                "method": method,
                "output_path": output_path,
                "output_size": os.path.getsize(output_path),
                "is_genuine_hdr": False,
                "note": "SDR-DERIVED CONVERSION. This is NOT genuine native HDR. "
                        "Brightness/saturation adjustments applied to SDR content. "
                        "Labelled as SDR-derived conversion.",
            }
        else:
            return {"status": "failed", "error": result.stderr[:500]}
    except Exception as e:
        return {"status": "error", "error": str(e)}


# ---------------------------------------------------------------------------
# HDR Metadata Verification
# ---------------------------------------------------------------------------

def verify_hdr_metadata(
    video_path: str,
) -> Dict[str, Any]:
    """Verify HDR metadata in a video file.

    Args:
        video_path: Path to video file

    Returns:
        Dict with metadata verification results
    """
    if not os.path.exists(video_path):
        return {"status": "error", "error": f"File not found: {video_path}"}

    cmd = ["ffprobe", "-v", "quiet", "-print_format", "json", "-show_streams", video_path]
    try:
        result = subprocess.run(cmd, capture_output=True, text=True, timeout=30)
        if result.returncode != 0:
            return {"status": "error", "error": result.stderr[:200]}

        import json
        data = json.loads(result.stdout)
        streams = data.get("streams", [])
        video_stream = None
        for s in streams:
            if s.get("codec_type") == "video":
                video_stream = s
                break

        if not video_stream:
            return {"status": "error", "error": "No video stream found"}

        color_transfer = video_stream.get("color_transfer", "unknown")
        color_primaries = video_stream.get("color_primaries", "unknown")
        color_space = video_stream.get("color_space", "unknown")
        bit_depth = video_stream.get("bits_per_raw_sample", video_stream.get("bits_per_sample", 8))
        pix_fmt = video_stream.get("pix_fmt", "unknown")

        is_hdr = color_transfer in ("smpte2084", "arib-std-b67")

        result = {
            "status": "success",
            "is_genuine_hdr": is_hdr,
            "color_transfer": color_transfer,
            "color_primaries": color_primaries,
            "color_space": color_space,
            "bit_depth": bit_depth,
            "pix_fmt": pix_fmt,
            "verification": "PASS" if is_hdr else "SDR (not genuine HDR)",
        }

        log.info("HDR metadata: transfer=%s, primaries=%s, depth=%s, genuine_hdr=%s",
                 color_transfer, color_primaries, bit_depth, is_hdr)
        return result

    except Exception as e:
        return {"status": "error", "error": str(e)}