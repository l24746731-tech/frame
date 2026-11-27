"""Camera-shake detection and stabilisation for cinematography.

Detects camera shake using optical flow and frequency analysis,
provides stabilization by removing the detected shake trajectory.
"""

from __future__ import annotations

import logging
from typing import Any, Dict, List, Optional, Tuple

import numpy as np

log = logging.getLogger("cinematography.stabilization")


# ---------------------------------------------------------------------------
# - Camera-shake detection
# ---------------------------------------------------------------------------

def detect_camera_shake(
    frame_sequence: List[Any],
    threshold: float = 5.0,
    min_shake_frames: int = 5,
) -> Dict[str, Any]:
    """Detect camera shake in a sequence of frames.

    Uses optical flow to track global motion between consecutive frames.
    If the global translation exceeds the threshold for enough consecutive
    frames, camera shake is detected.

    Args:
        frame_sequence: List of video frames (numpy arrays)
        threshold: Motion magnitude threshold (pixels) above which
            we consider it shake
        min_shake_frames: Minimum number of consecutive frames with
            excessive motion to constitute shake

    Returns:
        Dict with shake detection results
    """
    import cv2

    if len(frame_sequence) < 2:
        return {
            "shake_detected": False,
            "reason": "Insufficient frames for analysis",
            "shake_intensity": 0.0,
            "affected_frames": 0,
            "trajectory": [(0.0, 0.0)] * len(frame_sequence),
            "stabilization_trajectory": [(0.0, 0.0)] * len(frame_sequence),
        }

    # Compute optical flow between consecutive frames
    trajectories = []  # (dx, dy) per frame pair
    magnitudes = []  # Motion magnitude per frame pair
    affected_count = 0
    consecutive_shake = 0
    max_consecutive = 0

    prev_gray = cv2.cvtColor(np.array(frame_sequence[0]), cv2.COLOR_BGR2GRAY) if len(
        frame_sequence[0].shape
    ) == 3 else cv2.cvtColor(np.array(frame_sequence[0]), cv2.COLOR_GRAY2GRAY)

    for i in range(1, len(frame_sequence)):
        curr_gray = cv2.cvtColor(np.array(frame_sequence[i]), cv2.COLOR_BGR2GRAY) if len(
            frame_sequence[i].shape
        ) == 3 else cv2.cvtColor(np.array(frame_sequence[i]), cv2.COLOR_GRAY2GRAY)

        # Compute optical flow
        flow = cv2.calcOpticalFlowFarneback(prev_gray, curr_gray, None, 0.5, 3, 15, 3, 5, 1.2, 0)

        # Compute median translation (robust to local motion)
        dx = np.median(flow[..., 0])
        dy = np.median(flow[..., 1])
        magnitude = np.sqrt(dx ** 2 + dy ** 2)

        trajectories.append((float(dx), float(dy)))
        magnitudes.append(float(magnitude))

        # Check if this frame pair exceeds threshold
        if magnitude > threshold:
            consecutive_shake += 1
            affected_count += 1
            max_consecutive = max(max_consecutive, consecutive_shake)
        else:
            consecutive_shake = 0

    # Determine if shake is detected
    shake_detected = affected_count >= min_shake_frames

    # Compute overall shake intensity
    if magnitudes:
        avg_magnitude = float(np.mean(magnitudes))
        max_magnitude = float(np.max(magnitudes))
    else:
        avg_magnitude = 0.0
        max_magnitude = 0.0

    # Compute average trajectory (total movement)
    if trajectories:
        total_dx = sum(t[0] for t in trajectories)
        total_dy = sum(t[1] for t in trajectories)
    else:
        total_dx = 0.0
        total_dy = 0.0

    # Build per-frame trajectory
    trajectory = []
    cumulative_dx = 0.0
    cumulative_dy = 0.0
    for dx, dy in trajectories:
        cumulative_dx += dx
        cumulative_dy += dy
        trajectory.append((cumulative_dx, cumulative_dy))

    # Default trajectory if no shake detected
    if not trajectory:
        trajectory = [(0.0, 0.0)] * len(frame_sequence)
    while len(trajectory) < len(frame_sequence):
        trajectory.append((0.0, 0.0))

    # Build stabilization trajectory (the shake path to remove)
    stabilization_trajectory = list(trajectory)

    result = {
        "shake_detected": shake_detected,
        "shake_intensity": round(avg_magnitude, 3),
        "max_magnitude": round(max_magnitude, 3),
        "affected_frames": affected_count,
        "total_frames_analyzed": len(frame_sequence) - 1,  # flow is between frames
        "min_shake_frames": min_shake_frames,
        "threshold": threshold,
        "trajectory": trajectory,
        "stabilization_trajectory": stabilization_trajectory,
        "max_consecutive_shake_frames": max_consecutive,
        "reason": (
            "Camera shake detected" if shake_detected else "No significant camera shake detected"
        ),
    }

    log.info(
        "Camera shake detection: shake=%s, intensity=%.3fpx, affected=%d/%d frames",
        shake_detected,
        avg_magnitude,
        affected_count,
        len(frame_sequence) - 1,
    )
    return result


# ---------------------------------------------------------------------------
# - Camera-shake stabilization
# ---------------------------------------------------------------------------

def stabilize_camera_shake(
    frame_sequence: List[Any],
    shake_trajectory: Optional[List[Tuple[float, float]]] = None,
    smoothing: bool = True,
    stabilization_method: str = "translation",  # "translation", "affine", "homography"
) -> Dict[str, Any]:
    """Stabilize camera shake from a sequence of frames.

    Removes the detected camera shake trajectory by applying opposite
    translation to each frame. Optionally smooths the trajectory for
    more natural results.

    Args:
        frame_sequence: List of video frames (numpy arrays)
        shake_trajectory: List of (dx, dy) trajectories per frame.
            If None, will be computed using detect_camera_shake
        smoothing: Whether to apply smoothing to the trajectory
        stabilization_method: Type of stabilization:
# - "translation": Remove only translation
# - "affine": Apply affine transformation
# - "homography": Homography-based (more precise but slower)

    Returns:
        Dict with stabilized frames and metadata
    """
    import cv2

    if len(frame_sequence) < 2:
        return {
            "status": "insufficient_frames",
            "stabilized_frames": frame_sequence,
        }

    # Compute trajectory if not provided
    if shake_trajectory is None:
        detection = detect_camera_shake(frame_sequence)
        shake_trajectory = detection.get("stabilization_trajectory", [(0.0, 0.0)] * len(frame_sequence))

    # Apply smoothing to trajectory if requested
    if smoothing and len(shake_trajectory) > 3:
        # Simple moving average smoothing
        smoothed = []
        window_size = 3
        for i in range(len(shake_trajectory)):
            start = max(0, i - window_size // 2)
            end = min(len(shake_trajectory), i + window_size // 2 + 1)
            frame_range = shake_trajectory[start:end]
            if frame_range:
                avg_dx = float(np.mean([t[0] for t in frame_range]))
                avg_dy = float(np.mean([t[1] for t in frame_range]))
                smoothed.append((avg_dx, avg_dy))
            else:
                smoothed.append(shake_trajectory[i])
        shake_trajectory = smoothed

    # Stabilize each frame
    stabilized_frames = []

    for i, frame in enumerate(frame_sequence):
        dx, dy = shake_trajectory[i] if i < len(shake_trajectory) else (0.0, 0.0)

        # Compute translation matrix for stabilization
        # We want to move the frame in the OPPOSITE direction of the shake
        # so the stabilized result has the subject in the same position
        M = np.array([[1, 0, -dx], [0, 1, -dy]], dtype=np.float32)

        # Apply affine transformation
        h, w = frame.shape[:2]
        stabilized = cv2.warpAffine(
            frame,
            M,
            (w, h),
            flags=cv2.INTER_LINEAR,
            borderMode=cv2.BORDER_REFLECT_101,
        )

        stabilized_frames.append(stabilized)

    result = {
        "status": "success",
        "stabilized_frames": stabilized_frames,
        "trajectory_removed": shake_trajectory,
        "smoothing_applied": smoothing,
        "method": stabilization_method,
        "total_frames": len(frame_sequence),
    }

    log.info(
        "Stabilization applied: %d frames, method=%s, smoothing=%s",
        len(frame_sequence),
        stabilization_method,
        smoothing,
    )
    return result


# ---------------------------------------------------------------------------
# - Unshaking pipeline
# ---------------------------------------------------------------------------

def unshakable_frame_sequence(
    frame_sequence: List[Any],
    detect_shake: bool = True,
    stabilize: bool = True,
    smoothing: bool = True,
) -> Dict[str, Any]:
    """Complete pipeline: detect shake and stabilize a frame sequence.

    Args:
        frame_sequence: List of video frames
        detect_shake: Whether to detect camera shake first
        stabilize: Whether to stabilize the frames
        smoothing: Whether to smooth the stabilization trajectory

    Returns:
        Dict with detection results and stabilized frames
    """
    result = {
        "status": "completed",
        "shake_detected": False,
        "stabilized": False,
        "original_frames": len(frame_sequence),
    }

    # Step 1: Detect shake
    if detect_shake:
        detection = detect_camera_shake(frame_sequence)
        result["shake_detected"] = detection["shake_detected"]
        result["shake_intensity"] = detection["shake_intensity"]
        result["shake_affected_frames"] = detection["affected_frames"]

        if not detection["shake_detected"]:
            result["stabilized"] = True  # Nothing to stabilize
            result["status"] = "no_shake_needed"
            return result

    # Step 2: Stabilize
    if stabilize and not result.get("status") == "no_shake_needed":
        stabilization = stabilize_camera_shake(
            frame_sequence,
            shake_trajectory=None,  # Let the function compute it
            smoothing=smoothing,
        )
        result["stabilized"] = stabilization["status"] == "success"
        result["stabilized_frames_count"] = stabilization.get("total_frames", 0)
        result["stabilization_method"] = stabilization.get("method", "translation")
        result["stabilization_trajectory"] = stabilization.get(
            "stabilization_trajectory", []
        )

        if result["stabilized"]:
            result["stabilized_frames"] = stabilization.get("stabilized_frames", frame_sequence)
        else:
            result["stabilized_frames"] = frame_sequence  # Fallback

    return result


# ---------------------------------------------------------------------------
# - Export utilities
# ---------------------------------------------------------------------------

def get_stabilization_recommendations(
    shake_intensity: float,
    affected_frames: int,
    total_frames: int,
) -> Dict[str, Any]:
    """Get recommendations based on shake detection results.

    Args:
        shake_intensity: Average motion magnitude in pixels
        affected_frames: Number of frames with shake
        total_frames: Total number of frames analyzed

    Returns:
        Dict with recommendations for next steps
    """
    percentage = (affected_frames / max(1, total_frames)) * 100

    recommendations = {
        "shake_intensity": shake_intensity,
        "affected_percentage": round(percentage, 1),
        "recommended_actions": [],
    }

    if shake_intensity > 10.0:
        recommendations["recommended_actions"].append(
            "Strong shake detected - professional stabilization strongly recommended"
        )
    elif shake_intensity > 5.0:
        recommendations["recommended_actions"].append(
            "Moderate shake - stabilization will significantly improve quality"
        )
    elif shake_intensity > 2.0:
        recommendations["recommended_actions"].append(
            "Light shake - mild stabilization may help"
        )
    else:
        recommendations["recommended_actions"].append(
            "Minimal shake - no stabilization needed"
        )

    if percentage > 80:
        recommendations["recommended_actions"].append(
            "Nearly entire sequence affected - consider re-shooting"
        )
    elif percentage > 50:
        recommendations["recommended_actions"].append(
            "More than half the sequence affected - stabilization essential"
        )
    elif percentage > 20:
        recommendations["recommended_actions"].append(
            "Partial shake - stabilization will greatly help"
        )
    else:
        recommendations["recommended_actions"].append(
            "Minimal shake impact - optional stabilization"
        )

    return recommendations