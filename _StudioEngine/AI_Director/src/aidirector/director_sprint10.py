"""AI Director integration for Sprint 10: Colour Grading, HDR, and Finishing.

Extends the existing colour pipeline with AI-directed grading decisions,
Resolve integration, and quality control.
"""

from __future__ import annotations

import logging
from typing import Any, Dict, List, Optional, Tuple

import numpy as np

log = logging.getLogger("director.sprint10")

from .colour_analysis import analyze_colour, analyze_shot_consistency
from .colour_grading import auto_colour_correct, apply_cinematic_look, match_reference_colour, apply_film_emulation
from .colour_pipeline import ColourPipelineState, convert_colour_space_ffmpeg, apply_colour_grade_ffmpeg, apply_lut_ffmpeg
from .lut_manager import parse_cube_lut, export_cube_lut, validate_lut, create_lut_from_grade, preview_lut
from .hdr_workflow import detect_hdr_source, hdr_to_sdr_tonemap, sdr_to_hdr_convert, verify_hdr_metadata
from .qc_colour import run_colour_qc


# ---------------------------------------------------------------------------
# Director Sprint 10 Selection
# ---------------------------------------------------------------------------

def director_sprint10_select(
    brief: str,
    has_footage: bool = False,
    has_reference_image: bool = False,
    footage_info: Optional[Dict[str, Any]] = None,
    target_output: str = "sdr",
) -> Dict[str, Any]:
    """AI Director selects colour grading workflow for Sprint 10.

    Args:
        brief: Creative brief
        has_footage: Whether footage is available
        has_reference_image: Whether reference image is available
        footage_info: Footage metadata (resolution, bit depth, colour space, etc.)
        target_output: Target output (sdr, hdr10, hlg)

    Returns:
        Dict with selected operations
    """
    brief_lower = brief.lower()
    decision = {
        "selected_workflow": "sprint10_colour_finishing",
        "operations": [],
        "colour_space": "rec709",
        "target_output": target_output,
        "requires_resolve": False,
        "reason": "",
        "confidence": 0.0,
    }

    # Determine input colour space
    if footage_info:
        input_space = footage_info.get("colour_space", "rec709")
        decision["colour_space"] = input_space

    # Check for HDR request
    is_hdr = "hdr" in brief_lower or target_output in ("hdr10", "hlg")
    if is_hdr:
        decision["target_output"] = "hdr10" if "hdr10" in brief_lower else "hlg" if "hlg" in brief_lower else "hdr10"

    # Auto colour correction
    if "correct" in brief_lower or "fix" in brief_lower or "balance" in brief_lower:
        decision["operations"].append({
            "type": "auto_correct",
            "target_exposure": 0.5,
        })

    # Cinematic look
    look_map = {
        "warm": "warm", "cool": "cool", "dramatic": "dramatic",
        "natural": "natural", "vintage": "vintage", "noir": "film_noir",
    }
    for keyword, look in look_map.items():
        if keyword in brief_lower:
            decision["operations"].append({
                "type": "apply_look",
                "look": look,
                "intensity": 1.0,
            })
            break

    # Film emulation
    if "film" in brief_lower or "kodak" in brief_lower or "fuji" in brief_lower:
        film_stock = "kodak_5219"
        if "fuji" in brief_lower:
            film_stock = "fuji_eterna"
        elif "print" in brief_lower:
            film_stock = "kodak_2383"
        decision["operations"].append({
            "type": "film_emulation",
            "film_stock": film_stock,
            "intensity": 1.0,
        })

    # Reference matching
    if has_reference_image or "reference" in brief_lower or "match" in brief_lower:
        decision["operations"].append({
            "type": "match_reference",
            "method": "mean_std",
        })

    # LUT application
    if "lut" in brief_lower:
        decision["operations"].append({
            "type": "apply_lut",
            "lut_name": "cinematic",
        })

    # HDR conversion
    if is_hdr:
        decision["operations"].append({
            "type": "hdr_convert",
            "target": decision["target_output"],
        })

    # Shot matching
    if "match shots" in brief_lower or "consistent" in brief_lower or "continuity" in brief_lower:
        decision["operations"].append({
            "type": "shot_match",
            "method": "mean_std",
        })

    # Colour QC
    decision["operations"].append({
        "type": "colour_qc",
    })

    # Resolve integration
    if "resolve" in brief_lower:
        decision["requires_resolve"] = True
        decision["operations"].append({
            "type": "resolve_grade",
        })

    # Default: auto correct + natural look if nothing selected
    if not decision["operations"] or decision["operations"] == [{"type": "colour_qc"}]:
        decision["operations"] = [
            {"type": "auto_correct", "target_exposure": 0.5},
            {"type": "apply_look", "look": "natural", "intensity": 1.0},
            {"type": "colour_qc"},
        ]

    # Set confidence
    match_score = 0
    if has_footage:
        match_score += 0.3
    if has_reference_image:
        match_score += 0.2
    if "cinematic" in brief_lower or "grade" in brief_lower:
        match_score += 0.2
    if is_hdr:
        match_score += 0.15

    decision["confidence"] = min(0.95, 0.5 + match_score)

    op_types = [op.get("type", "") for op in decision["operations"]]
    decision["reason"] = f"Selected {len(decision['operations'])} Sprint 10 operations: {', '.join(op_types)}"

    log.info("Director Sprint 10 selection: %d ops, confidence=%.2f", len(decision["operations"]), decision["confidence"])
    return decision


# ---------------------------------------------------------------------------
# Director Sprint 10 Execution
# ---------------------------------------------------------------------------

def director_sprint10_execute(
    operation_sequence: List[Dict[str, Any]],
    footage: Optional[Any] = None,
    frame_sequence: Optional[List[Any]] = None,
    reference_image: Optional[Any] = None,
    output_dir: str = ".",
) -> Dict[str, Any]:
    """Execute Sprint 10 colour grading operations.

    Args:
        operation_sequence: List of operation dicts
        footage: Single frame or video path
        frame_sequence: List of frames
        reference_image: Reference image for matching
        output_dir: Output directory

    Returns:
        Dict with execution results
    """
    import os
    os.makedirs(output_dir, exist_ok=True)

    execution_results = []
    current_image = None

    if footage is not None:
        if isinstance(footage, str) and os.path.exists(footage):
            # It's a file path - we'll process with FFmpeg
            current_image = footage
        else:
            current_image = footage
    elif frame_sequence and len(frame_sequence) > 0:
        current_image = frame_sequence[0]

    outputs = {}

    for i, operation in enumerate(operation_sequence):
        op_type = operation.get("type", "")

        try:
            if op_type == "auto_correct":
                if isinstance(current_image, np.ndarray):
                    result = auto_colour_correct(current_image, target_exposure=operation.get("target_exposure", 0.5))
                    current_image = result["corrected_image"]
                    execution_results.append({"operation": i, "type": op_type, "status": "success"})
                else:
                    execution_results.append({"operation": i, "type": op_type, "status": "skipped", "note": "Requires numpy array"})

            elif op_type == "apply_look":
                if isinstance(current_image, np.ndarray):
                    result = apply_cinematic_look(current_image, look=operation.get("look", "natural"), intensity=operation.get("intensity", 1.0))
                    current_image = result["graded_image"]
                    execution_results.append({"operation": i, "type": op_type, "status": "success", "look": result["look_name"]})
                else:
                    execution_results.append({"operation": i, "type": op_type, "status": "skipped", "note": "Requires numpy array"})

            elif op_type == "film_emulation":
                if isinstance(current_image, np.ndarray):
                    result = apply_film_emulation(current_image, film_stock=operation.get("film_stock", "kodak_5219"), intensity=operation.get("intensity", 1.0))
                    current_image = result["emulated_image"]
                    execution_results.append({"operation": i, "type": op_type, "status": "success", "film_stock": result["film_name"]})
                else:
                    execution_results.append({"operation": i, "type": op_type, "status": "skipped", "note": "Requires numpy array"})

            elif op_type == "match_reference":
                if isinstance(current_image, np.ndarray) and reference_image is not None:
                    result = match_reference_colour(current_image, reference_image, method=operation.get("method", "mean_std"))
                    current_image = result["matched_image"]
                    execution_results.append({"operation": i, "type": op_type, "status": "success", "quality": result["match_quality"]})
                else:
                    execution_results.append({"operation": i, "type": op_type, "status": "skipped", "note": "Requires reference image"})

            elif op_type == "apply_lut":
                if isinstance(current_image, np.ndarray):
                    # Create a LUT from grade params
                    lut_result = create_lut_from_grade({"exposure": 0.1, "contrast": 1.1, "saturation": 1.1}, size=17)
                    graded = preview_lut(current_image, lut_result["lut_data"], size=17)
                    current_image = graded
                    execution_results.append({"operation": i, "type": op_type, "status": "success"})
                else:
                    execution_results.append({"operation": i, "type": op_type, "status": "skipped", "note": "Requires numpy array"})

            elif op_type == "shot_match":
                if frame_sequence and len(frame_sequence) >= 2:
                    result = match_project_shots(frame_sequence, reference_frame=0, method=operation.get("method", "mean_std"))
                    execution_results.append({"operation": i, "type": op_type, "status": "success", "frames_matched": len(result["matched_frames"])})
                else:
                    execution_results.append({"operation": i, "type": op_type, "status": "skipped", "note": "Requires frame sequence"})

            elif op_type == "hdr_convert":
                if isinstance(current_image, str) and os.path.exists(current_image):
                    result = sdr_to_hdr_convert(current_image, os.path.join(output_dir, f"sprint10_hdr_{i}.mp4"))
                    execution_results.append({"operation": i, "type": op_type, "status": result["status"]})
                else:
                    execution_results.append({"operation": i, "type": op_type, "status": "skipped", "note": "Requires video file path"})

            elif op_type == "resolve_grade":
                # Resolve integration - check availability
                from .integration_layer import get_registry
                registry = get_registry()
                resolve = registry.get("resolve")
                if resolve and resolve.is_available():
                    execution_results.append({"operation": i, "type": op_type, "status": "available", "note": "Resolve adapter available"})
                else:
                    execution_results.append({"operation": i, "type": op_type, "status": "unavailable", "note": "Resolve not running"})

            elif op_type == "colour_qc":
                if isinstance(current_image, np.ndarray):
                    # Run QC on single frame (wrapped in list)
                    qc = run_colour_qc([current_image], [current_image])
                    execution_results.append({"operation": i, "type": op_type, "status": "success", "score": qc["overall_score"]})
                elif frame_sequence and len(frame_sequence) >= 2:
                    qc = run_colour_qc(frame_sequence, frame_sequence)
                    execution_results.append({"operation": i, "type": op_type, "status": "success", "score": qc["overall_score"]})
                else:
                    execution_results.append({"operation": i, "type": op_type, "status": "skipped", "note": "No frames for QC"})

            else:
                execution_results.append({"operation": i, "type": op_type, "status": "unknown_operation"})

        except Exception as e:
            execution_results.append({"operation": i, "type": op_type, "status": "failed", "error": str(e)})

    successful = sum(1 for r in execution_results if r.get("status") == "success")
    all_succeeded = bool(execution_results) and successful == len(execution_results)
    result = {
        "execution_results": execution_results,
        "graded_image": current_image if isinstance(current_image, np.ndarray) else None,
        "status": "completed" if all_succeeded else ("partial" if successful else "failed"),
        "reason": f"Executed {successful}/{len(operation_sequence)} Sprint 10 operations; availability/skips are not counted as completed work.",
        "outputs": {},
    }

    # Save graded image if available
    if isinstance(current_image, np.ndarray):
        output_path = os.path.join(output_dir, "sprint10_graded_frame.npy")
        np.save(output_path, current_image)
        result["outputs"]["graded_frame"] = output_path

    log.info("Sprint 10 execution: %d/%d operations successful", successful, len(operation_sequence))
    return result


# ---------------------------------------------------------------------------
# Director Sprint 10 Pipeline
# ---------------------------------------------------------------------------

def director_sprint10_pipeline(
    brief: str,
    footage: Optional[Any] = None,
    frame_sequence: Optional[List[Any]] = None,
    reference_image: Optional[Any] = None,
    output_dir: str = ".",
    target_output: str = "sdr",
) -> Dict[str, Any]:
    """Complete Sprint 10 colour grading pipeline.

    Args:
        brief: Creative brief
        footage: Single frame or video path
        frame_sequence: List of frames
        reference_image: Reference image for matching
        output_dir: Output directory
        target_output: Target output (sdr, hdr10, hlg)

    Returns:
        Dict with complete pipeline results
    """
    import os
    os.makedirs(output_dir, exist_ok=True)

    # Step 1: Director selection
    decision = director_sprint10_select(
        brief=brief,
        has_footage=footage is not None or frame_sequence is not None,
        has_reference_image=reference_image is not None,
        target_output=target_output,
    )

    # Step 2: Execute operations
    execution = director_sprint10_execute(
        decision["operations"],
        footage=footage,
        frame_sequence=frame_sequence,
        reference_image=reference_image,
        output_dir=output_dir,
    )

    # Combine results
    result = {
        "brief": brief,
        "director_decision": decision,
        "execution_results": execution,
        "graded_image": execution.get("graded_image"),
        "overall_status": execution.get("status", "failed"),
        "reason": execution.get("reason", "Sprint 10 pipeline executed"),
        "outputs": execution.get("outputs", {}),
    }

    log.info("Sprint 10 pipeline: %s -> %s", brief[:30], result["overall_status"])
    return result