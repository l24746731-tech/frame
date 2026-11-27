"""LUT (Look-Up Table) Manager for FRAME Studio.

Supports .cube import/export, validation, metadata, preview generation,
categories, presets, and LUT chaining.
"""

from __future__ import annotations

import logging
import os
from typing import Any, Dict, List, Optional, Tuple

import numpy as np

log = logging.getLogger("lut.manager")


# ---------------------------------------------------------------------------
# LUT Parsing and Validation
# ---------------------------------------------------------------------------

def parse_cube_lut(lut_path: str) -> Dict[str, Any]:
    """Parse a .cube LUT file.

    Args:
        lut_path: Path to .cube file

    Returns:
        Dict with LUT data and metadata
    """
    if not os.path.exists(lut_path):
        return {"status": "error", "error": f"File not found: {lut_path}"}

    try:
        with open(lut_path, "r") as f:
            lines = f.readlines()

        metadata = {}
        lut_data = []
        size = 0
        is_3d = False

        for line in lines:
            line = line.strip()
            if not line or line.startswith("#"):
                continue

            if line.startswith("TITLE"):
                metadata["title"] = line.split(None, 1)[1] if len(line.split(None, 1)) > 1 else ""
            elif line.startswith("DOMAIN_MIN"):
                parts = line.split()[1:]
                metadata["domain_min"] = [float(p) for p in parts]
            elif line.startswith("DOMAIN_MAX"):
                parts = line.split()[1:]
                metadata["domain_max"] = [float(p) for p in parts]
            elif line.startswith("LUT_3D_SIZE"):
                size = int(line.split()[1])
                is_3d = True
            elif line.startswith("LUT_1D_SIZE"):
                size = int(line.split()[1])
                is_3d = False
            else:
                # Data line
                parts = line.split()
                if len(parts) >= 3:
                    try:
                        vals = [float(p) for p in parts[:3]]
                        lut_data.append(vals)
                    except ValueError:
                        pass

        if size == 0:
            return {"status": "error", "error": "No LUT size found"}

        if is_3d:
            expected = size ** 3
            if len(lut_data) != expected:
                return {"status": "error", "error": f"Expected {expected} entries, got {len(lut_data)}"}
            lut_array = np.array(lut_data, dtype=np.float32).reshape(size, size, size, 3)
        else:
            expected = size
            if len(lut_data) != expected:
                return {"status": "error", "error": f"Expected {expected} entries, got {len(lut_data)}"}
            lut_array = np.array(lut_data, dtype=np.float32)

        result = {
            "status": "success",
            "lut_path": lut_path,
            "size": size,
            "is_3d": is_3d,
            "lut_data": lut_array,
            "metadata": metadata,
            "entry_count": len(lut_data),
        }

        log.info("Parsed LUT: %s (%s, size=%d)", lut_path, "3D" if is_3d else "1D", size)
        return result

    except Exception as e:
        return {"status": "error", "error": str(e)}


def export_cube_lut(
    lut_data: np.ndarray,
    output_path: str,
    title: str = "FRAME Studio LUT",
    domain_min: Tuple[float, float, float] = (0.0, 0.0, 0.0),
    domain_max: Tuple[float, float, float] = (1.0, 1.0, 1.0),
) -> Dict[str, Any]:
    """Export a LUT as .cube file.

    Args:
        lut_data: LUT data (3D: size^3 x 3, or 1D: size x 3)
        output_path: Output .cube file path
        title: LUT title
        domain_min: Domain minimum values
        domain_max: Domain maximum values

    Returns:
        Dict with export result
    """
    try:
        if len(lut_data.shape) == 4:
            # 3D LUT
            size = lut_data.shape[0]
            is_3d = True
            flat_data = lut_data.reshape(-1, 3)
        elif len(lut_data.shape) == 2:
            # 1D LUT
            size = lut_data.shape[0]
            is_3d = False
            flat_data = lut_data
        else:
            return {"status": "error", "error": "Invalid LUT shape"}

        with open(output_path, "w") as f:
            f.write(f"TITLE \"{title}\"\n")
            f.write(f"DOMAIN_MIN {' '.join(str(v) for v in domain_min)}\n")
            f.write(f"DOMAIN_MAX {' '.join(str(v) for v in domain_max)}\n")
            if is_3d:
                f.write(f"LUT_3D_SIZE {size}\n")
            else:
                f.write(f"LUT_1D_SIZE {size}\n")
            f.write("\n")
            for row in flat_data:
                f.write(f"{row[0]:.6f} {row[1]:.6f} {row[2]:.6f}\n")

        result = {
            "status": "success",
            "output_path": output_path,
            "size": size,
            "is_3d": is_3d,
            "entry_count": len(flat_data),
        }

        log.info("Exported LUT: %s (%s, size=%d)", output_path, "3D" if is_3d else "1D", size)
        return result

    except Exception as e:
        return {"status": "error", "error": str(e)}


def validate_lut(lut_data: np.ndarray) -> Dict[str, Any]:
    """Validate a LUT for correctness.

    Checks:
    - Value range (0-1)
    - Monotonicity (for 1D LUTs)
    - No NaN/Inf values
    - Proper shape

    Args:
        lut_data: LUT data array

    Returns:
        Dict with validation results
    """
    issues = []

    # Check for NaN/Inf
    if np.any(np.isnan(lut_data)):
        issues.append("LUT contains NaN values")
    if np.any(np.isinf(lut_data)):
        issues.append("LUT contains Inf values")

    # Check value range
    if np.min(lut_data) < 0 or np.max(lut_data) > 1:
        issues.append(f"LUT values outside [0,1] range: min={np.min(lut_data):.4f}, max={np.max(lut_data):.4f}")

    # Check monotonicity for 1D LUTs
    if len(lut_data.shape) == 2:
        for c in range(3):
            diff = np.diff(lut_data[:, c])
            if np.any(diff < -1e-6):
                issues.append(f"Channel {c} is not monotonically increasing")

    result = {
        "valid": len(issues) == 0,
        "issues": issues,
        "shape": list(lut_data.shape),
        "min_value": float(np.min(lut_data)),
        "max_value": float(np.max(lut_data)),
        "has_nan": bool(np.any(np.isnan(lut_data))),
        "has_inf": bool(np.any(np.isinf(lut_data))),
    }

    log.info("LUT validation: valid=%s, issues=%d", result["valid"], len(issues))
    return result


def create_lut_from_grade(
    grade_params: Dict[str, Any],
    size: int = 17,
) -> Dict[str, Any]:
    """Create a 3D LUT from colour grading parameters.

    Args:
        grade_params: Dict with grade parameters (exposure, contrast, saturation, temperature, etc.)
        size: LUT size per dimension

    Returns:
        Dict with LUT data
    """
    # Create 3D grid
    grid = np.linspace(0, 1, size)
    r, g, b = np.meshgrid(grid, grid, grid, indexing="ij")

    # Apply grade parameters
    # Exposure
    exposure = grade_params.get("exposure", 0.0)
    r = np.clip(r + exposure, 0, 1)
    g = np.clip(g + exposure, 0, 1)
    b = np.clip(b + exposure, 0, 1)

    # Contrast
    contrast = grade_params.get("contrast", 1.0)
    r = np.clip((r - 0.5) * contrast + 0.5, 0, 1)
    g = np.clip((g - 0.5) * contrast + 0.5, 0, 1)
    b = np.clip((b - 0.5) * contrast + 0.5, 0, 1)

    # Saturation
    saturation = grade_params.get("saturation", 1.0)
    gray = (r + g + b) / 3
    r = np.clip(gray + (r - gray) * saturation, 0, 1)
    g = np.clip(gray + (g - gray) * saturation, 0, 1)
    b = np.clip(gray + (b - gray) * saturation, 0, 1)

    # Temperature
    temp = grade_params.get("temperature", 0.0)
    if temp > 0:
        r = np.clip(r * (1 + temp / 5000), 0, 1)
        b = np.clip(b * (1 - temp / 5000), 0, 1)
    elif temp < 0:
        r = np.clip(r * (1 + temp / 5000), 0, 1)
        b = np.clip(b * (1 - temp / 5000), 0, 1)

    lut_3d = np.stack([r, g, b], axis=-1).astype(np.float32)

    result = {
        "status": "success",
        "lut_data": lut_3d,
        "size": size,
        "grade_params": grade_params,
    }

    log.info("Created LUT from grade params: size=%d", size)
    return result


def preview_lut(
    image: np.ndarray,
    lut_data: np.ndarray,
    size: int = 17,
) -> np.ndarray:
    """Apply a LUT to an image for preview.

    Args:
        image: Input image (numpy array HxWx3)
        lut_data: LUT data (3D)
        size: LUT size

    Returns:
        LUT-applied image
    """
    # Normalize image to 0-1
    img_norm = image.astype(np.float64) / 255.0

    # Scale to LUT coordinates
    coords = img_norm * (size - 1)
    coords = np.clip(coords, 0, size - 1)

    # Trilinear interpolation
    r_idx = np.floor(coords[:, :, 0]).astype(np.int32)
    g_idx = np.floor(coords[:, :, 1]).astype(np.int32)
    b_idx = np.floor(coords[:, :, 2]).astype(np.int32)

    r_frac = coords[:, :, 0] - r_idx
    g_frac = coords[:, :, 1] - g_idx
    b_frac = coords[:, :, 2] - b_idx

    # Clamp indices
    r_idx = np.clip(r_idx, 0, size - 2)
    g_idx = np.clip(g_idx, 0, size - 2)
    b_idx = np.clip(b_idx, 0, size - 2)

    # Get 8 corner values
    c000 = lut_data[r_idx, g_idx, b_idx]
    c100 = lut_data[r_idx + 1, g_idx, b_idx]
    c010 = lut_data[r_idx, g_idx + 1, b_idx]
    c110 = lut_data[r_idx + 1, g_idx + 1, b_idx]
    c001 = lut_data[r_idx, g_idx, b_idx + 1]
    c101 = lut_data[r_idx + 1, g_idx, b_idx + 1]
    c011 = lut_data[r_idx, g_idx + 1, b_idx + 1]
    c111 = lut_data[r_idx + 1, g_idx + 1, b_idx + 1]

    # Trilinear interpolation
    result = (
        c000 * (1 - r_frac)[:, :, np.newaxis] * (1 - g_frac)[:, :, np.newaxis] * (1 - b_frac)[:, :, np.newaxis] +
        c100 * r_frac[:, :, np.newaxis] * (1 - g_frac)[:, :, np.newaxis] * (1 - b_frac)[:, :, np.newaxis] +
        c010 * (1 - r_frac)[:, :, np.newaxis] * g_frac[:, :, np.newaxis] * (1 - b_frac)[:, :, np.newaxis] +
        c110 * r_frac[:, :, np.newaxis] * g_frac[:, :, np.newaxis] * (1 - b_frac)[:, :, np.newaxis] +
        c001 * (1 - r_frac)[:, :, np.newaxis] * (1 - g_frac)[:, :, np.newaxis] * b_frac[:, :, np.newaxis] +
        c101 * r_frac[:, :, np.newaxis] * (1 - g_frac)[:, :, np.newaxis] * b_frac[:, :, np.newaxis] +
        c011 * (1 - r_frac)[:, :, np.newaxis] * g_frac[:, :, np.newaxis] * b_frac[:, :, np.newaxis] +
        c111 * r_frac[:, :, np.newaxis] * g_frac[:, :, np.newaxis] * b_frac[:, :, np.newaxis]
    )

    return np.clip(result * 255, 0, 255).astype(np.uint8)