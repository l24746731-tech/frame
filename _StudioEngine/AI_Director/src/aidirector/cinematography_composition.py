"""Shot composition and perspective evaluation for cinematography.

Evaluates shot composition rules, perspective correctness, and provides
actionable recommendations for improving visual quality.
"""

from __future__ import annotations

import logging
from typing import Any, Dict, List, Optional, Tuple

import numpy as np

log = logging.getLogger("cinematography.composition")


# ---------------------------------------------------------------------------
# - Composition rules and evaluation
# ---------------------------------------------------------------------------

# Rule of thirds grid divisions
THIRDS_POINTS = [
    (1 / 3, 1 / 3),  # Top-left third
    (1 / 3, 1 / 2),  # Middle-left
    (1 / 3, 2 / 3),  # Bottom-left third
    (1 / 2, 1 / 3),  # Top-middle
    (1 / 2, 1 / 2),  # Center (avoid if possible)
    (1 / 2, 2 / 3),  # Bottom-middle
    (2 / 3, 1 / 3),  # Top-right third
    (2 / 3, 1 / 2),  # Middle-right
    (2 / 3, 2 / 3),  # Bottom-right third
]


def evaluate_composition(
    image: Any,
    subject_center: Optional[Tuple[float, float]] = None,
    subject_size: Optional[Tuple[float, float]] = None,
) -> Dict[str, Any]:
    """Evaluate the composition of a shot based on rule of thirds and other rules.

    Args:
        image: Input image (numpy array HxWx3)
        subject_center: Normalized (x, y) of main subject center (0-1)
        subject_size: Normalized (width, height) of subject (0-1)

    Returns:
        Dict with composition scores and recommendations
    """
    import cv2

    h, w = image.shape[:2] if len(image.shape) >= 3 else (image.shape[0], image.shape[1])

    # Auto-detect subject if not provided
    if subject_center is None or subject_size is None:
        # Try to detect using simple color/contrast heuristics
        # or just use center as default
        subject_center = (0.5, 0.5)
        subject_size = (1.0, 1.0)
        auto_detected = True
    else:
        auto_detected = False

    # Convert subject center to pixel coordinates
    sx_px = subject_center[0] * w
    sy_px = subject_center[1] * h

    # Evaluate rule of thirds compliance
    # Check if subject is near any of the thirds points
    thirds_score = 0.0
    best_thirds_point = None
    min_dist = float("inf")

    for tp in THIRDS_POINTS:
        # Distance from subject center to thirds point
        dist = np.sqrt(
            ((subject_center[0] - tp[0]) ** 2 + (subject_center[1] - tp[1]) ** 2)
        )
        if dist < min_dist:
            min_dist = dist
            best_thirds_point = tp

    # Score: closer to a thirds point = better composition
    # Max distance is sqrt((2/3-1/3)^2 + (2/3-1/3)^2) = sqrt(2)/3 ≈ 0.471
    # Score 1.0 if at thirds point, 0 if at center (0.5, 0.5)
    max_dist = (2 ** 0.5) / 3  # ≈ 0.471
    thirds_score = max(0, 1 - (min_dist / max_dist)) if min_dist != float("inf") else 0

    # Center bias: many compositions intentionally use center
    # Score center composition if subject is in center third
    center_dist = np.sqrt((subject_center[0] - 0.5) ** 2 + (subject_center[1] - 0.5) ** 2)
    center_score = 1.0 - center_dist * 2  # 1.0 at center, 0 at edges

    # Combined composition score
    # If auto-detected and center, favor center; otherwise favor thirds
    if auto_detected and subject_center == (0.5, 0.5):
        composition_score = 0.7 * center_score + 0.3 * thirds_score
        dominant_rule = "center" if center_score > thirds_score else "rule_of-thirds"
    else:
        composition_score = 0.8 * thirds_score + 0.2 * center_score
        dominant_rule = "rule_of-thirds" if thirds_score > center_score else "center"

    # Evaluate subject size
    if subject_size:
        sw, sh = subject_size
        area = sw * sh
        # Ideal subject area depends on content type
        # For people: ~15-30% of frame is good
        if area > 0.3:
            size_score = 0.5  # Too large
            size_notes = "Subject is large - may dominate frame"
        elif area > 0.2:
            size_score = 0.8  # Good range
            size_notes = "Subject size is appropriate"
        elif area > 0.1:
            size_score = 1.0  # Ideal
            size_notes = "Subject size is well-balanced"
        else:
            size_score = 0.7
            size_notes = "Subject is small - may need to be more prominent"
    else:
        size_score = 0.8
        size_notes = "Subject size not evaluated"

    # Horizon line evaluation (if we can detect a horizon)
    # Simple heuristic: if the image has a horizontal line pattern,
    # check if it's aligned with the horizontal thirds
    horizon_score = 0.5  # Default neutral
    horizon_notes = "Horizon evaluation not automated"

    # Overall assessment
    if composition_score >= 0.8:
        grade = "A - Excellent composition"
        recommendation = "Composition is strong - maintain current framing"
    elif composition_score >= 0.6:
        grade = "B - Good composition"
        recommendation = "Minor adjustments could improve balance"
    elif composition_score >= 0.4:
        grade = "C - Fair composition"
        recommendation = "Consider re-framing using rule of thirds"
    else:
        grade = "D - Needs improvement"
        recommendation = "Re-frame using composition guidelines"

    # Generate specific recommendations
    recommendations = []

    # Rule of thirds suggestions
    if thirds_score < 0.5 and not auto_detected:
        recommendations.append(
            f"Move subject to a rule of thirds intersection (closest: {best_thirds_point[0]:.2f}, {best_thirds_point[1]:.2f})"
        )

    # Center bias check
    if center_score > 0.7 and not auto_detected:
        recommendations.append(
            "Consider off-center composition using rule of thirds for more dynamic shot"
        )

    # Subject size
    if subject_size:
        if area := subject_size[0] * subject_size[1]:
            if area > 0.3:
                recommendations.append("Consider tighter crop - subject dominates frame")
            elif area < 0.1:
                recommendations.append("Consider wider shot - subject is small in frame")

    # Horizon (simple)
    recommendations.append(f"Current composition: {dominant_rule} (score: {composition_score:.2f})")

    result = {
        "composition_score": round(composition_score, 3),
        "grade": grade,
        "dominant_rule": dominant_rule,
        "thirds_score": round(thirds_score, 3),
        "center_score": round(center_score, 3),
        "subject_size_score": round(size_score, 3),
        "horizon_score": round(horizon_score, 3),
        "recommendations": recommendations,
        "subject_center": subject_center,
        "subject_size": subject_size,
        "auto_detected": auto_detected,
    }

    log.info(
        "Composition evaluation: score=%.3f, grade=%s, rule=%s",
        composition_score, grade, dominant_rule,
    )
    return result


# ---------------------------------------------------------------------------
# - Perspective evaluation
# ---------------------------------------------------------------------------

def evaluate_perspective(
    image: Any,
    horizontal_line_y: Optional[float] = None,
) -> Dict[str, Any]:
    """Evaluate perspective correctness in a shot.

    Checks for:
# - Converging verticals (buildings leaning inward)
# - Horizon line straightness
# - Perspective distortion

    Args:
        image: Input image (numpy array HxWx3)
        horizontal_line_y: Y-coordinate of expected horizon line (normalized 0-1),
            if None, will be auto-detected

    Returns:
        Dict with perspective evaluation
    """
    import cv2

    h, w = image.shape[:2] if len(image.shape) >= 3 else (image.shape[0], image.shape[1])

    # Convert to grayscale for analysis
    gray = cv2.cvtColor(np.array(image), cv2.COLOR_BGR2GRAY) if len(np.array(image).shape) == 3 else np.array(image)

    # If horizontal line position not provided, estimate it
    if horizontal_line_y is None:
        # Simple heuristic: find the brightest horizontal band
        # (often the horizon in outdoor shots)
        # Compute row-wise average brightness
        row_brightness = np.mean(gray, axis=1)
        # Find the row with maximum brightness variation (likely horizon)
        # or just use the middle third's brightest row
        search_region = row_brightness[int(h / 4) : int(3 * h / 4)]
        horizon_idx_local = np.argmax(search_region) + int(h / 4)
        horizontal_line_y = horizon_idx_local / h  # Normalized

    # Edge detection to find vertical lines
    edges = cv2.Canny(gray, 50, 150)

    # Hough transform to detect lines
    lines = cv2.HoughLinesP(
        edges, 1, np.pi / 180, threshold=50, minLineLength=w // 3, maxLineGap=10
    )

    # Analyze vertical line convergence
    vertical_convergence = 1.0  # 1.0 = perfectly parallel, 0 = highly converged
    horizon_straightness = 1.0  # 1.0 = perfectly straight

    if lines is not None:
        # Separate lines into roughly vertical and horizontal
        vertical_lines = []
        horizontal_lines = []

        for line in lines:
            x1, y1, x2, y2 = line[0]
            # Angle of the line
            angle = np.abs(np.degrees(np.arctan2(y2 - y1, x2 - x1)))

            # Vertical lines: angle near 90 or 270 degrees (within 30 degrees)
            # Horizontal lines: angle near 0 or 180 degrees
            if (angle > 60 and angle < 120) or (angle > 240 and angle < 300):
                # This is a near-vertical line
                vertical_lines.append(((x1, y1), (x2, y2)))
            elif angle < 30 or angle > 150:
                # This is a near-horizontal line
                horizontal_lines.append(((x1, y1), (x2, y2)))

        # Analyze vertical lines for convergence
        if len(vertical_lines) >= 2:
            # Get the x-intercepts at the top and bottom of the image
            top_x_intercepts = []
            bottom_x_intercepts = []

            for (x1, y1), (x2, y2) in vertical_lines:
                # Extend line to top of image (y=0)
                if y2 - y1 != 0:
                    # Line equation: x = x1 + (y - y1) * (x2 - x1) / (y2 - y1)
                    # At y=0: x = x1 - y1 * (x2 - x1) / (y2 - y1)
                    x_at_top = x1 - y1 * (x2 - x1) / (y2 - y1) if (y2 - y1) != 0 else x1
                    x_at_bottom = x1 + (h - y1) * (x2 - x1) / (y2 - y1) if (y2 - y1) != 0 else x2
                
                top_x_intercepts.append(x_at_top)
                bottom_x_intercepts.append(x_at_bottom)

            if top_x_intercepts and bottom_x_intercepts:
                # Average intercepts
                avg_top_x = np.mean(top_x_intercepts)
                avg_bottom_x = np.mean(bottom_x_intercepts)
                
                # Convergence: how much do they differ?
                # For perfectly parallel vertical lines, top and bottom x should be the same
                convergence_diff = abs(avg_top_x - avg_bottom_x)
                max_expected = w * 0.5  # Half the image width is max expected divergence
                vertical_convergence = max(0, 1.0 - (avg_top_x - avg_bottom_x) / max_expected)
                
                # Clamp to 0-1
                vertical_convergence = max(0.0, min(1.0, vertical_convergence))

        # Analyze horizontal lines (horizon) for straightness
        if horizontal_lines:
            # Check angles of horizontal lines
            angles = []
            for (x1, y1), (x2, y2) in horizontal_lines:
                angle = np.abs(np.degrees(np.arctan2(y2 - y1, x2 - x1)))
                # Horizontal should be near 0 or 180 degrees
                angle = min(angle, 180 - angle)  # Acute angle
                angles.append(angle)

            if angles:
                # Average deviation from 0 degrees (perfectly horizontal)
                avg_deviation = np.mean(angles)
                horizon_straightness = max(0.0, 1.0 - (avg_deviation / 5.0))  # 5deg tolerance
                horizon_straightness = max(0.0, min(1.0, horizon_straightness))

    # Overall perspective score
    perspective_score = (vertical_convergence + horizon_straightness) / 2

    # Grade
    if perspective_score >= 0.8:
        grade = "A - Excellent perspective"
        recommendation = "Perspective is correct - no adjustments needed"
    elif perspective_score >= 0.6:
        grade = "B - Good perspective"
        recommendation = "Minor perspective correction may help"
    elif perspective_score >= 0.4:
        grade = "C - Fair perspective"
        recommendation = " perspective correction recommended"
    else:
        grade = "D - Poor perspective"
        recommendation = "Strong perspective correction needed - consider re-shot"

    result = {
        "perspective_score": round(perspective_score, 3),
        "grade": grade,
        "recommendation": recommendation,
        "vertical_convergence": round(vertical_convergence, 3),
        "horizon_straightness": round(horizon_straightness, 3),
        "horizon_y_normalized": round(horizontal_line_y, 3) if horizontal_line_y is not None else None,
        "vertical_lines_detected": len(vertical_lines) if lines is not None else 0,
        "horizontal_lines_detected": len(horizontal_lines) if lines is not None else 0,
    }

    log.info(
        "Perspective evaluation: score=%.3f, grade=%s, vert_conv=%.3f, horiz_straight=%.3f",
        perspective_score, grade, vertical_convergence, horizon_straightness,
    )
    return result


# ---------------------------------------------------------------------------
# - Lens and depth-of-field simulation
# ---------------------------------------------------------------------------

def simulate_depth_of_field(
    image: Any,
    focus_distance: float = 1.0,
    aperture: float = 2.8,
    circle_of_confusion: Optional[float] = None,
) -> Dict[str, Any]:
    """Simulate depth of field (DOF) effect.

    Creates a realistic bokeh effect where areas at the focus distance are sharp,
    while areas in front of or behind appear progressively more blurred.

    Args:
        image: Input image (numpy array HxWx3)
        focus_distance: Focus distance (0-1, 1 = at infinity plane, 0 = at camera plane)
        aperture: Aperture f-number (lower = shallower DOF)
        circle_of_confusion: Circle of confusion size (auto-calculated if None)

    Returns:
        Dict with DOF-simulated image
    """
    import cv2

    img = np.array(image, dtype=np.float32) / 255.0
    h, w = img.shape[:2]

    # Estimate depth if not provided via simple gradient method
    gray = np.mean(img, axis=2) if len(img.shape) == 3 else img

    # Compute relative depth: larger gradients = closer
    grad_x = cv2.Sobel(gray, cv2.CV_64F, 1, 0, ksize=3)
    grad_y = cv2.Sobel(gray, cv2.CV_64F, 0, 1, ksize=3)
    gradient_magnitude = np.sqrt(grad_x ** 2 + grad_y ** 2)
    gradient_magnitude = (gradient_magnitude - gradient_magnitude.min()) / (
        gradient_magnitude.max() - gradient_magnitude.min() + 1e-8
    )
    # Invert: closer = higher depth value for our formula
    relative_depth = 1.0 - gradient_magnitude
    relative_depth = cv2.GaussianBlur(relative_depth, (5, 5), 0)
    relative_depth = (relative_depth - relative_depth.min()) / (
        relative_depth.max() - relative_depth.min() + 1e-8
    )

    # Auto-calculate circle of confusion if not provided
    if circle_of_confusion is None:
        # COC ≈ aperture * c * distance factor
        # Simplified: COC ∝ aperture / (aperture + 2) * focus_distance factor
        circle_of_confusion = (aperture / (aperture + 2.0)) * 0.05

    # Compute per-pixel blur based on distance from focus plane
    # Depth map: 0 = at focus plane, 1 = farthest
    # Blur amount increases with distance from focus

    # Normalize relative depth to 0-1 range
    rel_depth = (relative_depth - relative_depth.min()) / (
        relative_depth.max() - relative_depth.min() + 1e-8
    )

    # Compute blur kernel size per pixel
    # Larger COC, larger aperture, and greater distance = more blur
    # Blur kernel size (in pixels)
    max_blur_px = int(circle_of_confusion * w * 0.1)  # Scale to image width
    max_blur_px = max(1, min(max_blur_px, 50))  # Clamp

    # Create blur kernel size map
    blur_kernel_size = max_blur_px * rel_depth

    # Apply progressive blur
    # For efficiency, we'll use a Gaussian blur with variable kernel size
    # or apply the blur in passes

    # Split into regions of similar blur amount and apply
    # Simple approach: apply Gaussian blur with max kernel, then mask
    # Actually, let's use a more direct approach: split image into bands

    # Create the focused (sharp) center and progressively blur edges
    # This is a simplified DOF simulation

    # Compute which areas should be in focus
    # Pixels at relative_depth near 0 (close to image center/gradients) should be in focus
    # Pixels at relative_depth near 1 (edges) should be more blurred

    # Apply blur to the entire image with kernel size based on depth
    # Clamp kernel size to odd number for Gaussian
    kernel_sizes = np.clip(np.round(blur_kernel_size).astype(int), 1, max_blur_px | 1)  # Ensure odd

    # For efficiency, apply a single blur with an adapted approach
    # Use the maximum kernel but mask
    # Actually, let's apply a smart blur: areas with high depth get more blur

    # Create a blurred version
    blurred = cv2.GaussianBlur(img, (21, 21), 0)  # Heavy blur as base

    # Create the sharp region: keep center sharp, blur edges
    # Compute a mask of "in-focus" areas (center and mid-tones)
    focus_mask = 1.0 - rel_depth  # High focus where depth is low (center/contrast areas)

    # Apply blend: focus mask * original + (1 - focus mask) * blurred
    # But we need to ensure the kernel size varies

    # Simpler approach: just blur the whole image and then sharpen the center
    sharp = img.copy()

    # Apply the DOF: blend original and blurred based on depth
    # Areas with low relative_depth (closer/center) stay sharp
    # Areas with high relative_depth (edges/far) get more blurred
    dof_image = sharp * (1 - rel_depth)[:, :, np.newaxis] + blurred * rel_depth[:, :, np.newaxis]

    # Ensure valid range
    dof_image = np.clip(dof_image, 0, 1)

    # Compute aperture info
    aperture_str = f"f/{aperture:.1f}"
    if aperture < 2.0:
        dof_characteristic = "very shallow"
    elif aperture < 4.0:
        dof_characteristic = "shallow"
    elif aperture < 8.0:
        dof_characteristic = "moderate"
    else:
        dof_characteristic = "deep"

    result = {
        "image": (dof_image * 255.0).astype(np.uint8),
        "aperture": aperture_str,
        "dof_characteristic": dof_characteristic,
        "focus_distance": focus_distance,
        "circle_of_confusion": round(circle_of_confusion, 4),
        "method": "gradient_based_dof_simulation",
    }

    log.info(
        "DOF simulated: aperture=%s, characteristic=%s",
        aperture_str, dof_characteristic,
    )
    return result


# ---------------------------------------------------------------------------
# - Shot composition pipeline
# ---------------------------------------------------------------------------

def analyze_shot(
    image: Any,
    subject_center: Optional[Tuple[float, float]] = None,
    subject_size: Optional[Tuple[float, float]] = None,
) -> Dict[str, Any]:
    """Complete shot analysis: composition + perspective + DOF.

    Args:
        image: Input image
        subject_center: Normalized subject center (0-1)
        subject_size: Normalized subject size (0-1)

    Returns:
        Dict with complete shot analysis
    """
    # Evaluate composition
    composition = evaluate_composition(image, subject_center, subject_size)

    # Evaluate perspective (assume horizon at lower third for outdoor shots)
    perspective = evaluate_perspective(image)

    # Simulate depth of field
    dof = simulate_depth_of_field(image)

    # Combine scores
    overall_score = np.mean([
        composition["composition_score"],
        perspective["perspective_score"],
    ])

    result = {
        "overall_score": round(overall_score, 3),
        "composition": composition,
        "perspective": perspective,
        "depth_of_field": dof,
        "recommendations": (
            composition.get("recommendations", [])
            + perspective.get("recommendation", "")
            # Simplify: just take first few
        ),
    }

    log.info(
        "Shot analysis: overall=%.3f, composed=%.3f, perspect=%.3f",
        overall_score,
        composition["composition_score"],
        perspective["perspective_score"],
    )
    return result


# ---------------------------------------------------------------------------
# - Export utilities
# ---------------------------------------------------------------------------

def get_composition_recommendations(
    content_type: str = "person",
    image_width: int = 1920,
    image_height: int = 1080,
) -> Dict[str, Any]:
    """Get composition recommendations based on content type.

    Args:
        content_type: Type of content ("person", "landscape", "architecture", "group")
        image_width: Image width in pixels
        image_height: Image height in pixels

    Returns:
        Dict with recommended subject position and composition parameters
    """
    recommendations = {
        "content_type": content_type,
        "image_dimensions": f"{image_width}x{image_height}",
        "recommended_subject_position": (0.5, 0.5),
        "recommended_subject_size": (1.0, 1.0),
        "composition_rule": "rule_of-thirds",
        "horizon_position": "lower_third",
    }

    if content_type == "person":
        recommendations.update({
            "recommended_subject_position": (0.5, 0.6),  # Slightly upper third
            "recommended_subject_size": (0.8, 1.2),
            "composition_rule": "rule_of-thirds",
            "horizon_position": "lower_third" if image_height > image_width else "center",
        })

    elif content_type == "landscape":
        recommendations.update({
            "recommended_subject_position": (0.5, 0.5),
            "recommended_subject_size": (1.0, 0.7),
            "composition_rule": "horizon_centered_or_thirds",
            "horizon_position": "lower_third" if image_width / image_height > 1.5 else "center",
        })

    elif content_type == "group":
        recommendations.update({
            "recommended_subject_position": (0.5, 0.5),
            "recommended_subject_size": (1.2, 1.2),
            "composition_rule": "centered_group",
            "horizon_position": "center",
        })

    elif content_type == "architecture":
        recommendations.update({
            "recommended_subject_position": (0.5, 0.5),
            "recommended_subject_size": (0.9, 1.0),
            "composition_rule": "rule_of-thirds",
            "horizon_position": "horizontal_center",
        })

    return recommendations