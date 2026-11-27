"""Intelligent colour grading engine.

Provides automatic colour correction, cinematic look development,
reference-image colour matching, film emulation, and day-to-night grading.
"""

from __future__ import annotations

import logging
from typing import Any, Dict, List, Optional, Tuple

import numpy as np

log = logging.getLogger("colour.grading")


# ---------------------------------------------------------------------------
# Cinematic Look Presets
# ---------------------------------------------------------------------------

CINEMATIC_LOOKS = {
    "natural": {
        "name": "Natural",
        "description": "Clean, natural look with balanced tones",
        "exposure_adjust": 0.0,
        "contrast": 1.0,
        "saturation": 1.0,
        "temperature_shift": 0,
        "shadow_lift": 0.0,
        "highlight_roll": 1.0,
    },
    "warm": {
        "name": "Warm",
        "description": "Warm, golden tones for inviting atmosphere",
        "exposure_adjust": 0.1,
        "contrast": 1.1,
        "saturation": 1.1,
        "temperature_shift": 800,
        "shadow_lift": 0.05,
        "highlight_roll": 0.95,
    },
    "cool": {
        "name": "Cool",
        "description": "Cool, blue tones for dramatic or melancholic scenes",
        "exposure_adjust": 0.0,
        "contrast": 1.15,
        "saturation": 0.9,
        "temperature_shift": -800,
        "shadow_lift": 0.0,
        "highlight_roll": 1.0,
    },
    "dramatic": {
        "name": "Dramatic",
        "description": "High contrast, desaturated, cinematic",
        "exposure_adjust": -0.1,
        "contrast": 1.3,
        "saturation": 0.8,
        "temperature_shift": 0,
        "shadow_lift": -0.1,
        "highlight_roll": 0.9,
    },
    "film_noir": {
        "name": "Film Noir",
        "description": "High contrast, desaturated, moody",
        "exposure_adjust": -0.2,
        "contrast": 1.4,
        "saturation": 0.3,
        "temperature_shift": 0,
        "shadow_lift": -0.15,
        "highlight_roll": 0.85,
    },
    "vintage": {
        "name": "Vintage",
        "description": "Warm, faded, film-like",
        "exposure_adjust": 0.05,
        "contrast": 0.9,
        "saturation": 0.85,
        "temperature_shift": 500,
        "shadow_lift": 0.1,
        "highlight_roll": 0.9,
    },
    "bleach_bypass": {
        "name": "Bleach Bypass",
        "description": "Desaturated with high contrast",
        "exposure_adjust": 0.0,
        "contrast": 1.25,
        "saturation": 0.5,
        "temperature_shift": 0,
        "shadow_lift": 0.0,
        "highlight_roll": 0.95,
    },
    "day_to_night": {
        "name": "Day to Night",
        "description": "Transform daytime to nighttime",
        "exposure_adjust": -0.6,
        "contrast": 1.2,
        "saturation": 0.6,
        "temperature_shift": -1500,
        "shadow_lift": -0.2,
        "highlight_roll": 0.7,
    },
}


# ---------------------------------------------------------------------------
# Automatic Colour Correction
# ---------------------------------------------------------------------------

def auto_colour_correct(
    image: np.ndarray,
    target_exposure: float = 0.5,
    preserve_highlights: bool = True,
) -> Dict[str, Any]:
    """Automatically correct colour and exposure.

    Args:
        image: Input image (numpy array HxWx3)
        target_exposure: Target mean luminance (0-1, 0.5 = middle gray)
        preserve_highlights: Whether to protect highlights from clipping

    Returns:
        Dict with corrected image and adjustments
    """
    from .colour_analysis import analyze_exposure, analyze_white_balance

    # Analyze current state
    exposure = analyze_exposure(image)
    wb = analyze_white_balance(image)

    # Compute exposure correction
    current_mean = exposure["mean_luma"] / 255.0
    exposure_adjust = target_exposure - current_mean
    
    # Compute white balance correction
    wb_corrections = wb["recommended_corrections"]

    # Apply corrections
    corrected = image.copy().astype(np.float64)

    # 1. White balance correction (multiplicative)
    for c, factor in enumerate([wb_corrections["b"], wb_corrections["g"], wb_corrections["r"]]):
        corrected[:, :, c] *= factor

    # 2. Exposure correction (linear)
    if exposure_adjust > 0:
        corrected = corrected * (1 + exposure_adjust * 0.5)
    else:
        corrected = corrected * (1 + exposure_adjust * 0.3)

    # 3. Highlight protection
    if preserve_highlights:
        # Soft clip highlights
        max_val = 255.0
        highlight_mask = corrected > (max_val * 0.9)
        if np.any(highlight_mask):
            # Soft rolloff for highlights
            for c in range(3):
                channel = corrected[:, :, c]
                excess = np.maximum(channel - max_val * 0.9, 0)
                channel = np.where(channel > max_val * 0.9, 
                                   max_val * 0.9 + excess * 0.3, channel)
                corrected[:, :, c] = channel

    # Clamp to valid range
    corrected = np.clip(corrected, 0, 255).astype(np.uint8)

    result = {
        "corrected_image": corrected,
        "adjustments": {
            "exposure_adjust": round(exposure_adjust, 3),
            "wb_correction_r": round(wb_corrections["r"], 3),
            "wb_correction_g": round(wb_corrections["g"], 3),
            "wb_correction_b": round(wb_corrections["b"], 3),
        },
        "status": "success",
    }

    log.info("Auto colour correct: exposure_adjust=%.3f, wb=[%.3f, %.3f, %.3f]",
             exposure_adjust, wb_corrections["r"], wb_corrections["g"], wb_corrections["b"])
    return result


# ---------------------------------------------------------------------------
# Cinematic Look Application
# ---------------------------------------------------------------------------

def apply_cinematic_look(
    image: np.ndarray,
    look: str = "natural",
    intensity: float = 1.0,
) -> Dict[str, Any]:
    """Apply a cinematic look to an image.

    Args:
        image: Input image (numpy array HxWx3)
        look: Look name from CINEMATIC_LOOKS
        intensity: Look intensity (0.0-1.0)

    Returns:
        Dict with graded image and look parameters
    """
    if look not in CINEMATIC_LOOKS:
        look = "natural"

    params = CINEMATIC_LOOKS[look]
    graded = image.copy().astype(np.float64)

    # Apply exposure adjustment
    exposure_adj = params["exposure_adjust"] * intensity
    graded = graded * (1 + exposure_adj)

    # Apply contrast
    contrast = 1.0 + (params["contrast"] - 1.0) * intensity
    gray = np.mean(graded, axis=2, keepdims=True)
    graded = gray + (graded - gray) * contrast

    # Apply saturation
    saturation = 1.0 + (params["saturation"] - 1.0) * intensity
    mean_gray = np.mean(graded, axis=2, keepdims=True)
    graded = mean_gray + (graded - mean_gray) * saturation

    # Apply temperature shift (simplified)
    temp_shift = params["temperature_shift"] * intensity
    if temp_shift > 0:
        # Warm: increase red, decrease blue
        graded[:, :, 2] *= (1 + temp_shift / 10000)
        graded[:, :, 0] *= (1 - temp_shift / 20000)
    elif temp_shift < 0:
        # Cool: increase blue, decrease red
        graded[:, :, 0] *= (1 - temp_shift / 10000)
        graded[:, :, 2] *= (1 + temp_shift / 20000)

    # Apply shadow lift
    shadow_lift = params["shadow_lift"] * intensity
    if shadow_lift != 0:
        shadow_mask = np.mean(graded, axis=2, keepdims=True) < 128
        graded = graded + shadow_lift * 255 * shadow_mask

    # Apply highlight roll
    highlight_roll = 1.0 + (params["highlight_roll"] - 1.0) * intensity
    if highlight_roll != 1.0:
        highlight_mask = np.mean(graded, axis=2, keepdims=True) > 170
        graded = graded * (1 - highlight_mask * (1 - highlight_roll))

    # Clamp
    graded = np.clip(graded, 0, 255).astype(np.uint8)

    result = {
        "graded_image": graded,
        "look": look,
        "look_name": params["name"],
        "intensity": intensity,
        "params_applied": {
            "exposure_adjust": round(params["exposure_adjust"] * intensity, 3),
            "contrast": round(contrast, 3),
            "saturation": round(saturation, 3),
            "temperature_shift": round(temp_shift, 1),
            "shadow_lift": round(params["shadow_lift"] * intensity, 3),
            "highlight_roll": round(highlight_roll, 3),
        },
        "status": "success",
    }

    log.info("Applied look '%s' (intensity=%.2f): %s", look, intensity, params["name"])
    return result


# ---------------------------------------------------------------------------
# Reference-Image Colour Matching
# ---------------------------------------------------------------------------

def match_reference_colour(
    source: np.ndarray,
    reference: np.ndarray,
    method: str = "histogram_matching",
) -> Dict[str, Any]:
    """Match the colour of source to reference image.

    Args:
        source: Source image to be modified
        reference: Reference image for colour matching
        method: Matching method ("histogram_matching", "mean_std", "reinhard")

    Returns:
        Dict with matched image and matching info
    """
    matched = source.copy().astype(np.float64)

    if method == "mean_std":
        # Mean and standard deviation matching (per channel)
        for c in range(3):
            src_mean = np.mean(source[:, :, c])
            src_std = np.std(source[:, :, c])
            ref_mean = np.mean(reference[:, :, c])
            ref_std = np.std(reference[:, :, c])

            if src_std > 0:
                matched[:, :, c] = (source[:, :, c].astype(np.float64) - src_mean) * (ref_std / src_std) + ref_mean

    elif method == "reinhard":
        # Reinhard colour transfer (simplified)
        # Convert to LAB-like space (approximate using RGB)
        for c in range(3):
            src_mean = np.mean(source[:, :, c])
            src_std = np.std(source[:, :, c])
            ref_mean = np.mean(reference[:, :, c])
            ref_std = np.std(reference[:, :, c])

            if src_std > 0:
                matched[:, :, c] = (source[:, :, c].astype(np.float64) - src_mean) * (ref_std / src_std) + ref_mean

    elif method == "histogram_matching":
        # Simple histogram matching per channel
        for c in range(3):
            # Compute CDFs
            src_hist, _ = np.histogram(source[:, :, c].flatten(), bins=256, range=(0, 256))
            ref_hist, _ = np.histogram(reference[:, :, c].flatten(), bins=256, range=(0, 256))

            # Normalize
            src_cdf = np.cumsum(src_hist) / (src_hist.sum() + 1e-8)
            ref_cdf = np.cumsum(ref_hist) / (ref_hist.sum() + 1e-8)

            # Create lookup table
            lut = np.zeros(256, dtype=np.uint8)
            for i in range(256):
                # Find closest match in ref CDF
                diff = np.abs(ref_cdf - src_cdf[i])
                lut[i] = np.argmin(diff)

            # Apply LUT
            matched[:, :, c] = lut[source[:, :, c]]

    # Clamp
    matched = np.clip(matched, 0, 255).astype(np.uint8)

    # Compute matching quality
    # Compare histograms of matched vs reference
    match_quality = 0.0
    for c in range(3):
        src_hist, _ = np.histogram(matched[:, :, c].flatten(), bins=256, range=(0, 256))
        ref_hist, _ = np.histogram(reference[:, :, c].flatten(), bins=256, range=(0, 256))
        # Correlation coefficient
        corr = np.corrcoef(src_hist, ref_hist)[0, 1]
        if not np.isnan(corr):
            match_quality += corr

    match_quality /= 3.0

    result = {
        "matched_image": matched,
        "method": method,
        "match_quality": round(float(match_quality), 3),
        "status": "success",
    }

    log.info("Reference colour match: method=%s, quality=%.3f", method, match_quality)
    return result


# ---------------------------------------------------------------------------
# Film Emulation
# ---------------------------------------------------------------------------

FILM_EMULATIONS = {
    "kodak_5219": {
        "name": "Kodak Vision3 500T",
        "description": "Tungsten-balanced motion picture film",
        "contrast": 1.1,
        "saturation": 0.9,
        "temperature_shift": -300,
        "shadow_lift": 0.05,
        "highlight_roll": 0.92,
        "grain": 0.02,
    },
    "fuji_eterna": {
        "name": "Fuji Eterna 500T",
        "description": "Fine grain tungsten film",
        "contrast": 1.05,
        "saturation": 0.85,
        "temperature_shift": 0,
        "shadow_lift": 0.08,
        "highlight_roll": 0.95,
        "grain": 0.015,
    },
    "kodak_2383": {
        "name": "Kodak 2383 (Print)",
        "description": "Print film with high contrast",
        "contrast": 1.2,
        "saturation": 1.0,
        "temperature_shift": 200,
        "shadow_lift": -0.05,
        "highlight_roll": 0.88,
        "grain": 0.01,
    },
}


def apply_film_emulation(
    image: np.ndarray,
    film_stock: str = "kodak_5219",
    intensity: float = 1.0,
) -> Dict[str, Any]:
    """Apply film emulation to an image.

    Args:
        image: Input image (numpy array HxWx3)
        film_stock: Film stock name from FILM_EMULATIONS
        intensity: Emulation intensity (0.0-1.0)

    Returns:
        Dict with emulated image and parameters
    """
    if film_stock not in FILM_EMULATIONS:
        film_stock = "kodak_5219"

    params = FILM_EMULATIONS[film_stock]
    emulated = image.copy().astype(np.float64)

    # Apply contrast
    contrast = 1.0 + (params["contrast"] - 1.0) * intensity
    gray = np.mean(emulated, axis=2, keepdims=True)
    emulated = gray + (emulated - gray) * contrast

    # Apply saturation
    saturation = 1.0 + (params["saturation"] - 1.0) * intensity
    mean_gray = np.mean(emulated, axis=2, keepdims=True)
    emulated = mean_gray + (emulated - mean_gray) * saturation

    # Apply temperature shift
    temp_shift = params["temperature_shift"] * intensity
    if temp_shift > 0:
        emulated[:, :, 2] *= (1 + temp_shift / 10000)
        emulated[:, :, 0] *= (1 - temp_shift / 20000)
    elif temp_shift < 0:
        emulated[:, :, 0] *= (1 - temp_shift / 10000)
        emulated[:, :, 2] *= (1 + temp_shift / 20000)

    # Apply shadow lift
    shadow_lift = params["shadow_lift"] * intensity
    if shadow_lift != 0:
        shadow_mask = np.mean(emulated, axis=2, keepdims=True) < 128
        emulated = emulated + shadow_lift * 255 * shadow_mask

    # Apply highlight roll
    highlight_roll = 1.0 + (params["highlight_roll"] - 1.0) * intensity
    if highlight_roll != 1.0:
        highlight_mask = np.mean(emulated, axis=2, keepdims=True) > 170
        emulated = emulated * (1 - highlight_mask * (1 - highlight_roll))

    # Add film grain (simulated)
    grain = params["grain"] * intensity
    if grain > 0:
        noise = np.random.normal(0, grain * 255, emulated.shape)
        emulated = emulated + noise

    # Clamp
    emulated = np.clip(emulated, 0, 255).astype(np.uint8)

    result = {
        "emulated_image": emulated,
        "film_stock": film_stock,
        "film_name": params["name"],
        "description": params["description"],
        "intensity": intensity,
        "grain": grain,
        "status": "success",
    }

    log.info("Film emulation applied: %s (intensity=%.2f)", params["name"], intensity)
    return result


# ---------------------------------------------------------------------------
# Day-to-Night Transformation
# ---------------------------------------------------------------------------

def day_to_night(
    image: np.ndarray,
    intensity: float = 1.0,
) -> Dict[str, Any]:
    """Transform a daytime image to nighttime.

    Args:
        image: Input daytime image (numpy array HxWx3)
        intensity: Transformation intensity (0.0-1.0)

    Returns:
        Dict with nighttime image and parameters
    """
    night = image.copy().astype(np.float64)

    # Darken overall
    night = night * (1 - 0.6 * intensity)

    # Desaturate
    gray = np.mean(night, axis=2, keepdims=True)
    night = gray + (night - gray) * (1 - 0.4 * intensity)

    # Cool color temperature
    night[:, :, 0] *= (1 + 0.3 * intensity)  # Increase blue
    night[:, :, 2] *= (1 - 0.2 * intensity)  # Decrease red

    # Crush shadows
    shadow_mask = np.mean(night, axis=2, keepdims=True) < 80
    night = night * (1 - shadow_mask * 0.4 * intensity)

    # Reduce highlights
    highlight_mask = np.mean(night, axis=2, keepdims=True) > 200
    night = night * (1 - highlight_mask * 0.3 * intensity)

    # Add blue tint to shadows
    shadow_tint = np.array([0.1, 0.05, 0.0], dtype=np.float64) * 255 * intensity
    night = night + shadow_tint * shadow_mask

    # Clamp
    night = np.clip(night, 0, 255).astype(np.uint8)

    result = {
        "night_image": night,
        "intensity": intensity,
        "params": {
            "darkening": 0.6 * intensity,
            "desaturation": 0.4 * intensity,
            "temperature_shift": -1500 * intensity,
            "shadow_crush": 0.4 * intensity,
        },
        "status": "success",
    }

    log.info("Day-to-night transformation: intensity=%.2f", intensity)
    return result


# ---------------------------------------------------------------------------
# Project-Wide Shot Matching
# ---------------------------------------------------------------------------

def match_project_shots(
    frames: List[np.ndarray],
    reference_frame: int = 0,
    method: str = "mean_std",
) -> Dict[str, Any]:
    """Match colour across all shots in a project.

    Args:
        frames: List of frame arrays
        reference_frame: Index of the reference frame
        method: Matching method

    Returns:
        Dict with matched frames and statistics
    """
    if len(frames) < 2:
        return {
            "status": "insufficient_frames",
            "matched_frames": frames,
        }

    ref = frames[reference_frame]
    matched_frames = []

    for i, frame in enumerate(frames):
        if i == reference_frame:
            matched_frames.append(frame.copy())
            continue

        result = match_reference_colour(frame, ref, method=method)
        matched_frames.append(result["matched_image"])

    result = {
        "matched_frames": matched_frames,
        "reference_frame": reference_frame,
        "method": method,
        "status": "success",
        "total_frames": len(frames),
    }

    log.info("Project shot matching: %d frames matched to frame %d", len(frames), reference_frame)
    return result


# ---------------------------------------------------------------------------
# Colour Grading Pipeline
# ---------------------------------------------------------------------------

def colour_grading_pipeline(
    image: np.ndarray,
    operations: List[Dict[str, Any]],
) -> Dict[str, Any]:
    """Execute a sequence of colour grading operations.

    Args:
        image: Input image (numpy array HxWx3)
        operations: List of operation dicts with 'type' and parameters

    Returns:
        Dict with graded image and operation results
    """
    current = image.copy()
    results = []

    for i, op in enumerate(operations):
        op_type = op.get("type", "")

        try:
            if op_type == "auto_correct":
                result = auto_colour_correct(
                    current,
                    target_exposure=op.get("target_exposure", 0.5),
                    preserve_highlights=op.get("preserve_highlights", True),
                )
                current = result["corrected_image"]
                results.append({
                    "operation": i,
                    "type": op_type,
                    "status": "success",
                    "adjustments": result["adjustments"],
                })

            elif op_type == "apply_look":
                result = apply_cinematic_look(
                    current,
                    look=op.get("look", "natural"),
                    intensity=op.get("intensity", 1.0),
                )
                current = result["graded_image"]
                results.append({
                    "operation": i,
                    "type": op_type,
                    "status": "success",
                    "look": result["look_name"],
                })

            elif op_type == "match_reference":
                # Would need reference image - placeholder
                results.append({
                    "operation": i,
                    "type": op_type,
                    "status": "skipped",
                    "note": "Reference image required",
                })

            elif op_type == "film_emulation":
                result = apply_film_emulation(
                    current,
                    film_stock=op.get("film_stock", "kodak_5219"),
                    intensity=op.get("intensity", 1.0),
                )
                current = result["emulated_image"]
                results.append({
                    "operation": i,
                    "type": op_type,
                    "status": "success",
                    "film_stock": result["film_name"],
                })

            elif op_type == "day_to_night":
                result = day_to_night(
                    current,
                    intensity=op.get("intensity", 1.0),
                )
                current = result["night_image"]
                results.append({
                    "operation": i,
                    "type": op_type,
                    "status": "success",
                    "intensity": result["intensity"],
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
        "graded_image": current,
        "operation_results": results,
        "status": "completed",
    }