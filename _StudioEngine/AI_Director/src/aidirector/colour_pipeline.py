"""Professional colour management pipeline for FRAME Studio.

Implements proper colour-space tracking and transformations:
Input -> Working Space -> Creative Grade -> Output Transform -> Delivery

Tracks colour primaries, transfer characteristics, matrix coefficients,
bit depth, and range (full/limited).
"""

from __future__ import annotations

import logging
import os
import subprocess
from typing import Any, Dict, List, Optional, Tuple

import numpy as np

log = logging.getLogger("colour.pipeline")


# ---------------------------------------------------------------------------
# Colour Space Definitions with full metadata
# ---------------------------------------------------------------------------

COLOUR_SPACE_METADATA = {
    "rec709": {
        "name": "Rec. 709",
        "primaries": "bt709",
        "transfer": "bt709",
        "matrix": "bt709",
        "bit_depth": 8,
        "range": "limited",
        "description": "Standard HDTV (SDR)",
    },
    "rec2020": {
        "name": "Rec. 2020",
        "primaries": "bt2020",
        "transfer": "bt709",
        "matrix": "bt2020nc",
        "bit_depth": 10,
        "range": "limited",
        "description": "Wide colour gamut (UHD)",
    },
    "dci_p3": {
        "name": "DCI-P3",
        "primaries": "smpte432",
        "transfer": "smpte428",
        "matrix": "smpte432",
        "bit_depth": 12,
        "range": "full",
        "description": "Digital cinema",
    },
    "acescg": {
        "name": "ACEScg",
        "primaries": "ap1",
        "transfer": "linear",
        "matrix": "ap1",
        "bit_depth": 16,
        "range": "full",
        "description": "ACES working space (VFX)",
    },
    "acescc": {
        "name": "ACEScc",
        "primaries": "ap1",
        "transfer": "acescc",
        "matrix": "ap1",
        "bit_depth": 16,
        "range": "full",
        "description": "ACES colour correction space",
    },
    "hdr10_pq": {
        "name": "HDR10 (PQ)",
        "primaries": "bt2020",
        "transfer": "smpte2084",
        "matrix": "bt2020nc",
        "bit_depth": 10,
        "range": "limited",
        "description": "HDR10 with PQ transfer",
    },
    "hlg": {
        "name": "HLG",
        "primaries": "bt2020",
        "transfer": "arib-std-b67",
        "matrix": "bt2020nc",
        "bit_depth": 10,
        "range": "limited",
        "description": "Hybrid Log-Gamma HDR",
    },
    "srgb": {
        "name": "sRGB",
        "primaries": "bt709",
        "transfer": "iec61966-2-1",
        "matrix": "bt709",
        "bit_depth": 8,
        "range": "full",
        "description": "Standard RGB (web)",
    },
}


# ---------------------------------------------------------------------------
# Colour Pipeline State Tracker
# ---------------------------------------------------------------------------

class ColourPipelineState:
    """Track the colour state through the pipeline to prevent double transforms."""

    def __init__(self, input_space: str = "rec709"):
        self.input_space = input_space
        self.working_space = input_space
        self.output_space = input_space
        self.transforms_applied: List[str] = []
        self.bit_depth = COLOUR_SPACE_METADATA.get(input_space, {}).get("bit_depth", 8)
        self.range_type = COLOUR_SPACE_METADATA.get(input_space, {}).get("range", "limited")

    def set_working_space(self, space: str):
        """Set the working colour space."""
        if space not in COLOUR_SPACE_METADATA:
            raise ValueError(f"Unknown colour space: {space}")
        self.working_space = space
        self.bit_depth = max(self.bit_depth, COLOUR_SPACE_METADATA[space].get("bit_depth", 8))
        self.transforms_applied.append(f"input_to_working: {self.input_space} -> {space}")

    def set_output_space(self, space: str):
        """Set the output colour space."""
        if space not in COLOUR_SPACE_METADATA:
            raise ValueError(f"Unknown colour space: {space}")
        self.output_space = space
        self.transforms_applied.append(f"working_to_output: {self.working_space} -> {space}")

    def get_ffmpeg_colorspace_args(self) -> List[str]:
        """Get FFmpeg arguments for colour space conversion."""
        args = []
        src_meta = COLOUR_SPACE_METADATA.get(self.input_space, {})
        dst_meta = COLOUR_SPACE_METADATA.get(self.output_space, {})

        if self.input_space != self.output_space:
            # Add colour space conversion filter
            args.extend([
                "-color_primaries", dst_meta.get("primaries", "bt709"),
                "-color_trc", dst_meta.get("transfer", "bt709"),
                "-colorspace", dst_meta.get("matrix", "bt709"),
            ])

        return args

    def to_dict(self) -> Dict[str, Any]:
        """Export pipeline state as dict."""
        return {
            "input_space": self.input_space,
            "working_space": self.working_space,
            "output_space": self.output_space,
            "bit_depth": self.bit_depth,
            "range": self.range_type,
            "transforms": self.transforms_applied,
        }


# ---------------------------------------------------------------------------
# Colour Transform Operations
# ---------------------------------------------------------------------------

def convert_colour_space_ffmpeg(
    input_path: str,
    output_path: str,
    input_space: str = "rec709",
    output_space: str = "rec709",
    bit_depth: int = 8,
) -> Dict[str, Any]:
    """Convert video between colour spaces using FFmpeg.

    Args:
        input_path: Input video path
        output_path: Output video path
        input_space: Source colour space
        output_space: Target colour space
        bit_depth: Output bit depth

    Returns:
        Dict with conversion result
    """
    if not os.path.exists(input_path):
        return {"status": "error", "error": f"File not found: {input_path}"}

    src_meta = COLOUR_SPACE_METADATA.get(input_space, COLOUR_SPACE_METADATA["rec709"])
    dst_meta = COLOUR_SPACE_METADATA.get(output_space, COLOUR_SPACE_METADATA["rec709"])

    # Build FFmpeg command with colour space conversion
    cmd = ["ffmpeg", "-y", "-i", input_path]

    # Add input colour space info
    cmd.extend([
        "-color_primaries", src_meta["primaries"],
        "-color_trc", src_meta["transfer"],
        "-colorspace", src_meta["matrix"],
    ])

    # Add output colour space conversion
    if input_space != output_space:
        # Use zscale filter for colour space conversion
        zscale_filter = (
            f"zscale=primaries={dst_meta['primaries']}:"
            f"transfer={dst_meta['transfer']}:"
            f"matrix={dst_meta['matrix']}"
        )
        cmd.extend(["-vf", zscale_filter])

    # Set output bit depth
    if bit_depth > 8:
        cmd.extend(["-pix_fmt", f"yuv420p{bit_depth}le" if bit_depth == 10 else f"yuv420p{bit_depth}"])

    cmd.extend(["-c:v", "libx264", "-crf", "18", output_path])

    try:
        result = subprocess.run(cmd, capture_output=True, text=True, timeout=300)
        if result.returncode == 0 and os.path.exists(output_path):
            return {
                "status": "success",
                "input_space": input_space,
                "output_space": output_space,
                "bit_depth": bit_depth,
                "output_path": output_path,
                "output_size": os.path.getsize(output_path),
            }
        else:
            return {"status": "failed", "error": result.stderr[:500]}
    except Exception as e:
        return {"status": "error", "error": str(e)}


def apply_colour_grade_ffmpeg(
    input_path: str,
    output_path: str,
    grade_params: Dict[str, Any],
) -> Dict[str, Any]:
    """Apply a colour grade to video using FFmpeg eq and colorbalance filters.

    Args:
        input_path: Input video path
        output_path: Output video path
        grade_params: Dict with grade parameters (exposure, contrast, saturation, temperature, etc.)

    Returns:
        Dict with grading result
    """
    if not os.path.exists(input_path):
        return {"status": "error", "error": f"File not found: {input_path}"}

    # Build FFmpeg filter chain
    filters = []

    # Exposure (brightness)
    exposure = grade_params.get("exposure", 0.0)
    if exposure != 0:
        filters.append(f"eq=brightness={exposure}")

    # Contrast
    contrast = grade_params.get("contrast", 1.0)
    if contrast != 1.0:
        filters.append(f"eq=contrast={contrast}")

    # Saturation
    saturation = grade_params.get("saturation", 1.0)
    if saturation != 1.0:
        filters.append(f"eq=saturation={saturation}")

    # Gamma
    gamma = grade_params.get("gamma", 1.0)
    if gamma != 1.0:
        filters.append(f"eq=gamma={gamma}")

    # Temperature (warm/cool) - use colorbalance
    temp = grade_params.get("temperature", 0.0)
    if temp != 0:
        # Warm: increase red, decrease blue; Cool: opposite
        if temp > 0:
            rs = min(0.3, temp / 5000)
            bs = -min(0.3, temp / 5000)
        else:
            rs = max(-0.3, temp / 5000)
            bs = -max(-0.3, temp / 5000)
        filters.append(f"colorbalance=rs={rs}:gs=0:bs={bs}")

    # Highlights/Shadows
    highlights = grade_params.get("highlights", 0.0)
    shadows = grade_params.get("shadows", 0.0)
    if highlights != 0 or shadows != 0:
        filters.append(f"eq=contrast={1.0 + highlights * 0.2}")

    # Combine filters
    if filters:
        filter_str = ",".join(filters)
    else:
        filter_str = "null"

    cmd = [
        "ffmpeg", "-y", "-i", input_path,
        "-vf", filter_str,
        "-c:v", "libx264", "-crf", "18",
        "-c:a", "copy",
        output_path
    ]

    try:
        result = subprocess.run(cmd, capture_output=True, text=True, timeout=300)
        if result.returncode == 0 and os.path.exists(output_path):
            return {
                "status": "success",
                "grade_params": grade_params,
                "output_path": output_path,
                "output_size": os.path.getsize(output_path),
            }
        else:
            return {"status": "failed", "error": result.stderr[:500]}
    except Exception as e:
        return {"status": "error", "error": str(e)}


def apply_lut_ffmpeg(
    input_path: str,
    output_path: str,
    lut_path: str,
    intensity: float = 1.0,
) -> Dict[str, Any]:
    """Apply a .cube LUT to video using FFmpeg.

    Args:
        input_path: Input video path
        output_path: Output video path
        lut_path: Path to .cube LUT file
        intensity: LUT intensity (0-1)

    Returns:
        Dict with result
    """
    if not os.path.exists(input_path):
        return {"status": "error", "error": f"File not found: {input_path}"}
    if not os.path.exists(lut_path):
        return {"status": "error", "error": f"LUT not found: {lut_path}"}

    # Copy LUT to temp dir without spaces/colons in path for FFmpeg compatibility
    import shutil, tempfile
    temp_dir = tempfile.mkdtemp()
    lut_filename = os.path.basename(lut_path)
    temp_lut = os.path.join(temp_dir, lut_filename)
    shutil.copy(lut_path, temp_lut)
    temp_lut_ffmpeg = temp_lut.replace("\\", "/")

    # Use lut3d filter with relative path (no drive letter colon)
    cwd = os.getcwd()
    os.chdir(temp_dir)
    try:
        filter_str = f"lut3d=file={lut_filename}"
        cmd = [
            "ffmpeg", "-y", "-i", input_path,
            "-vf", filter_str,
            "-c:v", "libx264", "-crf", "18",
            "-c:a", "copy",
            output_path
        ]
        result = subprocess.run(cmd, capture_output=True, text=True, timeout=300, cwd=temp_dir)
    finally:
        os.chdir(cwd)

    # Clean up
    try:
        os.remove(temp_lut)
        os.rmdir(temp_dir)
    except Exception:
        pass

    if result.returncode == 0 and os.path.exists(output_path):
        return {
            "status": "success",
            "lut_path": lut_path,
            "intensity": intensity,
            "output_path": output_path,
            "output_size": os.path.getsize(output_path),
        }
    else:
        return {"status": "failed", "error": result.stderr[:500]}

    try:
        result = subprocess.run(cmd, capture_output=True, text=True, timeout=300)
        if result.returncode == 0 and os.path.exists(output_path):
            return {
                "status": "success",
                "lut_path": lut_path,
                "intensity": intensity,
                "output_path": output_path,
                "output_size": os.path.getsize(output_path),
            }
        else:
            return {"status": "failed", "error": result.stderr[:500]}
    except Exception as e:
        return {"status": "error", "error": str(e)}