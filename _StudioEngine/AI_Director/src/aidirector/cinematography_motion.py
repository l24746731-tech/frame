"""Motion continuity between consecutive shots for cinematography.

Evaluates and ensures temporal consistency of motion across shot boundaries,
preventing jarring transitions and maintaining visual coherence.
"""

from __future__ import annotations

import logging
from typing import Any, Dict, List, Optional, Tuple

import numpy as np

log = logging.getLogger("cinematography.motion")


# ---------------------------------------------------------------------------
# - Inter-shot motion continuity analysis
# ---------------------------------------------------------------------------

def analyze_shot_continuity(
    prev_frame: Any,
    next_frame: Any,
    prev_metadata: Optional[Dict[str, Any]] = None,
    next_metadata: Optional[Dict[str, Any]] = None,
) -> Dict[str, Any]:
    """Analyze motion continuity between two consecutive frames/shots.

    Evaluates optical flow consistency, speed matching, and direction
    coherence to determine if the transition between shots is smooth.

    Args:
        prev_frame: Previous frame (numpy array HxWx3)
        next_frame: Next frame (numpy array HxWx3)
        prev_metadata: Optional metadata from previous shot (duration, move_type, etc.)
        next_metadata: Optional metadata from next shot

    Returns:
        Dict with continuity analysis and recommendations
    """
    import cv2

    # Convert to grayscale for optical flow
    prev_gray = cv2.cvtColor(np.array(prev_frame), cv2.COLOR_BGR2GRAY) if len(
        np.array(prev_frame).shape
    ) == 3 else cv2.cvtColor(np.array(prev_frame), cv2.COLOR_GRAY2GRAY)
    next_gray = cv2.cvtColor(np.array(next_frame), cv2.COLOR_BGR2GRAY) if len(
        np.array(next_frame).shape
    ) == 3 else cv2.cvtColor(np.array(next_frame), cv2.COLOR_GRAY2GRAY)

    # Compute dense optical flow
    flow = cv2.calcOpticalFlowFarneback(prev_gray, next_gray, None, 0.5, 3, 15, 3, 5, 1.2, 0)

    # Compute magnitude and angle
    magnitude, angle = cv2.cartToPolar(flow[..., 0], flow[..., 1])

    # Global motion statistics
    mag_mean = float(np.mean(magnitude)) if 'magnitude' in dir() else float(np.mean(magnitude))
    mag_std = float(np.std(magnitude)) if 'magnitude' in dir() else float(np.std(magnitude))
    angle_mean = float(np.mean(angle)) if 'angle' in dir() else 0.0
    angle_std = float(np.std(angle)) if 'angle' in dir() else 0.0

    # Direction coherence: check if flow direction is consistent
    # (all roughly the same direction = good continuity)
    direction_coherence = 1.0 - (angle_std / (3.14159 / 2))  # Normalize by 90 degrees
    direction_coherence = max(0.0, min(1.0, direction_coherence))

    # Speed consistency: check if motion magnitude is consistent
    # Low variance in magnitude = good continuity
    speed_consistency = 1.0 - min(1.0, mag_std / max(mag_mean, 0.001))

    # Overall continuity score
    continuity_score = (direction_coherence + speed_consistency) / 2

    # Detect discontinuities
    # Large outliers in magnitude or sudden direction changes
    outliers = np.sum(np.abs(magnitude - mag_mean) > 3 * mag_std)
    outlier_ratio = outliers / magnitude.size if magnitude.size > 0 else 0

    # Angle discontinuities: pixels where angle changes significantly
    # (beyond 90 degrees would be a reversal)
    angle_outliers = np.sum(np.abs(angle - angle_mean) > np.pi / 2)  # 90 degrees
    angle_outlier_ratio = angle_outliers / magnitude.size if magnitude.size > 0 else 0

    # Build issues list
    issues = []
    recommendations = []

    if continuity_score < 0.5:
        issues.append("Low continuity score - shot transition may be jarring")
        recommendations.append("Consider matching motion between shots or using a transition")

    if outlier_ratio > 0.1:
        issues.append("High outlier ratio in motion - inconsistent movement")
        recommendations.append("Stabilize motion or adjust camera speed between shots")

    if angle_outlier_ratio > 0.1:
        issues.append("Direction changes detected - may indicate camera cut without transition")
        recommendations.append("Use a wipe, fade, or other transition to mask the cut")

    if mag_mean > 10.0:
        issues.append("Very high motion magnitude - fast movement between shots")
        recommendations.append("Consider slowing camera movement or adding speed ramping")

    # Match speed if metadata available
    if prev_metadata and next_metadata:
        prev_duration = prev_metadata.get("duration", 1.0)
        next_duration = next_metadata.get("duration", 1.0)
        prev_speed = prev_metadata.get("camera_speed", 1.0)
        next_speed = next_metadata.get("camera_speed", 1.0)

        # Check if speeds are reasonably matched
        speed_ratio = next_speed / max(prev_speed, 0.01)
        if speed_ratio > 2.0 or speed_ratio < 0.5:
            issues.append(f"Speed mismatch: {prev_speed}x -> {next_speed}x (ratio: {speed_ratio:.2f})")
            recommendations.append("Ramp camera speed gradually between shots")

    # Continuity grade
    if continuity_score >= 0.8:
        grade = "A - Excellent continuity"
    elif continuity_score >= 0.6:
        grade = "B - Good continuity"
    elif continuity_score >= 0.4:
        grade = "C - Fair continuity"
    else:
        grade = "D - Poor continuity - re-edit recommended"

    result = {
        "continuity_score": round(continuity_score, 3),
        "grade": grade,
        "direction_coherence": round(direction_coherence, 3),
        "speed_consistency": round(speed_consistency, 3),
        "magnitude_mean": round(mag_mean, 3),
        "magnitude_std": round(mag_std, 3),
        "outlier_ratio": round(outlier_ratio, 3),
        "angle_outlier_ratio": round(angle_outlier_ratio, 3),
        "issues": issues,
        "recommendations": recommendations,
        "analysis_method": "optical_flow_farneback",
    }

    log.info(
        "Shot continuity: score=%.3f, grade=%s, dir_coherence=%.3f, speed_cons=%.3f",
        continuity_score, grade, direction_coherence, speed_consistency,
    )
    return result


# ---------------------------------------------------------------------------
# - Shot transition planning
# ---------------------------------------------------------------------------

def plan_shot_transition(
    prev_shot_metadata: Dict[str, Any],
    next_shot_metadata: Dict[str, Any],
    continuity_analysis: Dict[str, Any],
) -> Dict[str, Any]:
    """Plan an appropriate transition between two shots based on continuity.

    Args:
        prev_shot_metadata: Metadata of previous shot (duration, move_type, speed, etc.)
        next_shot_metadata: Metadata of next shot
        continuity_analysis: Result from analyze_shot_continuity

    Returns:
        Dict with recommended transition type and parameters
    """
    continuity_score = continuity_analysis.get("continuity_score", 1.0)
    issues = continuity_analysis.get("issues", [])
    grade = continuity_analysis.get("grade", "A")

    transition = {
        "transition_type": "cut",
        "transition_params": {},
        "reason": "Default cut transition",
    }

    # If continuity is good, use a simple cut
    if continuity_score >= 0.7 and not issues:
        transition = {
            "transition_type": "cut",
            "transition_params": {},
            "reason": "Good continuity allows direct cut",
        }
    # If there are direction changes, use a wipe
    elif any("direction" in i for i in issues):
        transition = {
            "transition_type": "wipe",
            "transition_params": {"direction": "right", "softness": 0.3},
            "reason": "Direction change detected - use wipe to mask"},
    # If speed mismatch, use dissolve with speed ramp
    elif any("speed" in i for i in issues):
        transition = {
            "transition_type": "dissolve",
            "transition_params": {"duration": 1.0, "speed_ramp": True},
            "reason": "Speed mismatch - dissolve with ramp masks the transition",
        }
    # Low continuity score - use fade
    elif continuity_score < 0.4:
        transition = {
            "transition_type": "fade",
            "transition_params": {"duration": 1.5, "style": "crossfade"},
            "reason": "Poor continuity - fade masks the transition",
        }
    # If there are angle outliers - use diagonal wipe
    elif any("angle" in i for i in issues):
        transition = {
            "transition_type": "diagonal_wipe",
            "transition_params": {"direction": "down_right", "softness": 0.5},
            "reason": "Angle changes detected - diagonal wipe masks the cut",
        }

    # Add transition duration based on continuity
    if continuity_score >= 0.8:
        transition["transition_params"]["duration"] = 0.0  # Instant cut
    elif continuity_score >= 0.5:
        transition["transition_params"]["duration"] = 0.5
    elif continuity_score >= 0.2:
        transition["transition_params"]["duration"] = 1.0
    else:
        transition["transition_params"]["duration"] = 2.0

    return transition


# ---------------------------------------------------------------------------
# - Motion continuity pipeline
# ---------------------------------------------------------------------------

def analyze_shot_sequence(
    frames: List[Any],
    shot_boundaries: Optional[List[int]] = None,
    fps: float = 30.0,
) -> Dict[str, Any]:
    """Analyze motion continuity across an entire shot sequence.

    Args:
        frames: List of all frames in the sequence
        shot_boundaries: Frame indices where shots change (None = detect automatically)
        fps: Frames per second

    Returns:
        Dict with per-shot continuity analysis and overall sequence score
    """
    if len(frames) < 3:
        return {
            "status": "insufficient_frames",
            "sequence_score": 1.0,
            "per_shot_continuity": [],
        }

    # Default shot boundaries: detect every N frames based on motion change
    if shot_boundaries is None:
        # Simple detection: detect when motion magnitude changes significantly
        shot_boundaries = []
        # Compute motion magnitude for each frame pair
        prev_gray = cv2.cvtColor(np.array(frames[0]), cv2.COLOR_BGR2GRAY) if len(
            np.array(frames[0]).shape
        ) == 3 else cv2.cvtColor(np.array(frames[0]), cv2.COLOR_GRAY2GRAY)

        for i in range(1, len(frames)):
            curr_gray = cv2.cvtColor(np.array(frames[i]), cv2.COLOR_BGR2GRAY) if len(
                np.array(frames[i]).shape
            ) == 3 else cv2.cvtColor(np.array(frames[i]), cv2.COLOR_GRAY2GRAY)

            flow = cv2.calcOpticalFlowFarneback(prev_gray, curr_gray, None, 0.5, 3, 15, 3, 5, 1.2, 0)
            mag, _ = cv2.cartToPolar(flow[..., 0], flow[..., 1])
            mag_mean = float(np.mean(mag))

            # If motion magnitude changes significantly, mark as shot boundary
            if i > 1 and mag_mean > 5.0:  # Threshold for "significant motion"
                # Check if this should be a shot boundary
                # (simplified: mark every few high-magnitude frames)
                if i % 10 == 0:
                    shot_boundaries.append(i)

            prev_gray = curr_gray

    # If still no boundaries detected, use evenly spaced ones
    if not shot_boundaries:
        n_shots = max(1, len(frames) // (fps * 5))  # ~5-second shots
        shot_boundaries = [int(i * len(frames) / n_shots) for i in range(1, n_shots)]

    # Ensure boundaries are within range and sorted
    shot_boundaries = sorted(set([b for b in shot_boundaries if 0 < b < len(frames)]))
    if not shot_boundaries:
        shot_boundaries = [len(frames) // 2]  # Single shot

    # Analyze continuity between each pair of consecutive shots
    per_shot_continuity = []
    for i in range(len(shot_boundaries) - 1):
        start_idx = shot_boundaries[i]
        end_idx = shot_boundaries[i + 1]

        # Get the last frame of previous shot and first frame of next shot
        prev_frame = frames[max(0, start_idx - 1)]  # Last frame before boundary
        next_frame = frames[min(len(frames) - 1, end_idx)]  # First frame after boundary

        continuity = analyze_shot_continuity(prev_frame, next_frame)
        continuity["shot_boundary_index"] = i
        continuity["shot_from"] = start_idx
        continuity["shot_to"] = end_idx
        per_shot_continuity.append(continuity)

    # Compute overall sequence score
    if per_shot_continuity:
        overall_score = float(np.mean([c.get("continuity_score", 1.0) for c in per_shot_continuity]))
    else:
        overall_score = 1.0

    # Count good vs poor continuity
    poor_count = sum(1 for c in per_shot_continuity if c.get("continuity_score", 1.0) < 0.5)

    result = {
        "status": "completed",
        "sequence_score": round(overall_score, 3),
        "total_shots": len(shot_boundaries),
        "poor_continuity_shots": poor_count,
        "per_shot_continuity": per_shot_continuity,
        "shot_boundaries": shot_boundaries,
        "recommendations": [],
    }

    # Add overall recommendations
    if overall_score < 0.5:
        result["recommendations"].append(
            "Overall continuity is poor - consider re-editing with proper transitions"
        )
    if poor_count > len(per_shot_continuity) * 0.5:
        result["recommendations"].append(
            "More than half the shots have poor continuity - re-evaluate editing approach"
        )
    if not result["recommendations"]:
        result["recommendations"].append("Shot sequence has acceptable continuity")

    log.info(
        "Shot sequence analysis: score=%.3f, shots=%d, poor=%d/%d",
        overall_score, len(shot_boundaries), poor_count, len(per_shot_continuity),
    )
    return result


# ---------------------------------------------------------------------------
# - Export utilities
# ---------------------------------------------------------------------------

def get_motion_continuity_recommendations(
    content_type: str = "general",
    shot_count: int = 5,
) -> Dict[str, Any]:
    """Get motion continuity recommendations based on content type and shot count.

    Args:
        content_type: Type of content ("person", "landscape", "action", "dialogue")
        shot_count: Number of shots in the sequence

    Returns:
        Dict with recommended continuity parameters
    """
    recommendations = {
        "content_type": content_type,
        "shot_count": shot_count,
        "target_continuity_score": 0.8,
        "recommended_transition_types": ["cut", "dissolve", "fade"],
    }

    if content_type == "person":
        recommendations.update({
            "target_continuity_score": 0.85,
            "recommended_transition_types": ["cut", "dissolve"],
            "speed_matching_tolerance": 0.2,  # 20% tolerance for speed matching
        })

    elif content_type == "action":
        recommendations.update({
            "target_continuity_score": 0.7,
            "recommended_transition_types": ["wipe", "dissolve"],
            "speed_matching_tolerance": 0.3,
        })

    elif content_type == "dialogue":
        recommendations.update({
            "target_continuity_score": 0.9,
            "recommended_transition_types": ["cut", "fade"],
            "speed_matching_tolerance": 0.1,
        })

    # Adjust based on shot count
    if shot_count > 10:
        recommendations["note"] = "Many shots - pay extra attention to transition consistency"
    elif shot_count <= 3:
        recommendations["note"] = "Few shots - continuity less critical but still important"

    return recommendations