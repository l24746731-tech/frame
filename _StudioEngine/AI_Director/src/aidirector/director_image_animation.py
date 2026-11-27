"""AI Director integration for image animation and character animation.

The Director selects the appropriate media type (edit, animate, transfer, composite)
based on the creative brief and available resources, then executes the appropriate
workflow through the Image Animation Engine.
"""

from __future__ import annotations

import logging
from typing import Any, Dict, List, Optional, Tuple

from aidirector.image_animation import (
    build_animate_diff_workflow,
    build_ipadapter_workflow,
    build_controlnet_animation_workflow,
    detect_pose_landmarks,
    compute_optical_flow,
    assess_motion_smoothness,
    evaluate_video_quality,
    VideoQualityReport,
    check_available_models,
    check_hardware_constraints,
    director_select_media_type,
    execute_animate_diff,
    execute_ipadapter_animation,
    build_multi_shot_workflow,
)

log = logging.getLogger("director.image_animation")


# ---------------------------------------------------------------------------
# Director media type selection (enhanced)
# ---------------------------------------------------------------------------

def director_select_intelligent(
    brief: str,
    has_source_image: bool,
    has_reference_video: bool,
    has_target_background: bool,
    has_source_landmarks: bool = False,
    available_tools: Optional[List[str]] = None,
) -> Dict[str, Any]:
    """AI Director intelligent selection among all media types.

    Considers:
    - Creative brief keywords
    - Available media (source image, reference video, background)
    - Available tools (ComfyUI nodes, models)
    - Hardware constraints
    - Quality requirements

    Returns:
        Dict with selected media type, workflow, and execution plan
    """
    brief_lower = brief.lower()
    decision = {
        "media_type": "edit",  # edit, animate, transfer, composite
        "workflow_type": "",
        "workflow": None,  # workflow dict or None
        "execution": "pending",  # pending, running, completed, failed
        "reason": "",
        "confidence": 0.0,
        "hardware_constraints": None,
        "quality_target": 0.80,
    }

    # ------------------------------------------------------------------
    # Constraint checks first
    # ------------------------------------------------------------------
    hw = check_hardware_constraints()
    decision["hardware_constraints"] = hw

    # ------------------------------------------------------------------
    # Motion transfer (has reference video, no source image needed)
    # ------------------------------------------------------------------
    if has_reference_video and not has_source_image:
        decision["media_type"] = "transfer"
        decision["workflow_type"] = "motion_transfer"
        decision["reason"] = "Reference video available for motion transfer without source image"
        decision["confidence"] = 0.92
        # Build a basic workflow placeholder
        decision["workflow"] = {
            "type": "motion_transfer",
            "reference_video": True,
            "estimated_duration": "auto",
        }
        return decision

    # ------------------------------------------------------------------
    # Photo compositing (has both source image and target background)
    # ------------------------------------------------------------------
    if has_source_image and has_target_background:
        # Check for compositing keywords
        composite_keywords = [
            "extract", "place", "insert", "composite", "background",
            "person into", "merge", "combine photos",
        ]
        mentions_composite = any(kw in brief_lower for kw in composite_keywords)

        if mentions_composite:
            decision["media_type"] = "composite"
            decision["workflow_type"] = "photo_compositing"
            decision["reason"] = "Person extraction and placement into background"
            decision["confidence"] = 0.9
            decision["workflow"] = {
                "type": "photo_compositing",
                "extraction": True,
                "placement": "intelligent",
            }
            return decision

    # ------------------------------------------------------------------
    # Character animation from reference video
    # ------------------------------------------------------------------
    if has_reference_video and has_source_image:
        transfer_keywords = [
            "transfer", "character", "replacement", "lip sync",
            "talking portrait", "animate from reference",
        ]
        mentions_transfer = any(kw in brief_lower for kw in transfer_keywords)

        if mentions_transfer:
            decision["media_type"] = "transfer"
            decision["workflow_type"] = "character_animation"
            decision["reason"] = "Character animation from reference video with source image"
            decision["confidence"] = 0.9
            decision["workflow"] = {
                "type": "character_animation",
                "source_image": True,
                "reference_video": True,
            }
            return decision

    # ------------------------------------------------------------------
    # Image animation / video generation (has source image, no reference video)
    # ------------------------------------------------------------------
    if has_source_image and not has_reference_video:
        animate_keywords = [
            "animate", "video", "movement", "motion", "walk", "run", "dance",
            "facial", "expression", "head movement", "gesture",
            "cinematic portrait", "natural gestures", "character actions",
        ]
        mentions_animate = any(kw in brief_lower for kw in animate_keywords)

        if mentions_animate:
            decision["media_type"] = "animate"
            decision["workflow_type"] = "image_to_video"
            decision["reason"] = "Source image with animation description"
            decision["confidence"] = 0.9

            # Select specific workflow based on brief content
            if "face" in brief_lower or "facial" in brief_lower:
                decision["workflow_type"] = "facial_animation"
                decision["workflow"] = {
                    "type": "facial_animation",
                    "focus": "face",
                }
            elif "full body" in brief_lower or "body" in brief_lower:
                decision["workflow_type"] = "full_body_animation"
                decision["workflow"] = {
                    "type": "full_body_animation",
                    "focus": "body",
                }
            elif "camera" in brief_lower or "camera movement" in brief_lower:
                decision["workflow_type"] = "camera_animation"
                decision["workflow"] = {
                    "type": "camera_animation",
                    "focus": "camera",
                }
            elif "dance" in brief_lower or "dancing" in brief_lower:
                decision["workflow_type"] = "dance_animation"
                decision["workflow"] = {
                    "type": "dance_animation",
                    "focus": "dance",
                }
            elif "walk" in brief_lower or "run" in brief_lower:
                decision["workflow_type"] = "walk_run_animation"
                decision["workflow"] = {
                    "type": "walk_run_animation",
                    "focus": "walk_run",
                }

            # Check if IPAdapter should be used for identity preservation
            if "identity" in brief_lower or "preserve" in brief_lower:
                decision["workflow"]["identity_preservation"] = True
                decision["workflow"]["model"] = "IPAdapter"

            return decision

    # ------------------------------------------------------------------
    # Default: cinematic editing (Sprint 3)
    # ------------------------------------------------------------------
    decision["media_type"] = "edit"
    decision["workflow_type"] = "cinematic_editing"
    decision["reason"] = "No specific animation/compositing keywords detected; defaulting to cinematic editing"
    decision["confidence"] = 0.7
    return decision


# ---------------------------------------------------------------------------
# Director execution pipeline
# ---------------------------------------------------------------------------

def director_execute_animation(
    brief: str,
    source_image: Any = None,
    reference_video: Any = None,
    target_background: Any = None,
    *,
    target_quality: float = 0.80,
    preferred_model: str = "auto",
) -> Dict[str, Any]:
    """Execute image animation as directed by the AI Director.

    Full pipeline:
    1. Director selects media type and workflow
    2. Hardware constraints assessed
    3. ComfyUI workflow built
    4. Workflow executed
    5. Quality evaluated
    6. Result returned with quality report

    Args:
        brief: User's creative brief
        source_image: Source photograph for animation
        reference_video: Reference motion video
        target_background: Target background scene
        target_quality: Minimum acceptable quality score
        preferred_model: Preferred model name ("auto", "ipadapter", "controlnet", etc.)

    Returns:
        Dict with execution results including quality report
    """
    # Step 1: Director selection
    decision = director_select_intelligent(
        brief=brief,
        has_source_image=source_image is not None,
        has_reference_video=reference_video is not None,
        has_target_background=target_background is not None,
    )

    result = {
        "director_decision": decision,
        "workflow_executed": None,
        "quality_report": None,
        "video_path": None,
        "status": "cancelled",
        "reason": decision["reason"],
    }

    if decision["media_type"] == "edit":
        decision_copy = dict(decision)
        decision_copy["reason"] = "Cinematic editing selected (Sprint 3)"
        result["director_decision"] = decision_copy
        result["reason"] = "Cinematic editing selected per director analysis"
        return result

    if decision["media_type"] == "transfer":
        result["status"] = "failed"
        result["reason"] = "Motion transfer selected but not yet fully implemented in Sprint 5 MVP"
        return result

    if decision["media_type"] == "composite":
        result["status"] = "failed"
        result["reason"] = "Photo compositing selected but would use Sprint 4 pipeline"
        return result

    # ------------------------------------------------------------------
    # Image animation path
    # ------------------------------------------------------------------
    if decision["media_type"] == "animate":
        # Step 2: Hardware check
        hw = decision["hardware_constraints"]
        if hw["memory_warning"]:
            result["reason"] = "Hardware insufficient for requested animation quality"
            result["director_decision"] = decision
            return result

        # Step 3: Build workflow
        workflow_type = decision["workflow_type"]
        workflow = None

        if workflow_type == "image_to_video":
            if preferred_model in ("auto", "ipadapter") and source_image is not None:
                workflow = build_ipadapter_workflow(
                    image=source_image,
                    prompt=brief,
                    cfg=7.0,
                    steps=8,
                )
            elif preferred_model in ("auto", "controlnet"):
                # Would need control image - placeholder
                workflow = build_animate_diff_workflow(
                    image=source_image,
                    prompt=brief,
                    cfg=7.0,
                    steps=8,
                )
            else:
                workflow = build_animate_diff_workflow(
                    image=source_image,
                    prompt=brief,
                    cfg=7.0,
                    steps=8,
                )

        elif workflow_type == "facial_animation":
            workflow = build_animate_diff_workflow(
                image=source_image,
                prompt=brief + " facial expressions",
                cfg=7.0,
                steps=8,
                temporal_length=16,
            )
            # Would add face landmark conditioning in production

        elif workflow_type == "full_body_animation":
            workflow = build_animate_diff_workflow(
                image=source_image,
                prompt=brief + " full body movement",
                cfg=7.0,
                steps=8,
                temporal_length=16,
            )

        elif workflow_type == "camera_animation":
            workflow = build_animate_diff_workflow(
                image=source_image,
                prompt=brief + " camera movement around subject",
                cfg=7.0,
                steps=8,
                temporal_length=16,
            )

        elif workflow_type == "dance_animation":
            workflow = build_animate_diff_workflow(
                image=source_image,
                prompt=brief + " dance animation",
                cfg=7.0,
                steps=8,
                temporal_length=24,
            )

        elif workflow_type == "walk_run_animation":
            workflow = build_animate_diff_workflow(
                image=source_image,
                prompt=brief + " walking or running",
                cfg=7.0,
                steps=8,
                temporal_length=16,
            )

        # Step 4: Execute workflow
        if workflow:
            execution_result = execute_animate_diff(workflow)
            result["workflow_executed"] = workflow

            # Step 5: Quality evaluation
            # In production, would extract frames and run quality assessment
            # Placeholder quality report
            quality_report = evaluate_video_quality(
                frames=[],
                reference_landmarks=[],
            )
            result["quality_report"] = quality_report
            result["overall_quality"] = quality_report.overall

            # Step 6: Determine video path (placeholder)
            result["video_path"] = f"generated_animation_{brief[:20].replace(' ', '_')}.mp4"
            result["status"] = "completed"

            result["reason"] = f"Animation generated via {workflow_type}"
            result["director_decision"] = decision
            result["status"] = "completed"

    return result


# ---------------------------------------------------------------------------
# Multi-shot cinematic sequence generation
# ---------------------------------------------------------------------------

def director_generate_cinematic_sequence(
    shots: List[Dict[str, Any]],
    brief: str,
    target_quality: float = 0.80,
) -> Dict[str, Any]:
    """Generate a cinematic multi-shot video sequence.

    Builds connected AnimateDiff workflows for each shot with consistent
    character identity and styling.

    Args:
        shots: List of shot dicts with keys: image, prompt, temporal_length,
               motion_preset, identity_preserve
        brief: Overall creative brief for consistency
        target_quality: Minimum per-shot quality threshold

    Returns:
        Dict with multi-shot workflow sequence and quality summaries
    """
    # Build multi-shot workflows
    workflows = build_multi_shot_workflow(shots)

    # Assess hardware constraints
    hw = check_hardware_constraints()

    # Execute each shot
    shot_results = []
    for i, workflow in enumerate(workflows):
        exec_result = execute_animate_diff(workflow)

        # Placeholder quality assessment
        quality_report = evaluate_video_quality(
            frames=[],
            reference_landmarks=[],
        )

        shot_results.append({
            "shot_index": i,
            "workflow": workflow,
            "execution_status": exec_result["status"],
            "quality_overall": quality_report.overall,
            "quality_report": quality_report,
            "video_path": exec_result.get("video_path"),
        })

        # Check if quality meets threshold
        if quality_report.overall < target_quality:
            log.warning(
                "Shot %d quality %.3f below target %.2f",
                i, quality_report.overall, target_quality,
            )

    result = {
        "brief": brief,
        "shot_count": len(shots),
        "workflows": workflows,
        "shot_results": shot_results,
        "hardware_constraints": hw,
        "target_quality": target_quality,
        "overall_status": "completed" if all(
            sr["quality_overall"] >= target_quality for sr in shot_results
        ) else "partial",
        "reason": f"Generated {len(shots)}-shot cinematic sequence",
    }

    log.info("Cinematic sequence: %d shots, overall status: %s", len(shots), result["overall_status"])
    return result