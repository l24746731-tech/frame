"""Professional colour analysis for cinematography.

Provides exposure, white-balance, highlight/shadow, skin-tone, saturation,
and contrast analysis for individual frames and shot sequences.
"""

from __future__ import annotations

import logging
from typing import Any, Dict, List, Optional, Tuple

import numpy as np

log = logging.getLogger("colour.analysis")


# ---------------------------------------------------------------------------
# Exposure Analysis
# ---------------------------------------------------------------------------

def analyze_exposure(
    image: np.ndarray,
    method: str = "histogram",
) -> Dict[str, Any]:
    """Analyze the exposure of an image.

    Args:
        image: Input image (numpy array HxWx3, BGR or RGB)
        method: Analysis method ("histogram", "zones", "percentile")

    Returns:
        Dict with exposure metrics and recommendations
    """
    # Convert to grayscale for luminance analysis
    if len(image.shape) == 3:
        gray = np.mean(image, axis=2).astype(np.float64)
    else:
        gray = image.astype(np.float64)

    h, w = gray.shape[:2]
    total_pixels = h * w

    # Basic statistics
    mean_luma = float(np.mean(gray))
    median_luma = float(np.median(gray))
    std_luma = float(np.std(gray))
    min_luma = float(np.min(gray))
    max_luma = float(np.max(gray))

    # Histogram analysis
    hist, _ = np.histogram(gray, bins=256, range=(0, 255))
    hist_norm = hist / total_pixels

    # Zones analysis (Zone System)
    # Zone 0: pure black, Zone 1: near black, ..., Zone 5: 18% gray, ..., Zone 10: pure white
    zones = {}
    zone_thresholds = [0, 25, 51, 76, 102, 128, 153, 179, 204, 230, 255]
    for i in range(10):
        lower = zone_thresholds[i]
        upper = zone_thresholds[i + 1]
        zone_pixels = np.sum((gray >= lower) & (gray < upper))
        zones[f"zone_{i}"] = float(zone_pixels / total_pixels)

    # Clipping analysis
    shadow_clipped = float(np.sum(gray < 5) / total_pixels)
    highlight_clipped = float(np.sum(gray > 250) / total_pixels)

    # Percentile analysis
    p1 = float(np.percentile(gray, 1))
    p5 = float(np.percentile(gray, 5))
    p95 = float(np.percentile(gray, 95))
    p99 = float(np.percentile(gray, 99))

    # Determine exposure quality
    if shadow_clipped > 0.05:
        exposure_status = "underexposed"
        exposure_score = 0.3
    elif highlight_clipped > 0.05:
        exposure_status = "overexposed"
        exposure_score = 0.3
    elif 80 <= mean_luma <= 170:
        exposure_status = "well_exposed"
        exposure_score = 1.0
    elif mean_luma < 80:
        exposure_status = "slightly_underexposed"
        exposure_score = 0.6
    else:
        exposure_status = "slightly_overexposed"
        exposure_score = 0.6

    result = {
        "exposure_score": round(exposure_score, 3),
        "exposure_status": exposure_status,
        "mean_luma": round(mean_luma, 2),
        "median_luma": round(median_luma, 2),
        "std_luma": round(std_luma, 2),
        "min_luma": round(min_luma, 2),
        "max_luma": round(max_luma, 2),
        "shadow_clipped": round(shadow_clipped, 4),
        "highlight_clipped": round(highlight_clipped, 4),
        "percentiles": {
            "p1": round(p1, 2),
            "p5": round(p5, 2),
            "p95": round(p95, 2),
            "p99": round(p99, 2),
        },
        "zones": zones,
        "recommendations": [],
    }

    # Add recommendations
    if shadow_clipped > 0.05:
        result["recommendations"].append(
            f"Shadow clipping detected ({shadow_clipped:.1%}). Lift shadows or reduce contrast."
        )
    if highlight_clipped > 0.05:
        result["recommendations"].append(
            f"Highlight clipping detected ({highlight_clipped:.1%}). Reduce highlights or exposure."
        )
    if exposure_status == "underexposed":
        result["recommendations"].append("Increase exposure to bring midtones up.")
    elif exposure_status == "overexposed":
        result["recommendations"].append("Decrease exposure to recover highlight detail.")
    if not result["recommendations"]:
        result["recommendations"].append("Exposure is well-balanced.")

    log.info("Exposure analysis: %s (score=%.3f, mean=%.1f)", exposure_status, exposure_score, mean_luma)
    return result


# ---------------------------------------------------------------------------
# White Balance Analysis
# ---------------------------------------------------------------------------

def analyze_white_balance(
    image: np.ndarray,
) -> Dict[str, Any]:
    """Analyze the white balance of an image.

    Args:
        image: Input image (numpy array HxWx3, BGR or RGB)

    Returns:
        Dict with white-balance metrics and corrections
    """
    if len(image.shape) != 3 or image.shape[2] < 3:
        return {"status": "invalid_image", "wb_score": 0.0}

    # Assume BGR order (OpenCV convention) - convert to RGB for analysis
    # Actually, we'll work with the raw channels and note the order
    b_channel = image[:, :, 0].astype(np.float64)
    g_channel = image[:, :, 1].astype(np.float64)
    r_channel = image[:, :, 2].astype(np.float64)

    # Average per channel
    avg_b = float(np.mean(b_channel))
    avg_g = float(np.mean(g_channel))
    avg_r = float(np.mean(r_channel))

    # White balance ratios
    # Perfect white balance: R = G = B
    # If R > G, image is warm (red bias); if B > G, image is cool (blue bias)
    rg_ratio = avg_r / avg_g if avg_g > 0 else 1.0
    bg_ratio = avg_b / avg_g if avg_g > 0 else 1.0

    # Color temperature estimation (simplified)
    # Based on ratio of red to blue
    if rg_ratio > 1.05:
        wb_bias = "warm"
        temp_estimate = 3200 + (1.0 - rg_ratio) * 2000  # Lower temp = warmer
    elif bg_ratio > 1.05:
        wb_bias = "cool"
        temp_estimate = 6500 + (bg_ratio - 1.0) * 2000  # Higher temp = cooler
    else:
        wb_bias = "neutral"
        temp_estimate = 5500

    temp_estimate = max(2000, min(10000, temp_estimate))

    # White balance score
    # 1.0 = perfect neutral, lower = more bias
    deviation = max(abs(rg_ratio - 1.0), abs(bg_ratio - 1.0))
    wb_score = max(0.0, 1.0 - deviation * 5)  # 20% deviation = 0 score

    # Recommended corrections (multiplicative factors to neutralize)
    # To neutralize: multiply each channel to match green
    r_correction = avg_g / avg_r if avg_r > 0 else 1.0
    b_correction = avg_g / avg_b if avg_b > 0 else 1.0

    result = {
        "wb_score": round(wb_score, 3),
        "wb_bias": wb_bias,
        "estimated_temperature": round(temp_estimate),
        "channel_averages": {
            "r": round(avg_r, 2),
            "g": round(avg_g, 2),
            "b": round(avg_b, 2),
        },
        "ratios": {
            "rg": round(rg_ratio, 3),
            "bg": round(bg_ratio, 3),
        },
        "recommended_corrections": {
            "r": round(r_correction, 3),
            "g": 1.0,
            "b": round(b_correction, 3),
        },
        "recommendations": [],
    }

    if wb_bias == "warm":
        result["recommendations"].append(
            "Image has warm (red/yellow) bias. Consider cooling white balance."
        )
    elif wb_bias == "cool":
        result["recommendations"].append(
            "Image has cool (blue) bias. Consider warming white balance."
        )
    else:
        result["recommendations"].append("White balance is neutral.")

    log.info("White balance: %s (score=%.3f, temp=%dK)", wb_bias, wb_score, int(temp_estimate))
    return result


# ---------------------------------------------------------------------------
# Skin Tone Analysis
# ---------------------------------------------------------------------------

def analyze_skin_tone(
    image: np.ndarray,
    skin_mask: Optional[np.ndarray] = None,
) -> Dict[str, Any]:
    """Analyze skin tones in an image.

    Args:
        image: Input image (numpy array HxWx3)
        skin_mask: Optional binary mask of skin regions

    Returns:
        Dict with skin-tone analysis
    """
    if skin_mask is None:
        # Simple skin detection using HSV heuristic
        if len(image.shape) == 3:
            hsv = np.zeros_like(image, dtype=np.float64)
            # Simple RGB to HSV approximation
            r = image[:, :, 2].astype(np.float64)
            g = image[:, :, 1].astype(np.float64)
            b = image[:, :, 0].astype(np.float64)
            
            max_c = np.maximum(np.maximum(r, g), b)
            min_c = np.minimum(np.minimum(r, g), b)
            delta = max_c - min_c
            
            # Hue approximation
            # Skin hue range: approximately 0-50 degrees (reddish)
            hue = np.zeros_like(max_c)
            # Red dominance
            skin_mask = (r > g) & (r > b) & (r - g > 10) & (r - b > 10) & (r > 50)
            skin_mask = skin_mask.astype(np.uint8)
        else:
            skin_mask = np.zeros(image.shape[:2], dtype=np.uint8)

    # Extract skin regions
    skin_pixels = image[skin_mask > 0]
    
    if len(skin_pixels) == 0:
        return {
            "skin_score": 0.5,
            "skin_detected": False,
            "status": "no_skin_detected",
            "recommendations": ["No skin regions detected."],
        }

    # Analyze skin color in RGB
    avg_r = float(np.mean(skin_pixels[:, 2])) if len(skin_pixels.shape) > 1 else float(np.mean(skin_pixels[2]))
    avg_g = float(np.mean(skin_pixels[:, 1])) if len(skin_pixels.shape) > 1 else float(np.mean(skin_pixels[1]))
    avg_b = float(np.mean(skin_pixels[:, 0])) if len(skin_pixels.shape) > 1 else float(np.mean(skin_pixels[0]))

    # Skin tone analysis
    # Healthy skin has R > G > B with specific ratios
    # Typical skin: R/G ≈ 1.2-1.4, R/B ≈ 1.5-2.0
    rg_ratio = avg_r / avg_g if avg_g > 0 else 1.0
    rb_ratio = avg_r / avg_b if avg_b > 0 else 1.0

    # Skin tone quality score
    # Ideal: rg_ratio in [1.2, 1.4], rb_ratio in [1.5, 2.0]
    rg_score = 1.0 - abs(rg_ratio - 1.3) / 0.3 if 1.0 <= rg_ratio <= 1.6 else 0.5
    rb_score = 1.0 - abs(rb_ratio - 1.7) / 0.5 if 1.2 <= rb_ratio <= 2.2 else 0.5
    skin_score = (rg_score + rb_score) / 2

    # Detect common issues
    issues = []
    if rg_ratio < 1.1:
        issues.append("Skin appears too cool/yellow (low red relative to green)")
    elif rg_ratio > 1.5:
        issues.append("Skin appears too warm/red (high red relative to green)")
    
    if rb_ratio < 1.4:
        issues.append("Skin may have magenta/cyan cast")
    elif rb_ratio > 2.1:
        issues.append("Skin may be overly warm/saturated")

    result = {
        "skin_score": round(skin_score, 3),
        "skin_detected": True,
        "skin_pixel_count": len(skin_pixels),
        "avg_rgb": {
            "r": round(avg_r, 2),
            "g": round(avg_g, 2),
            "b": round(avg_b, 2),
        },
        "ratios": {
            "rg": round(rg_ratio, 3),
            "rb": round(rb_ratio, 3),
        },
        "issues": issues,
        "recommendations": [],
    }

    if skin_score < 0.6:
        result["recommendations"].append(
            "Skin tones may need correction. Consider adjusting white balance and saturation."
        )
    else:
        result["recommendations"].append("Skin tones appear healthy.")

    if issues:
        result["recommendations"].extend(issues)

    log.info("Skin tone analysis: score=%.3f, rg=%.3f, rb=%.3f", skin_score, rg_ratio, rb_ratio)
    return result


# ---------------------------------------------------------------------------
# Saturation and Contrast Analysis
# ---------------------------------------------------------------------------

def analyze_saturation_contrast(
    image: np.ndarray,
) -> Dict[str, Any]:
    """Analyze saturation and contrast of an image.

    Args:
        image: Input image (numpy array HxWx3)

    Returns:
        Dict with saturation and contrast metrics
    """
    if len(image.shape) != 3 or image.shape[2] < 3:
        return {"status": "invalid_image"}

    r = image[:, :, 2].astype(np.float64)
    g = image[:, :, 1].astype(np.float64)
    b = image[:, :, 0].astype(np.float64)

    # Saturation analysis (HSV-based approximation)
    max_c = np.maximum(np.maximum(r, g), b)
    min_c = np.minimum(np.minimum(r, g), b)
    delta = max_c - min_c
    
    # Saturation = delta / max_c (avoid division by zero)
    saturation = np.where(max_c > 0, delta / max_c, 0)
    avg_saturation = float(np.mean(saturation))
    std_saturation = float(np.std(saturation))

    # Contrast analysis
    gray = np.mean(image, axis=2).astype(np.float64)
    contrast_std = float(np.std(gray))
    contrast_range = float(np.max(gray) - np.min(gray))

    # Contrast ratio (Michelson contrast)
    mean_luma = float(np.mean(gray))
    michelson = contrast_range / (2 * mean_luma + 1e-8) if mean_luma > 0 else 0

    # Determine quality
    if avg_saturation < 0.1:
        sat_status = "desaturated"
        sat_score = 0.3
    elif avg_saturation > 0.6:
        sat_status = "oversaturated"
        sat_score = 0.4
    elif 0.2 <= avg_saturation <= 0.5:
        sat_status = "well_balanced"
        sat_score = 1.0
    else:
        sat_status = "moderate"
        sat_score = 0.7

    if contrast_std < 30:
        contrast_status = "low_contrast"
        contrast_score = 0.3
    elif contrast_std > 80:
        contrast_status = "high_contrast"
        contrast_score = 0.7
    else:
        contrast_status = "well_balanced"
        contrast_score = 1.0

    result = {
        "saturation_score": round(sat_score, 3),
        "saturation_status": sat_status,
        "avg_saturation": round(avg_saturation, 3),
        "std_saturation": round(std_saturation, 3),
        "contrast_score": round(contrast_score, 3),
        "contrast_status": contrast_status,
        "contrast_std": round(contrast_std, 2),
        "contrast_range": round(contrast_range, 2),
        "michelson_contrast": round(michelson, 3),
        "recommendations": [],
    }

    if sat_status == "desaturated":
        result["recommendations"].append("Image is desaturated. Increase saturation for more vivid colors.")
    elif sat_status == "oversaturated":
        result["recommendations"].append("Image is oversaturated. Reduce saturation for more natural look.")
    
    if contrast_status == "low_contrast":
        result["recommendations"].append("Image has low contrast. Increase contrast for more depth.")
    elif contrast_status == "high_contrast":
        result["recommendations"].append("Image has high contrast. Consider reducing for more detail.")

    if not result["recommendations"]:
        result["recommendations"].append("Saturation and contrast are well-balanced.")

    log.info("Saturation/contrast: sat=%s (%.3f), contrast=%s (%.3f)", 
             sat_status, avg_saturation, contrast_status, contrast_std)
    return result


# ---------------------------------------------------------------------------
# Shot-to-Shot Colour Consistency
# ---------------------------------------------------------------------------

def analyze_shot_consistency(
    frames: List[np.ndarray],
    reference_frame: int = 0,
) -> Dict[str, Any]:
    """Analyze colour consistency across a sequence of shots.

    Args:
        frames: List of frame arrays
        reference_frame: Index of the reference frame for comparison

    Returns:
        Dict with consistency metrics
    """
    if len(frames) < 2:
        return {
            "status": "insufficient_frames",
            "consistency_score": 1.0,
        }

    ref = frames[reference_frame]
    
    # Compute reference statistics
    ref_stats = _compute_frame_stats(ref)

    # Compare all frames to reference
    deviations = []
    per_frame = []

    for i, frame in enumerate(frames):
        if i == reference_frame:
            per_frame.append({
                "frame": i,
                "deviation": 0.0,
                "status": "reference",
            })
            continue

        frame_stats = _compute_frame_stats(frame)
        
        # Calculate multi-dimensional deviation
        deviation = _compute_stat_deviation(ref_stats, frame_stats)
        deviations.append(deviation)
        
        per_frame.append({
            "frame": i,
            "deviation": round(deviation, 4),
            "status": "consistent" if deviation < 0.1 else "inconsistent" if deviation < 0.3 else "very_inconsistent",
        })

    # Overall consistency
    avg_deviation = float(np.mean(deviations)) if deviations else 0.0
    max_deviation = float(np.max(deviations)) if deviations else 0.0
    consistency_score = max(0.0, 1.0 - avg_deviation * 2)  # 0.5 deviation = 0 score

    # Count inconsistent frames
    inconsistent_count = sum(1 for p in per_frame if p["status"] != "consistent" and p["status"] != "reference")

    result = {
        "consistency_score": round(consistency_score, 3),
        "avg_deviation": round(avg_deviation, 4),
        "max_deviation": round(max_deviation, 4),
        "reference_frame": reference_frame,
        "total_frames": len(frames),
        "inconsistent_frames": inconsistent_count,
        "per_frame": per_frame,
        "recommendations": [],
    }

    if consistency_score < 0.7:
        result["recommendations"].append(
            "Shot-to-shot colour consistency is poor. Consider applying shot matching."
        )
    elif inconsistent_count > 0:
        result["recommendations"].append(
            f"{inconsistent_count} frame(s) show significant colour deviation. Apply shot matching."
        )
    else:
        result["recommendations"].append("Colour consistency is good across all shots.")

    log.info("Shot consistency: score=%.3f, avg_dev=%.4f, inconsistent=%d/%d",
             consistency_score, avg_deviation, inconsistent_count, len(frames))
    return result


def _compute_frame_stats(frame: np.ndarray) -> Dict[str, float]:
    """Compute basic colour statistics for a frame."""
    if len(frame.shape) == 3:
        r = frame[:, :, 2].astype(np.float64)
        g = frame[:, :, 1].astype(np.float64)
        b = frame[:, :, 0].astype(np.float64)
    else:
        r = g = b = frame.astype(np.float64)

    return {
        "mean_r": float(np.mean(r)),
        "mean_g": float(np.mean(g)),
        "mean_b": float(np.mean(b)),
        "std_r": float(np.std(r)),
        "std_g": float(np.std(g)),
        "std_b": float(np.std(b)),
        "mean_luma": float(np.mean((r + g + b) / 3)),
        "std_luma": float(np.std((r + g + b) / 3)),
    }


def _compute_stat_deviation(ref_stats: Dict[str, float], frame_stats: Dict[str, float]) -> float:
    """Compute normalized deviation between two frame statistics."""
    deviations = []
    for key in ["mean_r", "mean_g", "mean_b", "std_r", "std_g", "std_b", "mean_luma", "std_luma"]:
        ref_val = ref_stats[key]
        frame_val = frame_stats[key]
        if ref_val > 0:
            dev = abs(frame_val - ref_val) / ref_val
        else:
            dev = abs(frame_val - ref_val) / 255.0
        deviations.append(dev)
    
    return float(np.mean(deviations))


# ---------------------------------------------------------------------------
# Comprehensive Colour Analysis
# ---------------------------------------------------------------------------

def analyze_colour(
    image: np.ndarray,
    skin_mask: Optional[np.ndarray] = None,
) -> Dict[str, Any]:
    """Perform comprehensive colour analysis on an image.

    Args:
        image: Input image (numpy array HxWx3)
        skin_mask: Optional skin mask

    Returns:
        Dict with all colour analysis results
    """
    exposure = analyze_exposure(image)
    white_balance = analyze_white_balance(image)
    skin_tone = analyze_skin_tone(image, skin_mask)
    saturation_contrast = analyze_saturation_contrast(image)

    # Overall colour quality score
    overall_score = np.mean([
        exposure["exposure_score"],
        white_balance["wb_score"],
        skin_tone.get("skin_score", 0.8),
        saturation_contrast["saturation_score"],
        saturation_contrast["contrast_score"],
    ])

    result = {
        "overall_score": round(float(overall_score), 3),
        "exposure": exposure,
        "white_balance": white_balance,
        "skin_tone": skin_tone,
        "saturation_contrast": saturation_contrast,
        "recommendations": [],
    }

    # Aggregate recommendations
    for section in ["exposure", "white_balance", "skin_tone", "saturation_contrast"]:
        recs = result[section].get("recommendations", [])
        result["recommendations"].extend(recs)

    # Determine overall grade
    if overall_score >= 0.8:
        result["grade"] = "A - Excellent"
    elif overall_score >= 0.6:
        result["grade"] = "B - Good"
    elif overall_score >= 0.4:
        result["grade"] = "C - Fair"
    else:
        result["grade"] = "D - Poor"

    log.info("Colour analysis: overall=%.3f, grade=%s", overall_score, result["grade"])
    return result