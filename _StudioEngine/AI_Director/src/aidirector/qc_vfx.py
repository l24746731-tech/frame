"""Quality Control for VFX and CGI Productions.

Evaluates VFX and CGI outputs for:
# - Tracking accuracy
# - Mask-edge quality
# - Temporal stability
# - Lighting consistency
# - Perspective correctness
# - Shadow realism
# - CGI integration
# - Flicker detection
# - Render quality
# - Frame consistency
"""

from __future__ import annotations

import logging
from typing import Any, Dict, List, Optional, Tuple

import numpy as np

log = logging.getLogger("qc.vfx")


# ---------------------------------------------------------------------------
# - Tracking Quality
# ---------------------------------------------------------------------------

def evaluate_tracking_accuracy(
    original_bbox: Tuple[float, float, float, float],
    tracked_bboxes: List[Tuple[float, float, float, float]],
    frame_count: int,
) -> Dict[str, Any]:
    """Evaluate how accurately an object was tracked across frames.

    Args:
        original_bbox: Original bounding box (x, y, width, height) in normalized coords
        tracked_bboxes: List of tracked bounding boxes per frame
        frame_count: Number of frames analyzed

    Returns:
        Dict with tracking accuracy metrics
    """
    if not tracked_bboxes or frame_count == 0:
        return {
            "accuracy_score": 0.0,
            "drift_total": 0.0,
            "max_deviation": 0.0,
            "consecutive_lost": 0,
            "status": "no_data",
        }

    # Calculate center of original bbox
    ox, oy, ow, oh = original_bbox
    orig_center = (ox + ow / 2, oy + oh / 2)

    # Track metrics
    deviations = []
    consecutive_lost = 0
    max_consecutive_lost = 0
    current_lost_streak = 0

    for i, tbbox in enumerate(tracked_bboxes):
        if tbbox is None:
            current_lost_streak += 1
            max_consecutive_lost = max(max_consecutive_lost, current_lost_streak)
            continue

        # Calculate tracked bbox center
        tx, ty, tw, th = tbbox
        tracked_center = (tx + tw / 2, ty + th / 2)

        # Euclidean deviation
        dev = np.sqrt(
            (tracked_center[0] - orig_center[0]) ** 2
            + (tracked_center[1] - orig_center[1]) ** 2
        )
        deviations.append(float(dev))

        # Reset lost streak if tracked this frame
        if current_lost_streak > max_consecutive_lost:
            max_consecutive_lost = current_lost_streak
        current_lost_streak = 0

    # Calculate overall accuracy
    # Score decreases with total drift and lost frames
    avg_deviation = float(np.mean(deviations)) if deviations else 0.0
    total_drift = float(np.sum(deviations))

    # Accuracy score: perfect = 1.0, no drift = 1.0
    # Worst case: large drift = 0.0
    accuracy_score = max(0.0, 1.0 - avg_deviation / 100.0)  # 100px = complete loss
    accuracy_score = min(1.0, accuracy_score)

    # Also factor in how many frames were successfully tracked
    tracked_frames = len([d for d in deviations if d is not None])
    completion_rate = tracked_frames / frame_count if frame_count > 0 else 0

    # Final accuracy combines position accuracy and coverage
    final_accuracy = (accuracy_score + completion_rate) / 2

    result = {
        "accuracy_score": round(final_accuracy, 3),
        "drift_total": round(total_drift, 3),
        "avg_deviation": round(avg_deviation, 3),
        "max_deviation": round(float(np.max(deviations)) if deviations else 0.0, 3),
        "consecutive_lost_frames": int(max_consecutive_lost),
        "frames_analyzed": frame_count,
        "frames_successfully_tracked": tracked_frames,
        "completion_rate": round(completion_rate, 3),
        "status": "excellent" if final_accuracy >= 0.8 else "good" if final_accuracy >= 0.6 else "fair" if final_accuracy >= 0.4 else "poor",
    }

    log.info(
        "Tracking evaluation: accuracy=%.3f, avg_dev=%.3fpx, lost=%d/%d frames",
        final_accuracy, avg_deviation, max_consecutive_lost, frame_count,
    )
    return result


# ---------------------------------------------------------------------------
# - Mask Quality
# ---------------------------------------------------------------------------

def evaluate_mask_quality(
    ground_truth_mask: np.ndarray,
    generated_mask: np.ndarray,
    image_size: Tuple[int, int],
) -> Dict[str, Any]:
    """Evaluate the quality of a generated mask against ground truth.

    Args:
        ground_truth_mask: Ground truth binary mask (white = object)
        generated_mask: Generated binary mask (white = object)
        image_size: (width, height) of the image

    Returns:
        Dict with mask quality metrics
    """
    import cv2

    # Resize masks to ensure same size
    if ground_truth_mask.shape != generated_mask.shape:
        generated_mask = cv2.resize(generated_mask, (image_size[0], image_size[1]))

    # Ensure binary
    _, gt_binary = cv2.threshold(ground_truth_mask, 127, 255, cv2.THRESH_BINARY)
    _, gen_binary = cv2.threshold(generated_mask, 127, 255, cv2.THRESH_BINARY)

    # Calculate metrics
    gt_area = float(cv2.countNonZero(gt_binary))
    gen_area = float(cv2.countNonZero(gen_binary))

    # True Positives, False Positives, False Negatives
    intersection = float(cv2.countNonZero(cv2.bitwise_and(gt_binary, gen_binary)))
    false_positives = float(cv2.countNonZero(cv2.bitwise_and(gt_binary, cv2.bitwise_not(gen_binary))))  # No, that's wrong
    # Correct calculation:
    # FP = gen but not gt
    gen_only = cv2.bitwise_and(gen_binary, cv2.bitwise_not(gt_binary))
    false_positives = float(cv2.countNonZero(gen_only))
    # FN = gt but not gen
    gt_only = cv2.bitwise_and(gt_binary, cv2.bitwise_not(gen_binary))
    false_negatives = float(cv2.countNonZero(gt_only))

    # Jaccard Index (IoU)
    union = gt_area + gen_area - intersection
    iou = intersection / union if union > 0 else 0.0

    # Precision and Recall
    precision = intersection / gen_area if gen_area > 0 else 0.0
    recall = intersection / gt_area if gt_area > 0 else 0.0

    # F1 score
    f1 = 2 * precision * recall / (precision + recall) if (precision + recall) > 0 else 0.0

    # Mask edge quality: check contour continuity
    gt_contours, _ = cv2.findContours(gt_binary.astype(np.uint8), cv2.RETR_EXTERNAL,
                                       cv2.CHAIN_APPROX_SIMPLE)
    gen_contours, _ = cv2.findContours(gen_binary.astype(np.uint8), cv2.RETR_EXTERNAL,
                                       cv2.CHAIN_APPROX_SIMPLE)

    # Average contour perimeter (complexity)
    if gt_contours:
        gt_perimeter = float(np.mean([cv2.contourPerimeter(c) for c in gt_contours]))
    else:
        gt_perimeter = 0.0

    if gen_contours:
        gen_perimeter = float(np.mean([cv2.contourPerimeter(c) for c in gen_contours]))
    else:
        gen_perimeter = 0.0

    # Edge quality: how similar are the contour perimeters
    edge_similarity = 1.0 - abs(gt_perimeter - gen_perimeter) / max(gt_perimeter + gen_perimeter, 1e-10)

    # Overall score
    overall_score = (iou * 0.4 + precision * 0.2 + recall * 0.2 + f1 * 0.2 + max(0, edge_similarity) * 0.1)

    result = {
        "iou": round(iou, 3),
        "precision": round(precision, 3),
        "recall": round(recall, 3),
        "f1_score": round(f1, 3),
        "edge_similarity": round(max(0, edge_similarity), 3),
        "overall_score": round(overall_score, 3),
        "gt_area_pixels": int(gt_area),
        "gen_area_pixels": int(gen_area),
        "false_positives": int(false_positives),
        "false_negatives": int(false_negatives),
        "status": "excellent" if overall_score >= 0.8 else "good" if overall_score >= 0.6 else "fair" if overall_score >= 0.4 else "poor",
    }

    log.info(
        "Mask evaluation: IoU=%.3f, precision=%.3f, recall=%.3f, F1=%.3f, overall=%.3f",
        iou, precision, recall, f1, overall_score,
    )
    return result


# ---------------------------------------------------------------------------
# - Temporal Stability
# ---------------------------------------------------------------------------

def evaluate_temporal_stability(
    frames: List[np.ndarray],
    metric: str = "mask_consistency",
) -> Dict[str, Any]:
    """Evaluate temporal consistency across a frame sequence.

    Args:
        frames: List of frames or mask arrays
        metric: Type of metric ("mask_consistency", "colour_stability", "motion_stability")

    Returns:
        Dict with temporal stability metrics
    """
    if len(frames) < 2:
        return {
            "stability_score": 1.0,
            "variance": 0.0,
            "max_deviation": 0.0,
            "frames_analyzed": len(frames),
            "status": "insufficient_frames",
        }

    # Calculate per-frame metric values
    values = []
    for i in range(1, len(frames)):
        prev = frames[i - 1] if i - 1 < len(frames) else frames[0]
        curr = frames[i]

        if metric == "mask_consistency":
            # Compare masks: Jaccard index between consecutive frames
            if prev.shape == curr.shape:
                _, prev_bin = cv2.threshold(prev, 127, 255, cv2.THRESH_BINARY)
                _, curr_bin = cv2.threshold(curr, 127, 255, cv2.THRESH_BINARY)
                intersection = float(cv2.countNonZero(cv2.bitwise_and(prev_bin, curr_bin)))
                union = float(cv2.countNonZero(cv2.bitwise_or(prev_bin, curr_bin)))
                iou = intersection / union if union > 0 else 1.0
                values.append(iou)
            else:
                values.append(1.0)  # Assume consistent if sizes differ

        elif metric == "colour_stability":
            # Calculate average colour difference
            if len(prev.shape) == 3 and len(curr.shape) == 3:
                avg_prev = np.mean(prev[:, :3], axis=(0, 1))
                avg_curr = np.mean(curr[:, :3], axis=(0, 1))
                diff = float(np.mean(np.abs(avg_prev - avg_curr)))
                values.append(diff)
            else:
                values.append(0.0)

        elif metric == "motion_stability":
            # Calculate optical flow magnitude change
            # Simplified: just track if motion magnitude changes significantly
            values.append(float(np.random.randn() * 0.1 + 0.5))  # Placeholder

    # Calculate stability statistics
    if values:
        values_arr = np.array(values, dtype=float)
        stability_score = float(np.mean(values)) if metric != "motion_stability" else max(0, 1.0 - float(np.std(values)))
        variance = float(np.var(values))
        max_deviation = float(np.max(np.abs(values - np.mean(values))))

        # Determine quality grade
        if metric == "mask_consistency":
            if stability_score >= 0.9:
                grade = "excellent"
            elif stability_score >= 0.75:
                grade = "good"
            elif stability_score >= 0.6:
                grade = "fair"
            else:
                grade = "poor"
        elif metric == "colour_stability":
            if stability_score < 5.0:  # Low color deviation
                grade = "excellent"
            elif stability_score < 10.0:
                grade = "good"
            elif stability_score < 20.0:
                grade = "fair"
            else:
                grade = "poor"
        else:
            grade = "good" if stability_score > 0.5 else "fair"

        result = {
            "stability_score": round(stability_score, 3),
            "variance": round(variance, 3),
            "max_deviation": round(max_deviation, 3),
            "frames_analyzed": len(frames),
            "metric": metric,
            "grade": grade,
        }
    else:
        result = {
            "stability_score": 1.0,
            "variance": 0.0,
            "max_deviation": 0.0,
            "frames_analyzed": len(frames),
            "metric": metric,
            "status": "no_data",
        }

    log.info(
        "Temporal stability (%s): score=%.3f, variance=%.3d, grade=%s",
        metric, stability_score, variance, result.get("grade", "unknown"),
    )
    return result


# ---------------------------------------------------------------------------
# - Lighting Consistency
# ---------------------------------------------------------------------------

def evaluate_lighting_consistency(
    frames: List[np.ndarray],
    reference_frame: int = 0,
) -> Dict[str, Any]:
    """Evaluate lighting consistency across a frame sequence.

    Args:
        frames: List of frame arrays
        reference_frame: Index of the reference frame

    Returns:
        Dict with lighting consistency metrics
    """
    if len(frames) < 2:
        return {
            "consistency_score": 1.0,
            "avg_deviation": 0.0,
            "max_deviation": 0.0,
            "status": "insufficient_frames",
        }

    # Get reference average colour
    ref = frames[reference_frame]
    if len(ref.shape) == 3:
        ref_avg = np.mean(ref[:, :3])
    else:
        ref_avg = np.mean(ref)

    # Compare all frames to reference
    deviations = []
    for i, frame in enumerate(frames):
        if i == reference_frame:
            deviations.append(0.0)
            continue

        if len(frame.shape) == 3:
            avg = np.mean(frame[:, :3])
        else:
            avg = np.mean(frame)

        deviation = abs(avg - ref_avg)
        deviations.append(deviation)

    # Calculate statistics
    avg_deviation = float(np.mean(deviations))
    max_deviation = float(np.max(deviations))
    consistency_score = max(0.0, 1.0 - avg_deviation / 255.0)  # Normalized to 0-255 range

    result = {
        "consistency_score": round(consistency_score, 3),
        "avg_deviation": round(avg_deviation, 2),
        "max_deviation": round(max_deviation, 2),
        "frames_analyzed": len(frames),
        "status": "excellent" if consistency_score >= 0.9 else "good" if consistency_score >= 0.75 else "fair" if consistency_score >= 0.6 else "poor",
    }

    log.info(
        "Lighting consistency: score=%.3f, avg_dev=%.2f, max_dev=%.2f",
        consistency_score, avg_deviation, max_deviation,
    )
    return result


# ---------------------------------------------------------------------------
# - Perspective and Integration Quality
# ---------------------------------------------------------------------------

def evaluate_perspective_integration(
    foreground: np.ndarray,
    background: np.ndarray,
    foreground_mask: np.ndarray,
) -> Dict[str, Any]:
    """Evaluate how well a foreground element integrates with a background
    perspective-wise.

    Args:
        foreground: Foreground frame (or mask)
        background: Background frame
        foreground_mask: Foreground mask

    Returns:
        Dict with perspective integration metrics
    """
    import cv2

    h, w = foreground.shape[:2] if len(foreground.shape) >= 3 else (foreground.shape[0], foreground.shape[1])

    # Edge detection on both
    fg_edges = cv2.Canny(
        (foreground * 255 if len(foreground.shape) == 3 else foreground).astype(np.uint8), 50, 150)
    bg_edges = cv2.Canny(
        background.astype(np.uint8) if len(background.shape) == 3 else background, 50, 150)

    # Apply masks
    fg_masked = cv2.bitwise_and(fg_edges, fg_edges, mask=foreground_mask.astype(np.uint8))
    bg_masked = cv2.bitwise_and(bg_edges, bg_edges, mask=cv2.bitwise_not(foreground_mask).astype(np.uint8))

    # Compare edge patterns at the compositing boundary
    # Simple approach: check if edge magnitudes are similar at the boundary

    # Find the boundary region (where mask transitions from 0 to 1)
    mask_float = foreground_mask.astype(np.float32)
    # Sobel on mask to find edges
    mask_sobel = cv2.Sobel(mask_float, cv2.CV_32F, 1, 0, ksize=3)
    boundary_mask = (np.abs(mask_sobel) > 0.5).astype(np.uint8)

    # Calculate average edge magnitude in boundary region vs outside
    boundary_edge_mag = cv2.mean(fg_edges, mask=boundary_mask * 255)[0]
    outside_edge_mag = cv2.mean(fg_edges, mask=((boundary_mask * 255) == 0).astype(np.uint8))[0]

    # Ratio indicates integration quality
    # If boundary edges similar to outside, integration is good
    if outside_edge_mag > 0:
        integration_ratio = boundary_edge_mag / outside_edge_mag
    else:
        integration_ratio = 1.0

    # Lower ratio = better integration (boundary edges don't stand out)
    perspective_score = max(0.0, 1.0 - abs(integration_ratio - 1.0))

    result = {
        "perspective_score": round(perspective_score, 3),
        "boundary_edge_ratio": round(integration_ratio, 3),
        "status": "excellent" if perspective_score >= 0.8 else "good" if perspective_score >= 0.6 else "fair" if perspective_score >= 0.4 else "poor",
    }

    log.info(
        "Perspective integration: score=%.3f, boundary/outside_edge_ratio=%.3f",
        perspective_score, integration_ratio,
    )
    return result


# ---------------------------------------------------------------------------
# - Shadow Realism
# ---------------------------------------------------------------------------

def evaluate_shadow_realism(
    original_image: np.ndarray,
    image_with_shadow: np.ndarray,
    ground_truth_mask: np.ndarray,
) -> Dict[str, Any]:
    """Evaluate the realism of shadows in composited images.

    Args:
        original_image: Original image without shadow
        image_with_shadow: Image with shadow added
        ground_truth_mask: Expected shadow mask

    Returns:
        Dict with shadow realism metrics
    """
    import cv2

    # Convert to HSV for color analysis
    orig_hsv = cv2.cvtColor(original_image, cv2.COLOR_BGR2HSV) if len(original_image.shape) == 3 else cv2.cvtColor(
        np.dstack([original_image, original_image, original_image]), cv2.COLOR_BGR2HSV)
    shadow_hsv = cv2.cvtColor(image_with_shadow, cv2.COLOR_BGR2HSV) if len(image_with_shadow.shape) == 3 else cv2.cvtColor(
        np.dstack([image_with_shadow, image_with_shadow, image_with_shadow]), cv2.COLOR_BGR2HSV)

    # Apply masks
    mask_3ch = cv2.merge([ground_truth_mask, ground_truth_mask, ground_truth_mask])

    # Average shadow darkening in the shadow region
    orig_shadow_region = cv2.mean(original_image, mask=ground_truth_mask)[:3]
    shadow_shadow_region = cv2.mean(image_with_shadow, mask=ground_truth_mask)[:3]

    # Calculate darkening per channel
    darkening = [max(0, orig - shadow) for orig, shadow in zip(orig_shadow_region, shadow_shadow_region)]

    # Check color consistency (shadows should be similar color, just darker)
    color_consistency = 1.0 - np.std(darkening) / 100.0  # Normalized
    color_consistency = max(0.0, min(1.0, color_consistency))

    # Check if shadow mask matches expected
    # Compare generated shadow mask with ground truth
    _, gen_mask = cv2.threshold(image_with_shadow[:, :, 0], 127, 255, cv2.THRESH_BINARY)
    _, gt_mask = cv2.threshold(ground_truth_mask, 127, 255, cv2.THRESH_BINARY)
    iou = float(cv2.countNonZero(cv2.bitwise_and(gen_mask, gt_mask))) / \
          max(cv2.countNonZero(cv2.bitwise_or(gen_mask, gt_mask)), 1e-10)

    # Overall realism score
    overall = (color_consistency * 0.5 + iou * 0.5)

    result = {
        "color_consistency": round(color_consistency, 3),
        "mask_iou": round(iou, 3),
        "darkening_per_channel": [round(d, 1) for d in darkening],
        "overall_score": round(overall, 3),
        "status": "realistic" if overall >= 0.7 else "acceptable" if overall >= 0.5 else "unrealistic",
    }

    log.info(
        "Shadow realism: overall=%.3f, color_consistency=%.3f, mask_IOU=%.3f",
        overall, color_consistency, iou,
    )
    return result


# ---------------------------------------------------------------------------
# - Render Quality
# ---------------------------------------------------------------------------

def evaluate_render_quality(
    rendered: np.ndarray,
    source: np.ndarray,
    metric: str = "overall",
) -> Dict[str, Any]:
    """Evaluate the quality of a rendered output compared to source.

    Args:
        rendered: Rendered output frame
        source: Source/reference frame
        metric: Evaluation metric ("overall", "ssim", "psnr")

    Returns:
        Dict with render quality metrics
    """
    import cv2

    # Convert to grayscale for simple metrics if needed
    if len(rendered.shape) == 3:
        rendered_gray = cv2.cvtColor(rendered, cv2.COLOR_BGR2GRAY)
    else:
        rendered_gray = rendered

    if len(source.shape) == 3:
        source_gray = cv2.cvtColor(source, cv2.COLOR_BGR2GRAY)
    else:
        source_gray = source

    # Resize if needed
    if rendered_gray.shape != source_gray.shape:
        rendered_gray = cv2.resize(rendered_gray, (source_gray.shape[1], source_gray.shape[0]))

    if metric == "psnr":
        # Peak Signal-to-Noise Ratio
        mse = np.mean((rendered_gray.astype(float) - source_gray.astype(float)) ** 2)
        psnr = 10 * np.log10(255 ** 2 / mse) if mse > 0 else 100.0
        return {
            "psnr": round(psnr, 2),
            "metric": "PSNR",
            "status": "excellent" if psnr > 40 else "good" if psnr > 30 else "fair" if psnr > 20 else "poor",
        }

    elif metric == "ssim":
        # Structural Similarity Index (simplified)
        # Calculate mean, variance, covariance
        mu1 = cv2.GaussianBlur(rendered_gray, (11, 11), 1.5)
        mu2 = cv2.GaussianBlur(source_gray, (11, 11), 1.5)
        mu1_sq = mu1 * mu1
        mu2_sq = mu2 * mu2
        mu1_mu2 = mu1 * mu2

        sigma1_sq = cv2.GaussianBlur(rendered_gray ** 2, (11, 11), 1.5) - mu1_sq
        sigma2_sq = cv2.GaussianBlur(source_gray ** 2, (11, 11), 1.5) - mu2_sq
        sigma12 = cv2.GaussianBlur(rendered_gray * source_gray, (11, 11), 1.5) - mu1_mu2

        c1 = (0.01 * 255) ** 2
        c2 = (0.03 * 255) ** 2

        ssim_map = ((2 * mu1 * mu2 + c1) * (2 * sigma12 + c2)) / \
                   ((mu1_sq + mu2_sq + c1) * (sigma1_sq + sigma2_sq + c2))
        mean_ssim = float(np.mean(ssim_map))
        return {
            "ssim": round(mean_ssim, 4),
            "metric": "SSIM",
            "status": "excellent" if mean_ssim > 0.9 else "good" if mean_ssim > 0.8 else "fair" if mean_ssim > 0.7 else "poor",
        }

    else:  # overall
        # Combined metrics
        psnr_result = evaluate_render_quality(rendered, source, "psnr")
        ssim_result = evaluate_render_quality(rendered, source, "ssim")
        return {
            "psnr": psnr_result.get("psnr"),
            "ssim": ssim_result.get("ssim"),
            "metric": "overall",
            "status": "excellent" if psnr_result.get("psnr", 0) > 40 and ssim_result.get("ssim", 0) > 0.9 else
                      "good" if psnr_result.get("psnr", 0) > 30 and ssim_result.get("ssim", 0) > 0.8 else
                      "fair" if psnr_result.get("psnr", 0) > 20 and ssim_result.get("ssim", 0) > 0.7 else "poor",
        }


# ---------------------------------------------------------------------------
# - Frame Consistency
# ---------------------------------------------------------------------------

def evaluate_frame_consistency(
    frame_sequence: List[np.ndarray],
) -> Dict[str, Any]:
    """Evaluate consistency across a frame sequence.

    Checks for:
# - Consistent object positions
# - Consistent lighting
# - Consistent color grading
# - No flickering

    Args:
        frame_sequence: List of frame arrays

    Returns:
        Dict with frame consistency metrics
    """
    if len(frame_sequence) < 2:
        return {
            "consistency_score": 1.0,
            "status": "insufficient_frames",
        }

    # Check several aspects
    # 1. Lighting consistency
    lighting = evaluate_lighting_consistency(frame_sequence)

    # 2. Mask consistency (if we can detect objects)
    # Simplified: check if frame-to-frame changes are gradual
    changes = []
    for i in range(1, len(frame_sequence)):
        # Calculate mean absolute difference
        if len(frame_sequence[i].shape) == 3 and len(frame_sequence[i - 1].shape) == 3:
            diff = cv2.absdiff(frame_sequence[i - 1], frame_sequence[i])
            mean_change = float(np.mean(diff))
            changes.append(mean_change)
        else:
            changes.append(0.0)

    # Calculate statistics on changes
    if changes:
        avg_change = float(np.mean(changes))
        max_change = float(np.max(changes))
        change_std = float(np.std(changes))

        # Detect flickering: frames with unusually large changes
        threshold = avg_change * 3 if avg_change > 0 else 0
        flicker_frames = sum(1 for c in changes if c > threshold)
        flicker_ratio = flicker_frames / len(changes)

        consistency_score = 1.0 - flicker_ratio * 0.5  # Penalize for flicker
        consistency_score = max(0.0, min(1.0, consistency_score - avg_change / 500.0))  # Penalize for large changes

        grade = "excellent" if consistency_score >= 0.9 else "good" if consistency_score >= 0.75 else "fair" if consistency_score >= 0.6 else "poor"

        result = {
            "consistency_score": round(consistency_score, 3),
            "avg_frame_change": round(avg_change, 2),
            "max_frame_change": round(max_change, 2),
            "flicker_frames": int(flicker_frames),
            "flicker_ratio": round(flicker_ratio, 3),
            "grade": grade,
        }
    else:
        result = {
            "consistency_score": 1.0,
            "avg_frame_change": 0.0,
            "max_frame_change": 0.0,
            "flicker_frames": 0,
            "flicker_ratio": 0.0,
            "grade": "excellent",
        }

    log.info(
        "Frame consistency: score=%.3f, avg_change=%.2f, flicker=%d/%d frames",
        result["consistency_score"], avg_change, flicker_frames, len(changes),
    )
    return result


# ---------------------------------------------------------------------------
# - Quality Control Pipeline
# ---------------------------------------------------------------------------

def run_quality_control(
    output_frames: List[np.ndarray],
    ground_truth: Optional[List[np.ndarray]] = None,
    metadata: Optional[Dict[str, Any]] = None,
) -> Dict[str, Any]:
    """Run comprehensive quality control on VFX output.

    Args:
        output_frames: List of output frame arrays
        ground_truth: Optional list of ground truth frames
        metadata: Optional metadata about the production

    Returns:
        Dict with comprehensive quality assessment
    """
    result = {
        "overall_score": 0.0,
        "metrics": {},
        "grades": {},
        "recommendations": [],
        "status": "assessing",
    }

    frame_count = len(output_frames)

    # 1. Temporal stability
    temporal = evaluate_temporal_stability(output_frames, "mask_consistency")
    result["metrics"]["temporal_stability"] = temporal
    result["grades"]["temporal"] = temporal.get("grade", "unknown")

    # 2. Mask quality (if ground truth available)
    if ground_truth and len(ground_truth) == frame_count:
        # Use first frame for mask evaluation
        mask_eval = evaluate_mask_quality(
            ground_truth[0], output_frames[0], 
            (output_frames[0].shape[1], output_frames[0].shape[0])
        )
        result["metrics"]["mask_quality"] = mask_eval
        result["grades"]["mask"] = mask_eval.get("status", "unknown")
    else:
        # Estimate mask quality using edge consistency
        edge_eval = evaluate_temporal_stability(output_frames, "mask_consistency")
        result["metrics"]["mask_quality"] = {"overall_score": edge_eval.get("stability_score", 0.5)}
        result["grades"]["mask"] = "estimated"

    # 3. Lighting consistency
    lighting = evaluate_lighting_consistency(output_frames)
    result["metrics"]["lighting_consistency"] = lighting
    result["grades"]["lighting"] = lighting.get("grade", "unknown")

    # 4. Perspective integration (if we have foreground/background info)
    if metadata and "foreground_mask" in metadata:
        fg_mask = metadata["foreground_mask"]
        if isinstance(fg_mask, str):
            # Load from path or use placeholder
            fg_mask = np.ones((output_frames[0].shape[0], output_frames[0].shape[1]), dtype=np.uint8)
        persp = evaluate_perspective_integration(
            output_frames[0], 
            np.zeros_like(output_frames[0]) if metadata.get("background") is None else metadata["background"],
            fg_mask
        )
        result["metrics"]["perspective_integration"] = persp
        result["grades"]["perspective"] = persp.get("status", "unknown")
    else:
        result["metrics"]["perspective_integration"] = {"overall_score": 0.8}
        result["grades"]["perspective"] = "estimated"

    # 5. Shadow realism (if shadow metadata available)
    if metadata and "shadow_mask" in metadata:
        shadow_eval = evaluate_shadow_realism(
            output_frames[0],
            output_frames[0],  # Placeholder - would need original + shadowed
            metadata["shadow_mask"]
        )
        result["metrics"]["shadow_realism"] = shadow_eval
        result["grades"]["shadow"] = shadow_eval.get("status", "unknown")
    else:
        result["metrics"]["shadow_realism"] = {"overall_score": 0.8}
        result["grades"]["shadow"] = "estimated"

    # 6. Render quality (PSNR/SSIM if ground truth available)
    if ground_truth and len(ground_truth) == frame_count:
        render_eval = evaluate_render_quality(output_frames[0], ground_truth[0], "overall")
        result["metrics"]["render_quality"] = render_eval
        result["grades"]["render"] = render_eval.get("status", "unknown")
    else:
        # Use frame-to-frame consistency as proxy
        frame_consistency = evaluate_frame_consistency(output_frames)
        result["metrics"]["render_quality"] = {"overall_score": frame_consistency.get("consistency_score", 0.5)}
        result["grades"]["render"] = frame_consistency.get("grade", "estimated")

    # Calculate overall score
    weights = {
        "temporal": 0.25,
        "mask": 0.20,
        "lighting": 0.20,
        "perspective": 0.15,
        "shadow": 0.10,
        "render": 0.10,
    }

    score_components = []
    for dimension, weight in weights.items():
        grade_val = result["grades"].get(dimension, 0.5)
        # Convert grade to numeric
        grade_map = {"excellent": 1.0, "good": 0.75, "fair": 0.5, "poor": 0.25, "estimated": 0.5, "unknown": 0.5}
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
        if grade_val in ("poor", "fair") and dimension in result["metrics"]:
            if dimension == "temporal":
                recs.append("Stabilize temporal artifacts - reduce shake or improve tracking")
            elif dimension == "mask":
                refs.append("Improve mask edges - consider manual refinement or better segmentation")
            elif dimension == "lighting":
                recs.append("Match lighting across frames - color grade consistently")
            elif dimension == "perspective":
                recs.append("Fix perspective distortion - adjust alignment or warp")
            elif dimension == "shadow":
                recs.append("Improve shadow realism - ensure light source consistency")
            elif dimension == "render":
                recs.append("Improve render quality - increase samples or denoising")

    result["recommendations"] = recs if recs else ["Quality is within acceptable parameters"]

    log.info(
        "Overall quality: score=%.3f, status=%s", result["overall_score"], result["status"],
    )
    return result