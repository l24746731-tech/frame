"""AI Director integration for cinematography decisions.

The Director selects appropriate cinematography operations based on the creative
brief and available resources: aspect-ratio conversion, subject-aware cropping,
background extension, camera movement planning, 2.5D parallax, shake stabilization,
shot composition evaluation, and motion continuity.
"""

from __future__ import annotations

import logging
from typing import Any, Dict, List, Optional, Tuple

from .cinematography_aspect import (
    convert_aspect_ratio,
    to_vertical_mobile,
    to_horizontal_16x9,
    to_square,
    to_cinematic_2_35,
    from_horizontal_to_vertical,
    convert_to_common_ratios,
    get_optimal_ratio_for_content,
)
from .cinematography_crop import (
    subject_aware_crop,
    detect_subject_landmarks,
    track_subject_across_frames,
    compute_subject_crop_box,
    get_crop_recommendations,
)
from .cinematography_outpainting import (
    extend_background,
    generative_outpainting,
    extend_for_aspect_ratio_conversion,
)
from .cinematography_camera import (
    plan_cinematic_moves,
    generate_camera_path,
    generate_dolly_zoom_path,
    generate_orbit_path,
    get_camera_move_recommendations,
)
from .cinematography_parallax import (
    estimate_mono_depth,
    generate_2d_parallax,
    simulate_virtual_camera as simulate_parallax_camera,
    get_parallax_recommendations,
)
from .cinematography_stabilization import (
    detect_camera_shake,
    stabilize_camera_shake,
    unshakable_frame_sequence,
)
from .cinematography_composition import (
    evaluate_composition,
    evaluate_perspective,
    simulate_depth_of_field,
    analyze_shot,
    get_composition_recommendations,
)
from .cinematography_motion import (
    analyze_shot_continuity,
    plan_shot_transition,
    analyze_shot_sequence,
    get_motion_continuity_recommendations,
)

log = logging.getLogger("director.cinematography")


# ---------------------------------------------------------------------------
# - Director cinematography selection
# ---------------------------------------------------------------------------

def director_cinematography_select(
    brief: str,
    source_width: int,
    source_height: int,
    *,
    has_source_image: bool = True,
    has_reference_video: bool = False,
    target_ratios: Optional[List[str]] = None,
    content_type: str = "general",
    include_stabilization: bool = True,
    include_camera_moves: bool = True,
    include_composition: bool = True,
) -> Dict[str, Any]:
    """AI Director selects cinematography operations based on brief and resources.

    Chooses among:
# - Aspect-ratio conversion (vertical to horizontal, etc.)
# - Subject-aware cropping
# - Background extension
# - Camera movement planning
# - 2.5D parallax effects
# - Camera-shake detection and stabilization
# - Shot composition evaluation
# - Motion continuity analysis

    Args:
        brief: User's creative brief
        source_width: Source image width in pixels
        source_height: Source image height in pixels
        has_source_image: Whether a source image is available
        has_reference_video: Whether a reference motion video is available
        target_ratios: Target aspect ratios to convert to (None = auto-select)
        content_type: Type of content ("person", "landscape", "action", "group")
        include_stabilization: Whether to include shake detection/stabilization
        include_camera_moves: Whether to include camera movement planning
        include_composition: Whether to include composition evaluation

    Returns:
        Dict with selected cinematography operations and execution plan
    """
    brief_lower = brief.lower()
    decision = {
        "operations": [],  # List of selected operations
        "reason": "",
        "confidence": 0.0,
        "workflow": "",
    }

    # Determine target ratios based on content and brief
    if target_ratios is None:
        # Auto-select based on content and brief
        optimal_ratio = get_optimal_ratio_for_content(
            source_width, source_height, content_hint=content_type
        )
        target_ratios = [optimal_ratio]

    # Check for aspect-ratio conversion keywords
    ratio_keywords = [
        "vertical", "horizontal", "16:9", "9:16", "cinema", "square",
        "reformat", "convert", "ratio",
    ]
    mentions_ratio = any(kw in brief_lower for kw in ratio_keywords)

    # Check for subject-aware keywords
    subject_keywords = ["person", "subject", "focus", "track", "crop"]
    mentions_subject = any(kw in brief_lower for kw in subject_keywords)

    # Check for camera move keywords
    camera_keywords = ["camera", "move", "dolly", "pan", "tilt", "orbit", "shake", "stable"]
    mentions_camera = any(kw in brief_lower for kw in camera_keywords)

    # Check for composition keywords
    composition_keywords = ["composition", "framing", "rule", "thirds", "balance"]
    mentions_composition = any(kw in brief_lower for kw in composition_keywords)

    # Check for stabilization keywords
    stabilization_keywords = ["shake", "stable", "smooth", "steady"]
    mentions_stabilization = any(kw in brief_lower for kw in stabilization_keywords)

    # Check for parallax/cinematic keywords
    parallax_keywords = ["3d", "parallax", "depth", "virtual", "camera move"]
    mentions_parallax = any(kw in brief_lower for kw in parallax_keywords)

    # ---------------------------
    # Operation selection logic
    # ---------------------------

    # 1. Aspect-ratio conversion
    if mentions_ratio or has_source_image:
        # Determine which conversions are needed
        requested_ratios = []

        # Check for specific ratio requests
        if "9:16" in brief_lower or "vertical" in brief_lower:
            requested_ratios.append("vertical_mobile")
        if "16:9" in brief_lower or "horizontal" in brief_lower:
            requested_ratios.append("horizontal_16x9")
        if "cinema" in brief_lower or "2.35" in brief_lower:
            requested_ratios.append("cinematic_2_35")
        if "square" in brief_lower:
            requested_ratios.append("square")

        # Use auto-selected if no specific ratios requested
        if not requested_ratios:
            requested_ratios = target_ratios

        for ratio_name in requested_ratios:
            ratio = {"vertical_mobile": (9, 16),
                     "horizontal_16x9": (16, 9),
                     "square": (1, 1),
                     "cinematic_2_35": (21, 9)}.get(ratio_name)

            if ratio:
                decision["operations"].append({
                    "type": "aspect_ratio_conversion",
                    "target_ratio": ratio_name,
                    "target_ratio_pixels": ratio,
                    "mode": "subject-aware" if mentions_subject else "fit",
                })

    # 2. Subject-aware cropping
    if mentions_subject or content_type == "person":
        decision["operations"].append({
            "type": "subject_aware_crop",
            "content_type": content_type,
            "subject_detection": "automatic" if has_source_image else "manual",
        })

    # 3. Background extension
    if mentions_ratio and len(decision["operations"]) > 0:
        # Background extension needed when converting ratios
        decision["operations"].append({
            "type": "background_extension",
            "method": "cv2_inpaint",
        })

    # 4. Camera movement planning
    if mentions_camera or include_camera_moves:
        # Select move types based on content
        move_types = []

        if content_type == "person":
            move_types = ["subtle_dolly", "slow_pan"]
        elif content_type == "landscape":
            move_types = ["orbit_subject", "slow_pan"]
        elif content_type == "action":
            move_types = ["dolly_zoom", "quick_pan"]
        elif content_type == "dialogue":
            move_types = []  # Static
        else:
            move_types = ["subtle_dolly"]

        for move_preset_name in move_types:
            if move_preset_name in {"subtle_dolly", "orbit_subject", "dolly_zoom", "slow_pan", "crane_up"}:
                preset = {"subtle_dolly": {"distance": 0.1, "easing": "ease_in_out"},
                         "orbit_subject": {"radius": 5.0, "duration": 5.0},
                         "dolly_zoom": {"distance": 0.25, "zoom_factor": 2.0, "easing": "linear"},
                         "slow_pan": {"angle": 30.0, "easing": "ease_out"},
                         "crane_up": {"height_change": 10.0, "easing": "ease_out"}}.get(
                            move_preset_name, {})

                decision["operations"].append({
                    "type": "camera_move_planning",
                    "move_preset": move_preset_name,
                    "params": preset,
                })

    # 5. 2.5D parallax effects
    if mentions_parallax or (content_type == "person" and mentions_ratio):
        decision["operations"].append({
            "type": "parallax_effect",
            "move_type": "parallax",
            "duration": 3.0,
        })

    # 6. Camera-shake detection and stabilization
    if mentions_stabilization or include_stabilization:
        decision["operations"].append({
            "type": "camera_shake_detection",
            "method": "optical_flow",
        })

    # 7. Shot composition evaluation
    if mentions_composition or include_composition:
        decision["operations"].append({
            "type": "composition_evaluation",
        })

    # 8. Motion continuity analysis
    decision["operations"].append({
        "type": "motion_continuity",
    })

    # Set reason and confidence
    operation_count = len(decision["operations"])
    decision["confidence"] = min(0.95, 0.6 + operation_count * 0.08)
    
    operation_descriptions = [op.get("type", "unknown") for op in decision["operations"]]
    decision["reason"] = f"Selected {operation_count} cinematography operations: {', '.join(operation_descriptions)}"

    decision["workflow"] = "cinematography_pipeline"

    log.info(
        "Director cinematography selection: %d operations, confidence=%.2f",
        operation_count, decision["confidence"],
    )
    return decision


# ---------------------------------------------------------------------------
# - Director cinematography execution pipeline
# ---------------------------------------------------------------------------

def director_cinematography_execute(
    operation_sequence: List[Dict[str, Any]],
    source_image: Any,
    *,
    target_width: Optional[int] = None,
    target_height: Optional[int] = None,
    fps: float = 30.0,
) -> Dict[str, Any]:
    """Execute a sequence of cinematography operations.

    Args:
        operation_sequence: List of operation dicts from director selection
        source_image: Source image (numpy array)
        target_width: Target width for output (if applicable)
        target_height: Target height for output (if applicable)
        fps: Frames per second (for video operations)

    Returns:
        Dict with execution results and output media
    """
    current_image = source_image
    execution_results = []
    errors = []

    for i, operation in enumerate(operation_sequence):
        op_type = operation.get("type", "")

        try:
            if op_type == "aspect_ratio_conversion":
                target_ratio = operation.get("target_ratio_pixels", (16, 9))
                mode = operation.get("mode", "fit")

                result = convert_aspect_ratio(
                    current_image,
                    target_ratio,
                    mode=mode,
                )
                current_image = result["image"]
                execution_results.append({
                    "operation": i,
                    "type": op_type,
                    "target_ratio": result["output_ratio"],
                    "mode": mode,
                    "status": "success",
                    "output_dimensions": f"{result['image'].shape[1]}x{result['image'].shape[0]}",
                })

            elif op_type == "subject_aware_crop":
                content_type = operation.get("content_type", "general")
                result = subject_aware_crop(
                    current_image,
                    target_ratio=(16, 9),  # Default to 16:9
                    mode="convert",
                )
                current_image = result["image"]
                execution_results.append({
                    "operation": i,
                    "type": op_type,
                    "status": "success",
                    "notes": result.get("subject_center"),
                })

            elif op_type == "background_extension":
                direction = "bottom"  # Default
                result = extend_background(
                    current_image,
                    direction=direction,
                    method="cv2_inpaint",
                )
                current_image = result["image"]
                execution_results.append({
                    "operation": i,
                    "type": op_type,
                    "direction": direction,
                    "status": "success",
                    "output_dimensions": f"{current_image.shape[1]}x{current_image.shape[0]}",
                })

            elif op_type == "camera_move_planning":
                move_preset = operation.get("move_preset", "subtle_dolly")
                params = operation.get("params", {})
                shot_desc = operation.get("shot_description", "cinematic shot")

                plan = plan_cinematic_moves(
                    shot_desc,
                    content_type="person",
                    duration=5.0,
                    fps=fps,
                )

                # Generate keyframes
                keyframes = generate_camera_path(
                    move_preset,
                    duration=5.0,
                    fps=fps,
                    **params,
                )

                execution_results.append({
                    "operation": i,
                    "type": op_type,
                    "move_preset": move_preset,
                    "keyframe_count": len(keyframes),
                    "status": "planned",
                })

            elif op_type == "parallax_effect":
                duration = operation.get("duration", 3.0)
                result = generate_2d_parallax(
                    current_image,
                    duration=duration,
                    fps=fps,
                )

                # In a real pipeline, this would generate video frames
                # For now, store the parallax parameters
                execution_results.append({
                    "operation": i,
                    "type": op_type,
                    "duration": duration,
                    "total_frames": result.get("total_frames"),
                    "status": "generated",
                })

            elif op_type == "camera_shake_detection":
                # Detect shake (would need frame sequence, placeholder)
                result = detect_camera_shake([current_image])
                execution_results.append({
                    "operation": i,
                    "type": op_type,
                    "shake_detected": result.get("shake_detected", False),
                    "intensity": result.get("shake_intensity", 0.0),
                    "status": "detected",
                })

            elif op_type == "composition_evaluation":
                result = evaluate_composition(current_image)
                execution_results.append({
                    "operation": i,
                    "type": op_type,
                    "composition_score": result.get("composition_score"),
                    "grade": result.get("grade"),
                    "status": "evaluated",
                })

            elif op_type == "motion_continuity":
                # Would need frame sequence - placeholder
                execution_results.append({
                    "operation": i,
                    "type": op_type,
                    "status": "planned",
                    "note": "Would analyze continuity with frame sequence",
                })

            else:
                execution_results.append({
                    "operation": i,
                    "type": op_type,
                    "status": "unknown_operation",
                    "error": f"Operation type '{op_type}' not implemented in execution",
                })

        except Exception as e:
            errors.append({
                "operation": i,
                "type": op_type,
                "error": str(e),
            })
            execution_results.append({
                "operation": i,
                "type": op_type,
                "status": "failed",
                "error": str(e),
            })

    # Return the final processed image and results
    result = {
        "final_image": current_image,
        "execution_results": execution_results,
        "status": "completed" if not errors else "partial",
        "output_dimensions": f"{current_image.shape[1]}x{current_image.shape[0]}",
        "errors": errors,
    }

    # Add reason summary
    successful_ops = sum(1 for r in execution_results if r.get("status") == "success")
    result["reason"] = f"Executed {successful_ops}/{len(operation_sequence)} cinematography operations"

    log.info(
        "Cinematography execution: %d/%d operations successful",
        successful_ops, len(operation_sequence),
    )
    return result


# ---------------------------------------------------------------------------
# - Complete cinematography pipeline
# ---------------------------------------------------------------------------

def director_cinematography_pipeline(
    brief: str,
    source_image: Any,
    source_width: int,
    source_height: int,
    *,
    content_type: str = "general",
    target_ratios: Optional[List[str]] = None,
    fps: float = 30.0,
) -> Dict[str, Any]:
    """Complete end-to-end cinematography pipeline directed by AI Director.

    Full pipeline:
    1. Director selects operations based on brief
    2. Operations executed sequentially
    3. Output produced with quality assessment

    Args:
        brief: User's creative brief
        source_image: Source image (numpy array)
        source_width: Source width in pixels
        source_height: Source height in pixels
        content_type: Type of content ("person", "landscape", "action", "group")
        target_ratios: Target aspect ratios (None = auto-select)
        fps: Frames per second for any video operations

    Returns:
        Dict with complete pipeline results
    """
    # Step 1: Director selection
    decision = director_cinematography_select(
        brief=brief,
        source_width=source_width,
        source_height=source_height,
        content_type=content_type,
        target_ratios=target_ratios,
    )

    # Step 2: Execute operations
    execution = director_cinematography_execute(
        decision["operations"],
        source_image,
        fps=fps,
    )

    # Combine results
    result = {
        "brief": brief,
        "director_decision": decision,
        "execution_results": execution,
        "output_image": execution.get("final_image"),
        "output_dimensions": execution.get("output_dimensions"),
        "overall_status": "completed"
        if execution.get("status") == "completed"
        else "partial",
        "reason": execution.get("reason", "Cinematography pipeline executed"),
    }

    # Add summary of all operations
    all_ops = decision["operations"] + [
        r.get("type", "unknown") for r in execution.get("execution_results", [])
    ]
    result["operation_summary"] = {
        "selected": len(decision["operations"]),
        "executed": sum(1 for r in execution.get("execution_results", []) if r.get("status") == "success"),
        "failed": sum(1 for r in execution.get("execution_results", []) if r.get("status") == "failed"),
        "operations": all_ops,
    }

    log.info(
        "Cinematography pipeline: %s -> %s (%d ops selected, %d executed)",
        brief[:30],
        result["overall_status"],
        len(decision["operations"]),
        result["operation_summary"]["executed"],
    )
    return result