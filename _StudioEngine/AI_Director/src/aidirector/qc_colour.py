"""Quality Control for Professional Colour Grading.

Evaluates colour grading outputs for:
- Exposure consistency
- White balance
- Skin tones
- Highlight clipping
- Shadow detail
- Saturation
- Shot matching
- Temporal colour consistency
- HDR/SDR output integrity
"""

from __future__ import annotations

import logging
from typing import Any, Dict, List, Optional, Tuple

import numpy as np

log = logging.getLogger("qc.colour")

from .colour_analysis import (
    analyze_exposure, analyze_white_balance, analyze_skin_tone,
    analyze_saturation_contrast, analyze_shot_consistency
)


# ---------------------------------------------------------------------------
# Exposure Consistency
# ---------------------------------------------------------------------------

def evaluate_exposure_consistency(
    frames: List[np.ndarray],
    reference_frame: int = 0,
) -> Dict[str, Any]:
    """Evaluate exposure consistency across frames.

    Args:
        frames: List of frame arrays
        reference_frame: Index of reference frame

    Returns:
        Dict with exposure consistency metrics
    """
    if len(frames) < 2:
        return {"status": "insufficient_frames", "consistency_score": 1.0}

    exposures = [analyze_exposure(f) for f in frames]
    ref_exposure = exposures[reference_frame]

    deviations = []
    for i, exp in enumerate(exposures):
        if i == reference_frame:
            continue
        dev = abs(exp["mean_luma"] - ref_exposure["mean_luma"]) / 255.0
        deviations.append(dev)

    avg_dev = float(np.mean(deviations)) if deviations else 0.0
    consistency = max(0.0, 1.0 - avg_dev * 5)

    result = {
        "consistency_score": round(consistency, 3),
        "avg_deviation": round(avg_dev, 4),
        "max_deviation": round(float(np.max(deviations)) if deviations else 0.0, 4),
        "frames_analyzed": len(frames),
        "status": "excellent" if consistency >= 0.9 else "good" if consistency >= 0.75 else "fair" if consistency >= 0.6 else "poor",
    }

    log.info("Exposure consistency: score=%.3f, avg_dev=%.4f", consistency, avg_dev)
    return result


# ---------------------------------------------------------------------------
# White Balance Consistency
# ---------------------------------------------------------------------------

def evaluate_wb_consistency(
    frames: List[np.ndarray],
    reference_frame: int = 0,
) -> Dict[str, Any]:
    """Evaluate white balance consistency across frames."""
    if len(frames) < 2:
        return {"status": "insufficient_frames", "consistency_score": 1.0}

    wb_results = [analyze_white_balance(f) for f in frames]
    ref_wb = wb_results[reference_frame]

    deviations = []
    for i, wb in enumerate(wb_results):
        if i == reference_frame:
            continue
        # Compare channel ratios
        ref_rg = ref_wb["ratios"]["rg"]
        frame_rg = wb["ratios"]["rg"]
        dev = abs(frame_rg - ref_rg)
        deviations.append(dev)

    avg_dev = float(np.mean(deviations)) if deviations else 0.0
    consistency = max(0.0, 1.0 - avg_dev * 10)

    result = {
        "consistency_score": round(consistency, 3),
        "avg_deviation": round(avg_dev, 4),
        "frames_analyzed": len(frames),
        "status": "excellent" if consistency >= 0.9 else "good" if consistency >= 0.75 else "fair" if consistency >= 0.6 else "poor",
    }

    log.info("WB consistency: score=%.3f, avg_dev=%.4f", consistency, avg_dev)
    return result


# ---------------------------------------------------------------------------
# Skin Tone Consistency
# ---------------------------------------------------------------------------

def evaluate_skin_tone_consistency(
    frames: List[np.ndarray],
    reference_frame: int = 0,
) -> Dict[str, Any]:
    """Evaluate skin tone consistency across frames."""
    if len(frames) < 2:
        return {"status": "insufficient_frames", "consistency_score": 1.0}

    skin_results = [analyze_skin_tone(f) for f in frames]

    # Compare skin scores
    scores = [sr.get("skin_score", 0.8) for sr in skin_results if sr.get("skin_detected", False)]
    
    if len(scores) < 2:
        return {"status": "insufficient_skin", "consistency_score": 0.8}

    avg_score = float(np.mean(scores))
    std_score = float(np.std(scores))
    consistency = max(0.0, 1.0 - std_score * 2)

    result = {
        "consistency_score": round(consistency, 3),
        "avg_skin_score": round(avg_score, 3),
        "std_skin_score": round(std_score, 3),
        "frames_with_skin": len(scores),
        "frames_analyzed": len(frames),
        "status": "excellent" if consistency >= 0.9 else "good" if consistency >= 0.75 else "fair" if consistency >= 0.6 else "poor",
    }

    log.info("Skin tone consistency: score=%.3f, avg=%.3f, std=%.3f", consistency, avg_score, std_score)
    return result


# ---------------------------------------------------------------------------
# Highlight Clipping Evaluation
# ---------------------------------------------------------------------------

def evaluate_highlight_clipping(
    frames: List[np.ndarray],
    threshold: float = 250,
) -> Dict[str, Any]:
    """Evaluate highlight clipping across frames."""
    if len(frames) < 1:
        return {"status": "no_frames"}

    clipping_ratios = []
    for frame in frames:
        gray = np.mean(frame, axis=2) if len(frame.shape) == 3 else frame
        clipped = float(np.sum(gray > threshold) / gray.size)
        clipping_ratios.append(clipped)

    avg_clipping = float(np.mean(clipping_ratios))
    max_clipping = float(np.max(clipping_ratios))
    frames_with_clipping = sum(1 for c in clipping_ratios if c > 0.01)

    # Score: 0% clipping = 1.0, 5%+ clipping = 0.0
    score = max(0.0, 1.0 - avg_clipping * 20)

    result = {
        "score": round(score, 3),
        "avg_clipping_ratio": round(avg_clipping, 4),
        "max_clipping_ratio": round(max_clipping, 4),
        "frames_with_clipping": frames_with_clipping,
        "total_frames": len(frames),
        "status": "excellent" if score >= 0.9 else "good" if score >= 0.75 else "fair" if score >= 0.6 else "poor",
    }

    log.info("Highlight clipping: score=%.3f, avg=%.4f, frames_with_clipping=%d/%d",
             score, avg_clipping, frames_with_clipping, len(frames))
    return result


# ---------------------------------------------------------------------------
# Shadow Detail Evaluation
# ---------------------------------------------------------------------------

def evaluate_shadow_detail(
    frames: List[np.ndarray],
    threshold: float = 5,
) -> Dict[str, Any]:
    """Evaluate shadow detail across frames."""
    if len(frames) < 1:
        return {"status": "no_frames"}

    shadow_ratios = []
    for frame in frames:
        gray = np.mean(frame, axis=2) if len(frame.shape) == 3 else frame
        crushed = float(np.sum(gray < threshold) / gray.size)
        shadow_ratios.append(crushed)

    avg_crushed = float(np.mean(shadow_ratios))
    max_crushed = float(np.max(shadow_ratios))
    frames_with_crushing = sum(1 for c in shadow_ratios if c > 0.01)

    # Score: 0% crushed = 1.0, 5%+ crushed = 0.0
    score = max(0.0, 1.0 - avg_crushed * 20)

    result = {
        "score": round(score, 3),
        "avg_crushed_ratio": round(avg_crushed, 4),
        "max_crushed_ratio": round(max_crushed, 4),
        "frames_with_crushing": frames_with_crushing,
        "total_frames": len(frames),
        "status": "excellent" if score >= 0.9 else "good" if score >= 0.75 else "fair" if score >= 0.6 else "poor",
    }

    log.info("Shadow detail: score=%.3f, avg_crushed=%.4f, frames_with_crushing=%d/%d",
             score, avg_crushed, frames_with_crushing, len(frames))
    return result


# ---------------------------------------------------------------------------
# Saturation Consistency
# ---------------------------------------------------------------------------

def evaluate_saturation_consistency(
    frames: List[np.ndarray],
    reference_frame: int = 0,
) -> Dict[str, Any]:
    """Evaluate saturation consistency across frames."""
    if len(frames) < 2:
        return {"status": "insufficient_frames", "consistency_score": 1.0}

    sat_results = [analyze_saturation_contrast(f) for f in frames]
    ref_sat = sat_results[reference_frame]["avg_saturation"]

    deviations = []
    for i, sr in enumerate(sat_results):
        if i == reference_frame:
            continue
        dev = abs(sr["avg_saturation"] - ref_sat)
        deviations.append(dev)

    avg_dev = float(np.mean(deviations)) if deviations else 0.0
    consistency = max(0.0, 1.0 - avg_dev * 5)

    result = {
        "consistency_score": round(consistency, 3),
        "avg_deviation": round(avg_dev, 4),
        "reference_saturation": round(ref_sat, 3),
        "frames_analyzed": len(frames),
        "status": "excellent" if consistency >= 0.9 else "good" if consistency >= 0.75 else "fair" if consistency >= 0.6 else "poor",
    }

    log.info("Saturation consistency: score=%.3f, avg_dev=%.4f", consistency, avg_dev)
    return result


# ---------------------------------------------------------------------------
# Shot Matching Evaluation
# ---------------------------------------------------------------------------

def evaluate_shot_matching(
    original_frames: List[np.ndarray],
    matched_frames: List[np.ndarray],
) -> Dict[str, Any]:
    """Evaluate how well shot matching was applied.

    Args:
        original_frames: Original (unmatched) frames
        matched_frames: Colour-matched frames

    Returns:
        Dict with shot matching metrics
    """
    if len(original_frames) != len(matched_frames) or len(original_frames) < 2:
        return {"status": "invalid_input"}

    # Analyze consistency before and after
    before = analyze_shot_consistency(original_frames)
    after = analyze_shot_consistency(matched_frames)

    improvement = after["consistency_score"] - before["consistency_score"]

    result = {
        "before_consistency": before["consistency_score"],
        "after_consistency": after["consistency_score"],
        "improvement": round(improvement, 3),
        "improved": improvement > 0,
        "status": "improved" if improvement > 0.05 else "marginal" if improvement > 0 else "no_improvement",
    }

    log.info("Shot matching: before=%.3f, after=%.3f, improvement=%.3f",
             before["consistency_score"], after["consistency_score"], improvement)
    return result


# ---------------------------------------------------------------------------
# Temporal Colour Consistency
# ---------------------------------------------------------------------------

def evaluate_temporal_colour_consistency(
    frames: List[np.ndarray],
) -> Dict[str, Any]:
    """Evaluate temporal colour consistency across a frame sequence.

    Checks for colour flickering, sudden shifts, and gradual drift.
    """
    if len(frames) < 3:
        return {"status": "insufficient_frames", "consistency_score": 1.0}

    # Compute per-frame colour statistics
    stats = []
    for frame in frames:
        s = {
            "mean_r": float(np.mean(frame[:, :, 2])),
            "mean_g": float(np.mean(frame[:, :, 1])),
            "mean_b": float(np.mean(frame[:, :, 0])),
        }
        stats.append(s)

    # Check for sudden changes (flicker)
    changes = []
    for i in range(1, len(stats)):
        change = (
            abs(stats[i]["mean_r"] - stats[i-1]["mean_r"]) +
            abs(stats[i]["mean_g"] - stats[i-1]["mean_g"]) +
            abs(stats[i]["mean_b"] - stats[i-1]["mean_b"])
        ) / 3.0
        changes.append(change)

    avg_change = float(np.mean(changes))
    max_change = float(np.max(changes))
    std_change = float(np.std(changes))

    # Detect flicker: frames with unusually large changes
    threshold = avg_change * 3 if avg_change > 0 else 0
    flicker_frames = sum(1 for c in changes if c > threshold)
    flicker_ratio = flicker_frames / len(changes)

    # Detect drift: gradual increase/decrease over time
    # Check if the overall trend is monotonic
    r_values = [s["mean_r"] for s in stats]
    g_values = [s["mean_g"] for s in stats]
    b_values = [s["mean_b"] for s in stats]

    # Linear regression slope (simple)
    def compute_slope(values):
        n = len(values)
        x = np.arange(n)
        slope = np.polyfit(x, values, 1)[0]
        return slope

    r_slope = compute_slope(r_values)
    g_slope = compute_slope(g_values)
    b_slope = compute_slope(b_values)

    # Drift score: large slopes indicate drift
    drift_magnitude = (abs(r_slope) + abs(g_slope) + abs(b_slope)) / 3.0
    drift_score = max(0.0, 1.0 - drift_magnitude / 5.0)

    # Overall temporal consistency
    consistency = max(0.0, 1.0 - flicker_ratio * 0.5 - avg_change / 100.0)
    consistency = consistency * drift_score

    result = {
        "consistency_score": round(consistency, 3),
        "avg_frame_change": round(avg_change, 2),
        "max_frame_change": round(max_change, 2),
        "std_frame_change": round(std_change, 2),
        "flicker_frames": flicker_frames,
        "flicker_ratio": round(flicker_ratio, 3),
        "drift_magnitude": round(drift_magnitude, 2),
        "drift_score": round(drift_score, 3),
        "status": "excellent" if consistency >= 0.9 else "good" if consistency >= 0.75 else "fair" if consistency >= 0.6 else "poor",
    }

    log.info("Temporal colour consistency: score=%.3f, avg_change=%.2f, flicker=%d/%d, drift=%.2f",
             consistency, avg_change, flicker_frames, len(changes), drift_magnitude)
    return result


# ---------------------------------------------------------------------------
# HDR/SDR Output Integrity
# ---------------------------------------------------------------------------

def evaluate_hdr_sdr_integrity(
    frames: List[np.ndarray],
    target_space: str = "rec709",
) -> Dict[str, Any]:
    """Evaluate HDR/SDR output integrity.

    Args:
        frames: List of output frames
        target_space: Target colour space (rec709, rec2020, etc.)

    Returns:
        Dict with HDR/SDR integrity metrics
    """
    if len(frames) < 1:
        return {"status": "no_frames"}

    # Check value ranges
    all_in_range = True
    min_val = 255
    max_val = 0

    for frame in frames:
        frame_min = int(np.min(frame))
        frame_max = int(np.max(frame))
        min_val = min(min_val, frame_min)
        max_val = max(max_val, frame_max)

        # Check for clipping (values at 0 or 255)
        if frame_min == 0 or frame_max == 255:
            all_in_range = False

    # For SDR (8-bit), values should be in 0-255 range
    # For HDR, values may exceed 255

    if target_space in ("rec709", "srgb"):
        # SDR: values should be 0-255
        in_range = (min_val >= 0 and max_val <= 255)
        score = 1.0 if in_range and all_in_range else 0.8 if in_range else 0.5
    else:
        # HDR: values may exceed 255
        score = 1.0 if max_val > 0 else 0.5

    result = {
        "score": round(score, 3),
        "min_value": min_val,
        "max_value": max_val,
        "target_space": target_space,
        "all_in_range": all_in_range,
        "frames_analyzed": len(frames),
        "status": "excellent" if score >= 0.9 else "good" if score >= 0.75 else "fair" if score >= 0.6 else "poor",
    }

    log.info("HDR/SDR integrity: score=%.3f, range=[%d, %d], target=%s",
             score, min_val, max_val, target_space)
    return result


# ---------------------------------------------------------------------------
# Comprehensive Quality Control
# ---------------------------------------------------------------------------

def run_colour_qc(
    original_frames: List[np.ndarray],
    graded_frames: List[np.ndarray],
    reference_frame: int = 0,
) -> Dict[str, Any]:
    """Run comprehensive colour grading quality control.

    Args:
        original_frames: Original (ungraded) frames
        graded_frames: Colour-graded frames
        reference_frame: Index of reference frame

    Returns:
        Dict with comprehensive colour QC results
    """
    result = {
        "overall_score": 0.0,
        "metrics": {},
        "grades": {},
        "recommendations": [],
        "status": "assessing",
    }

    # 1. Exposure consistency (graded)
    exp_cons = evaluate_exposure_consistency(graded_frames, reference_frame)
    result["metrics"]["exposure_consistency"] = exp_cons
    result["grades"]["exposure"] = exp_cons.get("status", "unknown")

    # 2. White balance consistency (graded)
    wb_cons = evaluate_wb_consistency(graded_frames, reference_frame)
    result["metrics"]["wb_consistency"] = wb_cons
    result["grades"]["white_balance"] = wb_cons.get("status", "unknown")

    # 3. Skin tone consistency (graded)
    skin_cons = evaluate_skin_tone_consistency(graded_frames, reference_frame)
    result["metrics"]["skin_tone_consistency"] = skin_cons
    result["grades"]["skin_tone"] = skin_cons.get("status", "unknown")

    # 4. Highlight clipping (graded)
    highlight = evaluate_highlight_clipping(graded_frames)
    result["metrics"]["highlight_clipping"] = highlight
    result["grades"]["highlights"] = highlight.get("status", "unknown")

    # 5. Shadow detail (graded)
    shadow = evaluate_shadow_detail(graded_frames)
    result["metrics"]["shadow_detail"] = shadow
    result["grades"]["shadows"] = shadow.get("status", "unknown")

    # 6. Saturation consistency (graded)
    sat_cons = evaluate_saturation_consistency(graded_frames, reference_frame)
    result["metrics"]["saturation_consistency"] = sat_cons
    result["grades"]["saturation"] = sat_cons.get("status", "unknown")

    # 7. Shot matching (if both provided)
    if len(original_frames) == len(graded_frames) and len(original_frames) >= 2:
        shot_match = evaluate_shot_matching(original_frames, graded_frames)
        result["metrics"]["shot_matching"] = shot_match
        result["grades"]["shot_matching"] = shot_match.get("status", "unknown")

    # 8. Temporal colour consistency (graded)
    temporal = evaluate_temporal_colour_consistency(graded_frames)
    result["metrics"]["temporal_colour"] = temporal
    result["grades"]["temporal"] = temporal.get("status", "unknown")

    # 9. HDR/SDR integrity (graded)
    hdr_sdr = evaluate_hdr_sdr_integrity(graded_frames)
    result["metrics"]["hdr_sdr_integrity"] = hdr_sdr
    result["grades"]["hdr_sdr"] = hdr_sdr.get("status", "unknown")

    # Calculate overall score
    grade_map = {
        "excellent": 1.0, "good": 0.75, "fair": 0.5, "poor": 0.25,
        "improved": 0.9, "marginal": 0.6, "no_improvement": 0.4,
        "unknown": 0.5,
    }

    weights = {
        "exposure": 0.15,
        "white_balance": 0.15,
        "skin_tone": 0.15,
        "highlights": 0.10,
        "shadows": 0.10,
        "saturation": 0.10,
        "shot_matching": 0.10,
        "temporal": 0.10,
        "hdr_sdr": 0.05,
    }

    score_components = []
    for dimension, weight in weights.items():
        grade_val = result["grades"].get(dimension, "unknown")
        numeric = grade_map.get(grade_val, 0.5)
        score_components.append(numeric * weight)

    result["overall_score"] = round(sum(score_components), 3) if score_components else 0.5

    # Determine overall status
    if result["overall_score"] >= 0.8:
        result["status"] = "excellent"
    elif result["overall_score"] >= 0.6:
        result["status"] = "good"
    elif result["overall_score"] >= 0.4:
        result["status"] = "fair"
    else:
        result["status"] = "poor"

    # Generate recommendations
    recs = []
    for dimension, grade_val in result["grades"].items():
        if grade_val in ("poor", "fair", "no_improvement") and dimension in result["metrics"]:
            if dimension == "exposure":
                recs.append("Adjust exposure for more consistent brightness across shots")
            elif dimension == "white_balance":
                recs.append("Correct white balance for consistent colour temperature")
            elif dimension == "skin_tone":
                recs.append("Adjust skin tones for more natural appearance")
            elif dimension == "highlights":
                recs.append("Reduce highlight clipping to preserve detail")
            elif dimension == "shadows":
                recs.append("Lift shadows to recover crushed detail")
            elif dimension == "saturation":
                recs.append("Adjust saturation for more consistent colour intensity")
            elif dimension == "shot_matching":
                recs.append("Improve shot matching for better project consistency")
            elif dimension == "temporal":
                recs.append("Reduce temporal colour variations and flicker")
            elif dimension == "hdr_sdr":
                recs.append("Verify HDR/SDR output range integrity")

    result["recommendations"] = recs if recs else ["Colour grading quality is within acceptable parameters"]

    log.info("Colour QC: score=%.3f, status=%s", result["overall_score"], result["status"])
    return result