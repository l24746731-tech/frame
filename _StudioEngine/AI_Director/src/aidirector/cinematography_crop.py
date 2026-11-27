"""Subject-aware cropping and tracking for cinematography.

Provides intelligent cropping that follows and preserves the main subject
across aspect-ratio changes and frame sequences.
"""

from __future__ import annotations

import logging
from typing import Any, Dict, List, Optional, Tuple

import cv2

from .cinematography_aspect import RATIO_16x9

log = logging.getLogger("cinematography.crop")


# ---------------------------------------------------------------------------
# - Face and subject detection helpers
# ---------------------------------------------------------------------------

def detect_subject_landmarks(
    image: Any,
    use_mediapipe: bool = True,
) -> Dict[str, Any]:
    """Detect subject landmarks for cropping and tracking.

    Uses OpenCV DNN or MediaPipe for subject/face detection.

    Args:
        image: Input image frame
        use_mediapipe: Whether to use MediaPipe (if available)

    Returns:
        Dict with detected landmarks and bounding box
    """
    height, width = image.shape[:2]

    # Try Haar cascades when this OpenCV build includes the objdetect module.
    # Some bundled/headless builds omit CascadeClassifier; fall back safely.
    gray = cv2.cvtColor(image, cv2.COLOR_BGR2GRAY) if len(image.shape) == 3 else image
    faces = ()
    if hasattr(cv2, "CascadeClassifier") and hasattr(cv2, "data"):
        try:
            face_cascade_path = cv2.data.haarcascades + "haarcascade_frontalface_default.xml"
            face_cascade = cv2.CascadeClassifier(face_cascade_path)
            if not face_cascade.empty():
                faces = face_cascade.detectMultiScale(
                    gray, scaleFactor=1.1, minNeighbors=5, minSize=(30, 30)
                )
        except Exception as exc:
            log.warning("Haar face detection unavailable; using centre fallback: %s", exc)

    if len(faces) > 0:
        # Take the largest face
        largest_face = max(faces, key=lambda f: f[2] * f[3])
        x, y, w, h = largest_face

        # Return normalized bounding box and center
        normalized = {
            "x1": x / width,
            "y1": y / height,
            "x2": (x + w) / width,
            "y2": (y + h) / height,
            "center_x": (x + w / 2) / width,
            "center_y": (y + h / 2) / height,
            "width_ratio": w / width,
            "height_ratio": h / height,
        }

        # Also compute facial keypoints roughly at center
        normalized["keypoints"] = {
            "nose": (normalized["center_x"], normalized["center_y"]),
            "forehead": (normalized["center_x"], normalized["y1"]),
            "chin": (normalized["center_x"], normalized["y2"]),
        }

        log.info(
            "Detected subject: %.1f%% of frame, center=(%.2f, %.2f)",
            (w * h / max(1, width * height)) * 100.0,
            normalized["center_x"],
            normalized["center_y"],
        )
        return normalized

    # No face detected - return image-level info
    log.info("No face detected in frame %dx%d", width, height)
    return {
        "x1": 0.5,  # Default center
        "y1": 0.5,
        "x2": 0.5,
        "y2": 0.5,
        "center_x": 0.5,
        "center_y": 0.5,
        "width_ratio": 0.0,
        "height_ratio": 0.0,
        "note": "no_subject_detected",
    }


def detect_motion_region(
    prev_gray: Any,
    next_gray: Any,
    threshold: int = 25,
) -> Optional[Tuple[int, int, int, int]]:
    """Detect motion region between two consecutive frames.

    Uses absolute difference and thresholding.

    Args:
        prev_gray: Previous frame grayscale
        next_gray: Next frame grayscale
        threshold: Motion detection threshold

    Returns:
        Bounding box (x, y, w, h) of motion region, or None if no significant motion
    """
    # Compute absolute difference
    diff = cv2.absdiff(prev_gray, next_gray)

    # Threshold
    _, thresh = cv2.threshold(diff, threshold, 255, cv2.THRESH_BINARY)

    # Dilate to fill in holes
    dilated = cv2.dilate(thresh, None, iterations=2)

    # Find contours
    contours, _ = cv2.findContours(dilated, cv2.RETR_EXTERNAL, cv2.CHAIN_APPROX_SIMPLE)

    if not contours:
        return None

    # Find largest contour
    largest_contour = max(contours, key=cv2.contourArea)

    # Get bounding box
    x, y, w, h = cv2.boundingRect(largest_contour)

    # Filter out tiny motions
    min_area = prev_gray.shape[0] * prev_gray.shape[1] * 0.01  # 1% of frame
    if w * h < min_area:
        return None

    return (x, y, w, h)


# ---------------------------------------------------------------------------
# - Subject-aware crop box
# ---------------------------------------------------------------------------

def compute_subject_crop_box(
    image_width: int,
    image_height: int,
    subject_center: Tuple[float, float],
    subject_size: Tuple[float, float],
    target_ratio: Tuple[int, int],
    padding: float = 0.1,
    motion_vector: Optional[Tuple[float, float]] = None,
) -> Tuple[int, int, int, int]:
    """Compute the crop box for subject-aware aspect-ratio conversion.

    Args:
        image_width: Original image width
        image_height: Original image height
        subject_center: Normalized (x, y) center of subject (0-1)
        subject_size: Normalized (width, height) of subject (0-1)
        target_ratio: Target (width, height) aspect ratio
        padding: Extra padding around subject as fraction (0.1 = 10%)
        motion_vector: Optional (dx, dy) motion since previous frame

    Returns:
        (x1, y1, x2, y2) pixel coordinates of crop box
    """
    sx, sy = subject_center  # Normalized subject center
    sw, sh = subject_size    # Normalized subject size

    # Compute desired crop area based on subject size + padding
    # We want the subject to occupy most of the new frame
    # First, compute what portion of the original we need to keep

    # Target aspect
    tw, th = target_ratio
    target_aspect = tw / th if th != 0 else 1.0
    source_aspect = image_width / image_height if image_height != 0 else 1.0

    # Determine crop dimensions based on aspect ratio match
    if target_aspect > source_aspect:
        # Target is wider than source - crop height
        # Keep full width, adjust height based on subject
        crop_width = image_width
        # Subject height in pixels
        subject_px_h = int(image_height * sh)
        # Desired height with padding
        desired_h = int(subject_px_h / (1 - 2 * padding))
        desired_h = min(desired_h, image_height)
        crop_height = desired_h
    else:
        # Target is taller than source - crop width
        crop_height = image_height
        subject_px_w = int(image_width * sw)
        desired_w = int(subject_px_w / (1 - 2 * padding))
        desired_w = min(desired_w, image_width)
        crop_width = desired_w

    # Compute subject position in pixels
    subject_px_x = int(sx * image_width)
    subject_px_y = int(sy * image_height)

    # Compute crop box center aligned with subject
    crop_x_center = subject_px_x
    crop_y_center = subject_px_y

    # Compute crop box top-left
    half_w = crop_width // 2
    half_h = crop_height // 2

    x1 = crop_x_center - half_w
    y1 = crop_y_center - half_h
    x2 = x1 + crop_width
    y2 = y1 + crop_height

    # Clamp to image bounds
    x1 = max(0, min(x1, image_width - crop_width))
    y1 = max(0, min(y1, image_height - crop_height))
    x2 = x1 + crop_width
    y2 = y1 + crop_height

    # Apply motion vector if provided (for tracking)
    if motion_vector is not None:
        dx, dy = motion_vector
        x1 = int(x1 + dx * crop_width)
        y1 = int(y1 + dy * crop_height)
        # Re-clamp
        x1 = max(0, min(x1, image_width - crop_width))
        y1 = max(0, min(y1, image_height - crop_height))
        x2 = x1 + crop_width
        y2 = y1 + crop_height

    return (x1, y1, x2, y2)


# ---------------------------------------------------------------------------
# - Subject-aware cropping function
# ---------------------------------------------------------------------------

def subject_aware_crop(
    image: Any,
    subject_center: Optional[Tuple[float, float]] = None,
    subject_size: Optional[Tuple[float, float]] = None,
    target_ratio: Tuple[int, int] = RATIO_16x9,
    mode: str = "convert",
    padding: float = 0.1,
) -> Dict[str, Any]:
    """Perform subject-aware crop/resize for aspect-ratio conversion.

    If subject position/size not provided, detects subject automatically.

    Args:
        image: Input image (numpy array)
        subject_center: Normalized (x, y) subject center. If None, auto-detect
        subject_size: Normalized (width, height) of subject. If None, auto-detect
        target_ratio: Target aspect ratio (width, height) normalized units
        mode: "crop" or "convert" (convert includes resize)
        padding: Extra padding around subject as fraction

    Returns:
        Dict with cropped/resized image and crop metadata
    """
    import numpy as np

    height, width = image.shape[:2] if len(image.shape) >= 3 else (image.shape[0], image.shape[1])

    # Auto-detect subject if not provided
    if subject_center is None or subject_size is None:
        detection = detect_subject_landmarks(image)
        if detection.get("note") != "no_subject_detected":
            subject_center = (detection["center_x"], detection["center_y"])
            subject_size = (detection["width_ratio"], detection["height_ratio"])
        else:
            # No subject detected - use center of image
            subject_center = (0.5, 0.5)
            subject_size = (1.0, 1.0)
            log.warning("No subject detected, using center crop")

    # Compute crop box
    x1, y1, x2, y2 = compute_subject_crop_box(
        width, height, subject_center, subject_size, target_ratio, padding
    )

    # Extract the crop region
    crop = image[y1:y2, x1:x2]

    # Resize if mode is "convert"
    if mode == "convert":
        tw, th = target_ratio
        # Compute target dimensions
        target_w = int(width * target_ratio[0] / (target_ratio[0] + target_ratio[1]) * target_ratio[1] / target_ratio[0])
        target_h = int(height * target_ratio[1] / (target_ratio[0] + target_ratio[1]) * target_ratio[0] / target_ratio[1])
        # Actually compute properly
        target_aspect = target_ratio[0] / target_ratio[1]
        source_aspect = width / height

        if target_aspect > source_aspect:
            # Target wider - fit by width
            new_w = width
            new_h = int(width / target_aspect)
        else:
            # Target taller - fit by height
            new_h = height
            new_w = int(height * target_aspect)

        resized = cv2.resize(crop, (new_w, new_h), interpolation=cv2.INTER_LINEAR)
    else:
        resized = crop

    result = {
        "image": resized,
        "crop_box": (x1, y1, x2, y2),
        "subject_center": subject_center,
        "subject_size": subject_size,
        "target_ratio": f"{target_ratio[0]}:{target_ratio[1]}",
        "mode": mode,
        "status": "success",
    }

    log.info(
        "Subject-aware crop: %dx%dx%dx%d -> %sx%s",
        width, height, x2-x1, y2-y1,
        resized.shape[1], resized.shape[0]
    )
    return result


# ---------------------------------------------------------------------------
# - Multi-frame subject tracking
# ---------------------------------------------------------------------------

def track_subject_across_frames(
    frames: List[Any],
    subject_detection_interval: int = 5,
) -> Dict[str, Any]:
    """Track the main subject across consecutive frames.

    Uses motion detection and periodical re-detection to maintain
    subject tracking through a video sequence.

    Args:
        frames: List of video frames (numpy arrays)
        subject_detection_interval: Detect subject every N frames

    Returns:
        Dict with tracking data per frame
    """
    if len(frames) < 2:
        return {"frames": [], "status": "insufficient_frames"}

    frame_height, frame_width = frames[0].shape[:2]
    if frame_height <= 0 or frame_width <= 0:
        raise ValueError("Frames must have non-zero dimensions.")
    if any(frame.shape[:2] != (frame_height, frame_width) for frame in frames):
        raise ValueError("All frames in a tracking sequence must have the same dimensions.")
    subject_detection_interval = max(1, int(subject_detection_interval))

    tracking_data = []
    prev_gray = cv2.cvtColor(frames[0], cv2.COLOR_BGR2GRAY) if len(frames[0].shape) == 3 else frames[0]

    for i, frame in enumerate(frames):
        # Periodically re-detect subject
        if i % subject_detection_interval == 0 or i == len(frames) - 1:
            det = detect_subject_landmarks(frame)
            subject_center = (det["center_x"], det["center_y"])
            subject_size = (det["width_ratio"], det["height_ratio"])
        else:
            # Use motion to estimate subject position
            # (simple estimation - in production would use optical flow)
            if i > 0 and len(tracking_data) > 0:
                last = tracking_data[-1]
                subject_center = last.get("estimated_center", (0.5, 0.5))
                subject_size = last.get("estimated_size", (1.0, 1.0))
            else:
                subject_center = (0.5, 0.5)
                subject_size = (1.0, 1.0)

        # Compute motion vector from previous frame
        motion_vector = None
        if i > 0:
            curr_gray = cv2.cvtColor(frame, cv2.COLOR_BGR2GRAY) if len(frame.shape) == 3 else frame
            motion_region = detect_motion_region(prev_gray, curr_gray)
            if motion_region is not None:
                x, y, w, h = motion_region
                # Normalize motion vector relative to crop box
                motion_center_x = x + w / 2.0
                motion_center_y = y + h / 2.0
                motion_vector = (
                    (motion_center_x - frame_width / 2.0) / frame_width,
                    (motion_center_y - frame_height / 2.0) / frame_height,
                )

        # Update prev_gray
        prev_gray = cv2.cvtColor(frame, cv2.COLOR_BGR2GRAY) if len(frame.shape) == 3 else frame

        tracking_data.append({
            "frame_index": i,
            "subject_center": subject_center,
            "subject_size": subject_size,
            "motion_vector": motion_vector,
            "subject_detected": (i % subject_detection_interval == 0 or i == len(frames) - 1),
        })

    return {
        "frames": len(frames),
        "tracking_data": tracking_data,
        "status": "completed",
    }


# ---------------------------------------------------------------------------
# - Export utilities
# ---------------------------------------------------------------------------

def get_crop_recommendations(
    width: int,
    height: int,
    target_ratio: Tuple[int, int],
    content_type: str = "general",
) -> Dict[str, Any]:
    """Get intelligent crop recommendations based on content type.

    Args:
        width: Source width
        height: Source height
        target_ratio: Target aspect ratio
        content_type: Type of content ("person", "landscape", "group", "action")

    Returns:
        Dict with recommended subject position and crop parameters
    """
    src_aspect = width / height
    tgt_aspect = target_ratio[0] / target_ratio[1]

    recommendations = {
        "content_type": content_type,
        "source_ratio": f"{src_aspect:.2f}",
        "target_ratio": f"{tgt_aspect:.2f}",
        "subject_position": (0.5, 0.5),  # Default center
        "subject_size": (1.0, 1.0),      # Default full frame
        "crop_mode": "center",
        "padding": 0.1,
    }

    # Content-type-specific logic
    if content_type == "person":
        # People look good centered or slightly off-center (rule of thirds)
        recommendations["subject_position"] = (0.5, 0.6)  # Slightly above center
        recommendations["subject_size"] = (0.8, 1.2)  # Slightly larger than detected
        recommendations["crop_mode"] = "rule_of-thirds"
        recommendations["padding"] = 0.15

    elif content_type == "landscape":
        # Landscapes - center the horizon
        recommendations["subject_position"] = (0.5, 0.5)
        recommendations["subject_size"] = (1.0, 0.7)  # Width-heavy
        recommendations["crop_mode"] = "horizon-centered"
        recommendations["padding"] = 0.05

    elif content_type == "group":
        # Groups may need more space
        recommendations["subject_position"] = (0.5, 0.5)
        recommendations["subject_size"] = (1.2, 1.2)  # Larger than individual
        recommendations["crop_mode"] = "center-group"
        recommendations["padding"] = 0.2

    elif content_type == "action":
        # Action needs room for motion direction
        recommendations["subject_position"] = (0.5, 0.5)
        recommendations["subject_size"] = (0.9, 1.0)
        recommendations["crop_mode"] = "action-direction"
        recommendations["padding"] = 0.1

    return recommendations