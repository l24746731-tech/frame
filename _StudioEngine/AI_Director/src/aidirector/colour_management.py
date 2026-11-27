"""Professional colour management for cinematography.

Investigates and implements ACES, OpenColorIO, Rec.709, HDR workflows,
and LUT creation/import/management.
"""

from __future__ import annotations

import logging
from typing import Any, Dict, List, Optional, Tuple

import numpy as np

log = logging.getLogger("colour.management")


# ---------------------------------------------------------------------------
# Colour Space Definitions
# ---------------------------------------------------------------------------

COLOUR_SPACES = {
    "rec709": {
        "name": "Rec. 709",
        "description": "Standard HDTV colour space (sRGB primaries)",
        "gamma": 2.4,
        "primaries": "sRGB",
        "range": "limited (16-235)",
    },
    "rec2020": {
        "name": "Rec. 2020",
        "description": "Wide colour gamut (UHD TV)",
        "gamma": 2.4,
        "primaries": "Rec.2020",
        "range": "limited (16-235) or full",
    },
    "acescg": {
        "name": "ACEScg",
        "description": "ACES colour space for VFX (AP1 primaries)",
        "gamma": 1.0,
        "primaries": "AP1",
        "range": "full (0-1)",
    },
    "acescc": {
        "name": "ACEScc",
        "description": "ACES colour correction space (log-like)",
        "gamma": "log",
        "primaries": "AP1",
        "range": "full (0-1)",
    },
    "dci_p3": {
        "name": "DCI-P3",
        "description": "Digital cinema colour space",
        "gamma": 2.6,
        "primaries": "P3",
        "range": "full (0-1)",
    },
    "srgb": {
        "name": "sRGB",
        "description": "Standard RGB (web, consumer)",
        "gamma": 2.2,
        "primaries": "sRGB",
        "range": "full (0-255)",
    },
}


# ---------------------------------------------------------------------------
# LUT (Look-Up Table) Management
# ---------------------------------------------------------------------------

def create_lut_1d(
    name: str,
    size: int = 256,
    function: str = "identity",
) -> Dict[str, Any]:
    """Create a 1D LUT.

    Args:
        name: LUT name
        size: LUT size (number of entries)
        function: LUT function ("identity", "linear", "s_curve", "contrast_boost")

    Returns:
        Dict with LUT data
    """
    lut = np.arange(size, dtype=np.float32) / (size - 1)

    if function == "s_curve":
        # S-curve for contrast
        lut = 1.0 / (1.0 + np.exp(-6.0 * (lut - 0.5)))
    elif function == "contrast_boost":
        # Boost contrast
        lut = np.clip((lut - 0.5) * 1.2 + 0.5, 0, 1)
    elif function == "linear":
        pass  # Already linear
    # identity: already identity

    result = {
        "name": name,
        "size": size,
        "function": function,
        "lut": lut,
        "status": "created",
    }

    log.info("Created 1D LUT: %s (%d entries, %s)", name, size, function)
    return result


def create_lut_3d(
    name: str,
    size: int = 17,
    function: str = "identity",
) -> Dict[str, Any]:
    """Create a 3D LUT.

    Args:
        name: LUT name
        size: LUT size per dimension (e.g., 17, 33, 65)
        function: LUT function ("identity", "warm", "cool", "cinematic")

    Returns:
        Dict with LUT data
    """
    # Create 3D grid
    grid = np.linspace(0, 1, size)
    r, g, b = np.meshgrid(grid, grid, grid, indexing="ij")

    if function == "warm":
        r = np.clip(r * 1.1, 0, 1)
        b = np.clip(b * 0.9, 0, 1)
    elif function == "cool":
        b = np.clip(b * 1.1, 0, 1)
        r = np.clip(r * 0.9, 0, 1)
    elif function == "cinematic":
        # S-curve on all channels
        r = 1.0 / (1.0 + np.exp(-6.0 * (r - 0.5)))
        g = 1.0 / (1.0 + np.exp(-6.0 * (g - 0.5)))
        b = 1.0 / (1.0 + np.exp(-6.0 * (b - 0.5)))

    # Stack into 3D LUT
    lut_3d = np.stack([r, g, b], axis=-1).astype(np.float32)

    result = {
        "name": name,
        "size": size,
        "function": function,
        "lut_3d": lut_3d,
        "status": "created",
    }

    log.info("Created 3D LUT: %s (%dx%dx%d, %s)", name, size, size, size, function)
    return result


def apply_lut(
    image: np.ndarray,
    lut: Dict[str, Any],
) -> np.ndarray:
    """Apply a LUT to an image.

    Args:
        image: Input image (numpy array HxWx3)
        lut: LUT dict from create_lut_1d or create_lut_3d

    Returns:
        LUT-applied image
    """
    if "lut" in lut:
        # 1D LUT - apply per channel
        result = image.copy().astype(np.float64)
        for c in range(3):
            channel = image[:, :, c].astype(np.int32)
            channel = np.clip(channel, 0, lut["lut"].shape[0] - 1)
            result[:, :, c] = lut["lut"][channel] * 255
        return np.clip(result, 0, 255).astype(np.uint8)

    elif "lut_3d" in lut:
        # 3D LUT - trilinear interpolation
        size = lut["lut_3d"].shape[0]
        result = image.copy().astype(np.float64)

        # Normalize image to 0-1
        img_norm = image.astype(np.float64) / 255.0

        # Scale to LUT coordinates
        coords = img_norm * (size - 1)
        coords = np.clip(coords, 0, size - 1)

        # For each pixel, do trilinear interpolation
        # This is a simplified version - in practice would use scipy or cv2
        # For now, just do nearest-neighbor
        r_idx = np.round(coords[:, :, 0]).astype(np.int32)
        g_idx = np.round(coords[:, :, 1]).astype(np.int32)
        b_idx = np.round(coords[:, :, 2]).astype(np.int32)

        r_idx = np.clip(r_idx, 0, size - 1)
        g_idx = np.clip(g_idx, 0, size - 1)
        b_idx = np.clip(b_idx, 0, size - 1)

        result[:, :, 0] = lut["lut_3d"][r_idx, g_idx, b_idx, 0] * 255
        result[:, :, 1] = lut["lut_3d"][r_idx, g_idx, b_idx, 1] * 255
        result[:, :, 2] = lut["lut_3d"][r_idx, g_idx, b_idx, 2] * 255

        return np.clip(result, 0, 255).astype(np.uint8)

    return image.copy()


# ---------------------------------------------------------------------------
# Colour Space Conversion
# ---------------------------------------------------------------------------

def convert_colour_space(
    image: np.ndarray,
    source_space: str = "srgb",
    target_space: str = "rec709",
) -> Dict[str, Any]:
    """Convert image between colour spaces (simplified).

    Args:
        image: Input image (numpy array HxWx3)
        source_space: Source colour space
        target_space: Target colour space

    Returns:
        Dict with converted image and metadata
    """
    # Simplified conversion - in practice would use proper colour science
    # For now, just adjust gamma and return

    if source_space == target_space:
        return {
            "converted_image": image.copy(),
            "source_space": source_space,
            "target_space": target_space,
            "status": "no_conversion_needed",
        }

    # Get source and target gamma
    src_gamma = COLOUR_SPACES.get(source_space, {}).get("gamma", 2.2)
    tgt_gamma = COLOUR_SPACES.get(target_space, {}).get("gamma", 2.4)

    # If gamma is not a number, skip conversion
    if not isinstance(src_gamma, (int, float)) or not isinstance(tgt_gamma, (int, float)):
        return {
            "converted_image": image.copy(),
            "source_space": source_space,
            "target_space": target_space,
            "status": "conversion_not_supported",
        }

    # Simple gamma conversion
    img_float = image.astype(np.float64) / 255.0
    # Remove source gamma
    if src_gamma != 1.0:
        img_linear = np.power(img_float, src_gamma)
    else:
        img_linear = img_float

    # Apply target gamma
    if tgt_gamma != 1.0:
        img_converted = np.power(img_linear, 1.0 / tgt_gamma)
    else:
        img_converted = img_linear

    converted = np.clip(img_converted * 255, 0, 255).astype(np.uint8)

    result = {
        "converted_image": converted,
        "source_space": source_space,
        "target_space": target_space,
        "source_gamma": src_gamma,
        "target_gamma": tgt_gamma,
        "status": "success",
    }

    log.info("Colour space conversion: %s -> %s", source_space, target_space)
    return result


# ---------------------------------------------------------------------------
# ACES Workflow
# ---------------------------------------------------------------------------

def aces_workflow(
    image: np.ndarray,
    input_transform: str = "srgb",
    output_transform: str = "rec709",
) -> Dict[str, Any]:
    """Apply ACES (Academy Color Encoding System) workflow.

    Args:
        image: Input image (numpy array HxWx3)
        input_transform: Input colour space transform
        output_transform: Output colour space transform

    Returns:
        Dict with ACES-processed image
    """
    # Simplified ACES workflow
    # 1. Input transform to ACES
    # 2. Apply ACES tone mapping
    # 3. Output transform

    img_float = image.astype(np.float64) / 255.0

    # ACES tone mapping (simplified)
    # Apply S-curve for tone mapping
    a = 2.51
    b = 0.03
    c = 2.43
    d = 0.59
    e = 0.14
    aces = (img_float * (a * img_float + b)) / (img_float * (c * img_float + d) + e)
    aces = np.clip(aces, 0, 1)

    # Output transform (gamma 2.4 for Rec.709)
    output = np.power(aces, 1.0 / 2.4)
    output = np.clip(output * 255, 0, 255).astype(np.uint8)

    result = {
        "aces_image": output,
        "input_transform": input_transform,
        "output_transform": output_transform,
        "status": "success",
    }

    log.info("ACES workflow: %s -> ACES -> %s", input_transform, output_transform)
    return result


# ---------------------------------------------------------------------------
# HDR/SDR Workflow
# ---------------------------------------------------------------------------

def hdr_to_sdr(
    hdr_image: np.ndarray,
    method: str = "reinhard",
) -> Dict[str, Any]:
    """Convert HDR image to SDR.

    Args:
        hdr_image: HDR image (numpy array HxWx3, may have values > 255)
        method: Tone mapping method ("reinhard", "filmic", "aces")

    Returns:
        Dict with SDR image
    """
    # Normalize HDR to 0-1 range
    img_float = hdr_image.astype(np.float64)
    if img_float.max() > 1.0:
        img_float = img_float / 255.0

    if method == "reinhard":
        # Reinhard tone mapping
        sdr = img_float / (1.0 + img_float)
    elif method == "filmic":
        # Filmic tone mapping (Uncharted 2)
        def filmic(x):
            A = 0.15
            B = 0.50
            C = 0.10
            D = 0.20
            E = 0.02
            F = 0.30
            return ((x * (A * x + C * B) + D * E) / (x * (A * x + B) + D * F)) - E / F
        sdr = filmic(img_float) / filmic(1.0)  # Normalize
    elif method == "aces":
        # ACES tone mapping
        a = 2.51
        b = 0.03
        c = 2.43
        d = 0.59
        e = 0.14
        sdr = (img_float * (a * img_float + b)) / (img_float * (c * img_float + d) + e)
    else:
        sdr = img_float

    sdr = np.clip(sdr, 0, 1)
    sdr_8bit = (sdr * 255).astype(np.uint8)

    result = {
        "sdr_image": sdr_8bit,
        "method": method,
        "status": "success",
    }

    log.info("HDR to SDR conversion: method=%s", method)
    return result


# ---------------------------------------------------------------------------
# Colour Management Pipeline
# ---------------------------------------------------------------------------

def colour_management_pipeline(
    image: np.ndarray,
    operations: List[Dict[str, Any]],
) -> Dict[str, Any]:
    """Execute a sequence of colour management operations.

    Args:
        image: Input image (numpy array HxWx3)
        operations: List of operation dicts with 'type' and parameters

    Returns:
        Dict with processed image and operation results
    """
    current = image.copy()
    results = []

    for i, op in enumerate(operations):
        op_type = op.get("type", "")

        try:
            if op_type == "convert_colour_space":
                result = convert_colour_space(
                    current,
                    source_space=op.get("source_space", "srgb"),
                    target_space=op.get("target_space", "rec709"),
                )
                current = result["converted_image"]
                results.append({
                    "operation": i,
                    "type": op_type,
                    "status": result["status"],
                })

            elif op_type == "apply_lut":
                lut = op.get("lut", {})
                current = apply_lut(current, lut)
                results.append({
                    "operation": i,
                    "type": op_type,
                    "status": "success",
                })

            elif op_type == "aces_workflow":
                result = aces_workflow(
                    current,
                    input_transform=op.get("input_transform", "srgb"),
                    output_transform=op.get("output_transform", "rec709"),
                )
                current = result["aces_image"]
                results.append({
                    "operation": i,
                    "type": op_type,
                    "status": "success",
                })

            elif op_type == "hdr_to_sdr":
                result = hdr_to_sdr(
                    current,
                    method=op.get("method", "reinhard"),
                )
                current = result["sdr_image"]
                results.append({
                    "operation": i,
                    "type": op_type,
                    "status": "success",
                })

            else:
                results.append({
                    "operation": i,
                    "type": op_type,
                    "status": "unknown_operation",
                })

        except Exception as e:
            results.append({
                "operation": i,
                "type": op_type,
                "status": "failed",
                "error": str(e),
            })

    return {
        "processed_image": current,
        "operation_results": results,
        "status": "completed",
    }