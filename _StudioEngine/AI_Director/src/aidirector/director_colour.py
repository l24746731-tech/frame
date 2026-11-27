"""AI Director integration for professional colour grading.

The Director analyses creative briefs and available footage to decide:
- What colour grading approach to use
- Whether reference-image matching is needed
- Which cinematic look to apply
- Whether film emulation is appropriate
- Whether day-to-night transformation is needed
- Which colour management workflow to use
"""

from __future__ import annotations

import logging
from typing import Any, Dict, List, Optional, Tuple

import numpy as np

log = logging.getLogger("director.colour")

from .colour_analysis import analyze_colour, analyze_shot_consistency
from .colour_grading import (
    auto_colour_correct, apply_cinematic_look, match_reference_colour,
    apply_film_emulation, day_to_night, match_project_shots,
    colour_grading_pipeline, CINEMATIC_LOOKS, FILM_EMULATIONS
)
from .colour_management import (
    convert_colour_space, create_lut_1d, create_lut_3d, apply_lut,
    aces_workflow, hdr_to_sdr, colour_management_pipeline
)


# ---------------------------------------------------------------------------
# Director Colour Grading Selection
# ---------------------------------------------------------------------------

def director_colour_select(
    brief: str,
    has_footage: bool = False,
    has_reference_image: bool = False,
    footage_info: Optional[Dict[str, Any]] = None,
    target_output: str = "cinema",
) -> Dict[str, Any]:
    """AI Director selects appropriate colour grading workflow based on brief.

    Args:
        brief: User's creative brief
        has_footage: Whether footage is available
        has_reference_image: Whether a reference image is available
        footage_info: Additional footage metadata
        target_output: Target output platform

    Returns:
        Dict with selected colour grading operations
    """
    brief_lower = brief.lower()
    decision = {
        "selected_workflow": "",
        "operations": [],
        "requires_colour_management": False,
        "requires_reference_match": False,
        "requires_film_emulation": False,
        "requires_day_to_night": False,
        "user_approval_needed": [],
        "reason": "",
        "confidence": 0.0,
    }

    # Analyze brief for colour keywords
    look_keywords = {
        "warm": "warm",
        "cool": "cool",
        "dramatic": "dramatic",
        "natural": "natural",
        "noir": "film_noir",
        "vintage": "vintage",
        "bleach": "bleach_bypass",
    }

    # Check for specific look requests
    requested_look = None
    for keyword, look_name in look_keywords.items():
        if keyword in brief_lower:
            requested_look = look_name
            break

    # Check for film emulation
    film_keywords = ["film", "kodak", "fuji", "vintage", "analog", "emulation"]
    mentions_film = any(kw in brief_lower for kw in film_keywords)

    # Check for day-to-night
    day_night_keywords = ["day to night", "day-to-night", "nighttime", "dusk", "twilight"]
    mentions_day_night = any(kw in brief_lower for kw in day_night_keywords)

    # Check for reference matching
    ref_keywords = ["reference", "match", "match colour", "match color", "colour match"]
    mentions_reference = any(kw in brief_lower for kw in ref_keywords) or has_reference_image

    # Check for colour management
    cm_keywords = ["aces", "hdr", "rec.709", "rec 709", "colour space", "color space", "lut", "log"]
    mentions_cm = any(kw in brief_lower for kw in cm_keywords)

    # Check for auto correction
    auto_keywords = ["auto", "correct", "fix", "balance", "exposure", "white balance"]
    mentions_auto = any(kw in brief_lower for kw in auto_keywords)

    # Build operations list
    operations = []

    # 1. Auto colour correction (if requested or no specific look)
    if mentions_auto or (not requested_look and not mentions_film):
        operations.append({
            "type": "auto_correct",
            "target_exposure": 0.5,
            "preserve_highlights": True,
        })

    # 2. Reference matching (if requested and reference available)
    if mentions_reference and has_reference_image:
        decision["requires_reference_match"] = True
        operations.append({
            "type": "match_reference",
            "method": "mean_std",
        })

    # 3. Cinematic look (if requested)
    if requested_look:
        operations.append({
            "type": "apply_look",
            "look": requested_look,
            "intensity": 1.0,
        })

    # 4. Film emulation (if requested)
    if mentions_film:
        decision["requires_film_emulation"] = True
        film_stock = "kodak_5219"  # Default
        if "kodak" in brief_lower:
            film_stock = "kodak_5219"
        elif "fuji" in brief_lower:
            film_stock = "fuji_eterna"
        elif "print" in brief_lower:
            film_stock = "kodak_2383"
        
        operations.append({
            "type": "film_emulation",
            "film_stock": film_stock,
            "intensity": 1.0,
        })

    # 5. Day-to-night (if requested)
    if mentions_day_night:
        decision["requires_day_to_night"] = True
        operations.append({
            "type": "day_to_night",
            "intensity": 1.0,
        })

    # 6. Colour management (if requested)
    if mentions_cm:
        decision["requires_colour_management"] = True
        if "aces" in brief_lower:
            operations.append({
                "type": "aces_workflow",
                "input_transform": "srgb",
                "output_transform": "rec709",
            })
        if "hdr" in brief_lower:
            operations.append({
                "type": "hdr_to_sdr",
                "method": "reinhard",
            })
        if "lut" in brief_lower:
            operations.append({
                "type": "apply_lut",
                "lut": create_lut_3d("cinematic_lut", size=17, function="cinematic"),
            })

    # Default: apply natural look if no operations selected
    if not operations:
        operations.append({
            "type": "auto_correct",
            "target_exposure": 0.5,
            "preserve_highlights": True,
        })
        operations.append({
            "type": "apply_look",
            "look": "natural",
            "intensity": 1.0,
        })

    decision["operations"] = operations
    decision["selected_workflow"] = "colour_grading"

    # Set confidence
    match_score = 0
    if has_footage:
        match_score += 0.3
    if has_reference_image:
        match_score += 0.2
    if requested_look:
        match_score += 0.15
    if mentions_film:
        match_score += 0.1
    if mentions_cm:
        match_score += 0.1
    if mentions_day_night:
        match_score += 0.15

    decision["confidence"] = min(0.95, 0.5 + match_score)

    # Reason
    op_types = [op.get("type", "") for op in operations]
    decision["reason"] = f"Selected {len(operations)} colour grading operations: {', '.join(op_types)}"

    log.info("Director colour selection: workflow=%s, %d ops, confidence=%.2f",
             decision["selected_workflow"], len(operations), decision["confidence"])
    return decision


# ---------------------------------------------------------------------------
# Director Colour Grading Execution
# ---------------------------------------------------------------------------

def director_colour_execute(
    operation_sequence: List[Dict[str, Any]],
    footage: Optional[np.ndarray] = None,
    frame_sequence: Optional[List[np.ndarray]] = None,
    reference_image: Optional[np.ndarray] = None,
) -> Dict[str, Any]:
    """Execute a sequence of colour grading operations.

    Args:
        operation_sequence: List of operation dicts from director selection
        footage: Single frame of footage
        frame_sequence: List of frames for sequence operations
        reference_image: Reference image for colour matching

    Returns:
        Dict with execution results and graded output
    """
    execution_results = []
    current_image = footage.copy() if footage is not None else None

    if current_image is None and frame_sequence and len(frame_sequence) > 0:
        current_image = frame_sequence[0].copy()

    for i, operation in enumerate(operation_sequence):
        op_type = operation.get("type", "")

        try:
            if op_type == "auto_correct":
                result = auto_colour_correct(
                    current_image,
                    target_exposure=operation.get("target_exposure", 0.5),
                    preserve_highlights=operation.get("preserve_highlights", True),
                )
                current_image = result["corrected_image"]
                execution_results.append({
                    "operation": i,
                    "type": op_type,
                    "status": "success",
                    "adjustments": result["adjustments"],
                })

            elif op_type == "apply_look":
                result = apply_cinematic_look(
                    current_image,
                    look=operation.get("look", "natural"),
                    intensity=operation.get("intensity", 1.0),
                )
                current_image = result["graded_image"]
                execution_results.append({
                    "operation": i,
                    "type": op_type,
                    "status": "success",
                    "look": result["look_name"],
                })

            elif op_type == "match_reference":
                if reference_image is not None:
                    result = match_reference_colour(
                        current_image,
                        reference_image,
                        method=operation.get("method", "mean_std"),
                    )
                    current_image = result["matched_image"]
                    execution_results.append({
                        "operation": i,
                        "type": op_type,
                        "status": "success",
                        "match_quality": result["match_quality"],
                    })
                else:
                    execution_results.append({
                        "operation": i,
                        "type": op_type,
                        "status": "skipped",
                        "note": "No reference image provided",
                    })

            elif op_type == "film_emulation":
                result = apply_film_emulation(
                    current_image,
                    film_stock=operation.get("film_stock", "kodak_5219"),
                    intensity=operation.get("intensity", 1.0),
                )
                current_image = result["emulated_image"]
                execution_results.append({
                    "operation": i,
                    "type": op_type,
                    "status": "success",
                    "film_stock": result["film_name"],
                })

            elif op_type == "day_to_night":
                result = day_to_night(
                    current_image,
                    intensity=operation.get("intensity", 1.0),
                )
                current_image = result["night_image"]
                execution_results.append({
                    "operation": i,
                    "type": op_type,
                    "status": "success",
                    "intensity": result["intensity"],
                })

            elif op_type == "aces_workflow":
                result = aces_workflow(
                    current_image,
                    input_transform=operation.get("input_transform", "srgb"),
                    output_transform=operation.get("output_transform", "rec709"),
                )
                current_image = result["aces_image"]
                execution_results.append({
                    "operation": i,
                    "type": op_type,
                    "status": "success",
                })

            elif op_type == "hdr_to_sdr":
                result = hdr_to_sdr(
                    current_image,
                    method=operation.get("method", "reinhard"),
                )
                current_image = result["sdr_image"]
                execution_results.append({
                    "operation": i,
                    "type": op_type,
                    "status": "success",
                })

            elif op_type == "apply_lut":
                lut = operation.get("lut", {})
                if lut:
                    from .colour_management import apply_lut
                    current_image = apply_lut(current_image, lut)
                    execution_results.append({
                        "operation": i,
                        "type": op_type,
                        "status": "success",
                    })
                else:
                    execution_results.append({
                        "operation": i,
                        "type": op_type,
                        "status": "skipped",
                        "note": "No LUT provided",
                    })

            else:
                execution_results.append({
                    "operation": i,
                    "type": op_type,
                    "status": "unknown_operation",
                })

        except Exception as e:
            execution_results.append({
                "operation": i,
                "type": op_type,
                "status": "failed",
                "error": str(e),
            })

    successful = sum(1 for r in execution_results if r.get("status") == "success")

    result = {
        "graded_image": current_image,
        "execution_results": execution_results,
        "status": "completed" if successful > 0 else "failed",
        "output_format": "graded_frame",
    }

    result["reason"] = f"Executed {successful}/{len(operation_sequence)} colour grading operations"

    log.info("Colour grading execution: %d/%d operations successful", successful, len(operation_sequence))
    return result


# ---------------------------------------------------------------------------
# Director Colour Grading Pipeline
# ---------------------------------------------------------------------------

def director_colour_pipeline(
    brief: str,
    footage: Optional[np.ndarray] = None,
    frame_sequence: Optional[List[np.ndarray]] = None,
    reference_image: Optional[np.ndarray] = None,
    target_output: str = "cinema",
) -> Dict[str, Any]:
    """Complete end-to-end colour grading pipeline directed by AI Director.

    Args:
        brief: User's creative brief
        footage: Single frame of footage
        frame_sequence: List of frames for sequence operations
        reference_image: Reference image for colour matching
        target_output: Target output platform

    Returns:
        Dict with complete colour grading pipeline results
    """
    # Step 1: Director selection
    decision = director_colour_select(
        brief=brief,
        has_footage=footage is not None or frame_sequence is not None,
        has_reference_image=reference_image is not None,
        target_output=target_output,
    )

    # Step 2: Execute operations
    execution = director_colour_execute(
        decision["operations"],
        footage=footage,
        frame_sequence=frame_sequence,
        reference_image=reference_image,
    )

    # Combine results
    result = {
        "brief": brief,
        "director_decision": decision,
        "execution_results": execution,
        "graded_image": execution.get("graded_image"),
        "overall_status": "completed" if execution.get("status") == "completed" else "partial",
        "reason": execution.get("reason", "Colour grading pipeline executed"),
    }

    # Add operation summary
    all_ops = decision["operations"] + [
        r.get("type", "unknown") for r in execution.get("execution_results", [])
    ]
    result["operation_summary"] = {
        "selected": len(decision["operations"]),
        "executed": sum(1 for r in execution.get("execution_results", []) if r.get("status") == "success"),
        "failed": sum(1 for r in execution.get("execution_results", []) if r.get("status") == "failed"),
        "operations": all_ops,
    }

    log.info("Colour grading pipeline: %s -> %s (%d ops selected, %d executed)",
             brief[:30], result["overall_status"],
             len(decision["operations"]), result["operation_summary"]["executed"])
    return result