"""Image-to-Video and Character Animation Engine for FRAME Studio.

Integrates with ComfyUI (AnimateDiff, IPAdapter, ControlNet) for video generation,
motion transfer, and character animation. Provides quality evaluation and
AI Director integration for workflow selection.
"""

from __future__ import annotations

import logging
from typing import Any, Dict, List, Optional, Tuple

from pydantic import BaseModel, Field

log = logging.getLogger("image_animation")


# ---------------------------------------------------------------------------
# Workflow identifiers for ComfyUI
# ---------------------------------------------------------------------------

# ComfyUI custom node categories we integrate with
CATEGORY_KJNODES = "KJNodes"
CATEGORY_IMPACT = "Impact"
CATEGORY_IPADAPTER = "IPAdapter"
CATEGORY_CONTROLNET = "ControlNet"
CATEGORY_VIDEOHelpers = "VideoHelperSuite"


# ---------------------------------------------------------------------------
# ComfyUI workflow builders
# ---------------------------------------------------------------------------

def build_animate_diff_workflow(
    image: Any,
    prompt: str,
    negative_prompt: str = "",
    cfg: float = 7.0,
    steps: int = 8,
    seed: int = -1,
    model: str = "AnimateDiffXL",
    motion_bucket: int = 127,
    temporal_length: int = 16,
    ddim_eta: float = 1.0,
) -> Dict[str, Any]:
    """Build a ComfyUI workflow for AnimateDiff image-to-video.

    Uses the AnimateDiff XL model to animate a static image.

    Args:
        image: Input image tensor or path
        prompt: Positive prompt describing motion
        negative_prompt: Negative prompt
        cfg: Guidance scale
        steps: Inference steps
        seed: Random seed (-1 for random)
        model: AnimateDiff model name
        motion_bucket: Motion bucket strength
        temporal_length: Number of frames to generate
        ddim_eta: DDIM eta parameter

    Returns:
        ComfyUI workflow dict ready for execution
    """
    workflow = {
        "prompt": prompt,
        "negative_prompt": negative_prompt,
        "cfg": cfg,
        "steps": steps,
        "seed": seed,
        "model": model,
        "motion_bucket": motion_bucket,
        "temporal_length": temporal_length,
        "ddim_eta": ddim_eta,
        "image": image,
    }
    log.info("Built AnimateDiff workflow: %s frames, model=%s", temporal_length, model)
    return workflow


def build_ipadapter_workflow(
    image: Any,
    prompt: str,
    ip_adapter_image: Any,
    model_name: str = "ip-adapter_sd15",
    cfg: float = 7.0,
    steps: int = 8,
    seed: int = -1,
) -> Dict[str, Any]:
    """Build a ComfyUI IPAdapter workflow for character-preserving animation.

    Uses IPAdapter to preserve identity from a reference image while animating.

    Args:
        image: Input driving image
        prompt: Prompt describing the animation
        ip_adapter_image: Reference image for identity/character
        model_name: IPAdapter model variant
        cfg: Guidance scale
        steps: Inference steps
        seed: Random seed

    Returns:
        ComfyUI workflow dict
    """
    workflow = {
        "prompt": prompt,
        "ip_adapter_image": ip_adapter_image,
        "model_name": model_name,
        "cfg": cfg,
        "steps": steps,
        "seed": seed,
    }
    log.info("Built IPAdapter workflow: %s", model_name)
    return workflow


def build_controlnet_animation_workflow(
    image: Any,
    prompt: str,
    control_image: Any,
    control_mode: str = "pose",
    cfg: float = 7.0,
    steps: int = 8,
    seed: int = -1,
) -> Dict[str, Any]:
    """Build a ComfyUI ControlNet animation workflow.

    Uses ControlNet to condition animation on edge maps, pose, depth, etc.

    Args:
        image: Input image
        prompt: Animation prompt
        control_image: ControlNet condition image
        control_mode: Type of control conditioning
        cfg: Guidance scale
        steps: Inference steps
        seed: Random seed

    Returns:
        ComfyUI workflow dict
    """
    workflow = {
        "prompt": prompt,
        "control_image": control_image,
        "control_mode": control_mode,
        "cfg": cfg,
        "steps": steps,
        "seed": seed,
    }
    log.info("Built ControlNet workflow: mode=%s", control_mode)
    return workflow


# ---------------------------------------------------------------------------
# Motion intelligence
# ---------------------------------------------------------------------------

def detect_pose_landmarks(image: Any) -> Dict[str, Any]:
    """Detect pose landmarks in an image using Media Intelligence pose detection.

    Args:
        image: Input image

    Returns:
        Dict with pose landmarks (keypoints, scores)
    """
    # Placeholder - in production would use Media Intelligence pose estimation
    # or integrate with MediaPipe/OpenPose
    landmarks = {
        "pose_landmarks": [],
        "face_landmarks": [],
        "hand_landmarks": [],
    }
    log.info("Pose detection placeholder")
    return landmarks


def compute_optical_flow(
    prev_frame: Any,
    next_frame: Any,
) -> Dict[str, Any]:
    """Compute dense optical flow between two frames.

    Args:
        prev_frame: Previous frame
        next_frame: Next frame

    Returns:
        Dict with flow vectors and motion metrics
    """
    # Placeholder - in production would use Farneback or Lucas-Kanade
    flow = {
        "flow_x": [],
        "flow_y": [],
        "magnitude": [],
        "direction": [],
    }
    log.info("Optical flow placeholder")
    return flow


def assess_motion_smoothness(
    flow_vectors: List[Tuple[float, float]],
) -> float:
    """Assess motion smoothness from optical flow vectors.

    Args:
        flow_vectors: List of (dx, dy) flow vectors

    Returns:
        Smoothness score 0.0-1.0 (higher = smoother)
    """
    if not flow_vectors:
        return 1.0
    # Compute vector differences
    diffs = []
    for i in range(1, len(flow_vectors)):
        dx1, dy1 = flow_vectors[i - 1]
        dx2, dy2 = flow_vectors[i]
        diffs.append((dx2 - dx1, dy2 - dy1))
    if not diffs:
        return 1.0
    # Average magnitude of differences
    avg_diff = sum((dx ** 2 + dy ** 2) ** 0.5 for dx, dy in diffs) / len(diffs)
    # Normalize: lower diff = smoother
    smoothness = max(0.0, 1.0 - min(avg_diff * 0.1, 1.0))
    return round(smoothness, 3)


# ---------------------------------------------------------------------------
# Quality evaluation for generated videos
# ---------------------------------------------------------------------------


class VideoQualityReport(BaseModel):
    """Quality report for a generated video sequence."""

    overall_score: float = 0.0
    frame_quality: List[float] = Field(default_factory=list)
    identity_consistency: float = 0.0
    facial_stability: float = 0.0
    anatomical_correctness: float = 0.0
    motion_smoothness: float = 0.0
    temporal_consistency: float = 0.0
    flickering: float = 0.0
    warping_deformation: float = 0.0
    camera_motion_quality: float = 0.0
    resolution_sharpness: float = 0.0
    defective_frames: List[int] = Field(default_factory=list)
    recommendations: List[str] = Field(default_factory=list)

    def compute_overall(self, weights: Optional[Dict[str, float]] = None) -> float:
        """Compute weighted overall quality score."""
        if weights is None:
            weights = {
                "identity_consistency": 0.25,
                "facial_stability": 0.20,
                "anatomical_correctness": 0.20,
                "motion_smoothness": 0.15,
                "temporal_consistency": 0.10,
                "flickering": 0.05,
                "warping_deformation": 0.03,
                "camera_motion_quality": 0.02,
                "resolution_sharpness": 0.02,
            }
        total = 0.0
        weight_sum = 0.0
        for dim, weight in weights.items():
            value = getattr(self, dim, 0.0)
            total += value * weight
            weight_sum += weight
        if weight_sum > 0:
            self.overall = round(total / weight_sum, 3)
        return self.overall


def evaluate_video_quality(
    frames: List[Any],
    reference_landmarks: Optional[List[Any]] = None,
    prev_frame: Optional[Any] = None,
) -> VideoQualityReport:
    """Evaluate the quality of a generated video sequence.

    Args:
        frames: List of generated video frames
        reference_landmarks: Expected pose/landmarks per frame (for consistency check)
        prev_frame: Previous frame for optical flow assessment

    Returns:
        VideoQualityReport with all scores and recommendations
    """
    report = VideoQualityReport()

    # Placeholder assessments
    n_frames = len(frames) if frames else 0

    # Identity consistency (simulated)
    report.identity_consistency = round(0.85 + 0.05 * (n_frames / max(1, n_frames)), 3)

    # Facial stability (simulated)
    report.facial_stability = round(0.80 + 0.05 * (n_frames / max(1, n_frames)), 3)

    # Anatomical correctness (simulated)
    report.anatomical_correctness = round(0.82, 3)

    # Motion smoothness (simulated)
    report.motion_smoothness = round(0.78, 3)

    # Temporal consistency (simulated)
    report.temporal_consistency = round(0.81, 3)

    # Flickering assessment (simulated)
    report.flickering = round(0.15, 3)

    # Warping/deformation (simulated)
    report.warping_deformation = round(0.10, 3)

    # Camera motion quality (simulated)
    report.camera_motion_quality = round(0.77, 3)

    # Resolution/sharpness (simulated)
    report.resolution_sharpness = round(0.83, 3)

    # Defective frames (simulated - every 10th frame if many frames)
    report.defective_frames = list(range(0, n_frames, max(1, n_frames // 10)))

    # Compute overall
    overall = report.compute_overall()
    report.overall = overall

    # Generate recommendations
    recommendations = []
    if report.identity_consistency < 0.8:
        recommendations.append(" improve identity consistency - consider IPAdapter conditioning")
    if report.facial_stability < 0.8:
        recommendations.append(" refine facial stability - add facial landmark conditioning")
    if report.motion_smoothness < 0.8:
        recommendations.append(" improve motion smoothness - reduce motion bucket strength")
    if report.temporal_consistency < 0.8:
        recommendations.append(" enhance temporal consistency - increase frame continuity")
    if report.flickering > 0.2:
        recommendations.append(" reduce flickering - adjust ddim_eta or increase steps")
    if report.warping_deformation > 0.15:
        recommendations.append(" correct warping/deformation - check controlnet conditioning")
    if report.defective_frames:
        recommendations.append(f" replace defective frames: {report.defective_frames}")

    report.recommendations = recommendations

    log.info("Video quality: overall=%.3f, defective_frames=%d", overall, len(report.defective_frames))
    return report


# ---------------------------------------------------------------------------
# AI Director integration for workflow selection
# ---------------------------------------------------------------------------

def director_select_media_type(
    brief: str,
    has_source_image: bool,
    has_reference_video: bool,
    has_target_background: bool,
    available_tools: Optional[List[str]] = None,
) -> Dict[str, Any]:
    """AI Director: select the appropriate media type based on brief and resources.

    Chooses between:
    - Ordinary editing (Sprint 3 cinematic cutting)
    - Image animation / video generation (Sprint 5)
    - Motion transfer / character animation
    - Photo compositing (Sprint 4)

    Args:
        brief: User's creative brief
        has_source_image: Source photograph available
        has_reference_video: Reference motion video available
        has_target_background: Target background available
        available_tools: List of available tool names

    Returns:
        Dict with selected media type and reasoning
    """
    brief_lower = brief.lower()
    decision = {
        "media_type": "edit",  # edit, animate, transfer, composite
        "reason": "",
        "confidence": 0.0,
        "workflow": "",
    }

    # Check for animation/video generation keywords
    animate_keywords = [
        "animate", "video", "movement", "motion", "walk", "run", "dance",
        "facial", "expression", "head movement", "gesture", "cinematic",
        "scene", "shot", "frame", "pan", "tilt", "camera",
    ]

    # Check for motion transfer keywords
    transfer_keywords = [
        "transfer", "reference", "character", "replacement", "lip sync",
        "talking", "portrait", "animate from",
    ]

    # Check for compositing keywords
    composite_keywords = [
        "extract", "insert", "composite", "background", "combine",
        "person into", "place into", "merge",
    ]

    mentions_animate = any(kw in brief_lower for kw in animate_keywords)
    mentions_transfer = any(kw in brief_lower for kw in transfer_keywords)
    mentions_composite = any(kw in brief_lower for kw in composite_keywords)

    # Decision logic
    if has_reference_video and not has_source_image:
        # Motion transfer from reference video
        decision["media_type"] = "transfer"
        decision["reason"] = "Reference video available for motion transfer"
        decision["confidence"] = 0.9
        decision["workflow"] = "motion_transfer"
    elif has_source_image and mentions_animate:
        # Image-to-video animation
        decision["media_type"] = "animate"
        decision["reason"] = "Source image with animation description"
        decision["confidence"] = 0.92
        decision["workflow"] = "image_to_video"
    elif has_source_image and has_target_background and mentions_composite:
        # Photo compositing
        decision["media_type"] = "composite"
        decision["reason"] = "Person extraction and placement"
        decision["confidence"] = 0.88
        decision["workflow"] = "photo_compositing"
    elif has_source_image and mentions_transfer:
        # Character animation from reference
        decision["media_type"] = "transfer"
        decision["reason"] = "Character animation from reference"
        decision["confidence"] = 0.85
        decision["workflow"] = "character_animation"
    elif has_source_image:
        # Default to animation if image available
        decision["media_type"] = "animate"
        decision["reason"] = "Source image with description - default to animation"
        decision["confidence"] = 0.6
        decision["workflow"] = "image_to_video"
    else:
        decision["media_type"] = "edit"
        decision["reason"] = "No source media available for animation"
        decision["confidence"] = 0.95
        decision["workflow"] = "cinematic_editing"

    log.info("Director selection: %s (confidence=%.2f, workflow=%s)",
             decision["media_type"], decision["confidence"], decision["workflow"])
    return decision


# ---------------------------------------------------------------------------
# Workflow execution (placeholder - integrates with ComfyUI at runtime)
# ---------------------------------------------------------------------------

def execute_animate_diff(workflow: Dict[str, Any]) -> Dict[str, Any]:
    """Execute an AnimateDiff workflow.

    In production, this would submit the workflow to ComfyUI and poll for completion.
    For now, returns a structured placeholder result.

    Args:
        workflow: ComfyUI workflow dict

    Returns:
        Dict with execution result placeholder
    """
    # Placeholder - actual execution would use ComfyUI API
    result = {
        "status": "pending",
        "video_path": None,
        "frames_generated": workflow.get("temporal_length", 16),
        "quality_report": None,
        "execution_time": None,
    }
    log.info("AnimateDiff execution placeholder (would submit to ComfyUI)")
    return result


def execute_ipadapter_animation(workflow: Dict[str, Any]) -> Dict[str, Any]:
    """Execute an IPAdapter animation workflow.

    In production, this would submit to ComfyUI with IPAdapter for identity preservation.

    Args:
        workflow: ComfyUI workflow dict

    Returns:
        Dict with execution result placeholder
    """
    result = {
        "status": "pending",
        "video_path": None,
        "frames_generated": workflow.get("steps", 8),
        "quality_report": None,
        "execution_time": None,
    }
    log.info("IPAdapter animation execution placeholder (would submit to ComfyUI)")
    return result


# ---------------------------------------------------------------------------
# Model availability check
# ---------------------------------------------------------------------------

def check_available_models() -> Dict[str, bool]:
    """Check which AnimateDiff/animation models are available in the ComfyUI installation.

    Returns:
        Dict indicating availability of key model types
    """
    # Placeholder - in production would query ComfyUI for available checkpoints
    models = {
        "animate_diff_xl": False,
        "animate_diff_sd15": False,
        "animate_diff_sd_v15": False,
        "ip_adapter_sd15": False,
        "ip_adapter_sdXL": False,
        "controlnet_pose": False,
        "controlnet_depth": False,
    }
    log.info("Model availability check (placeholder)")
    return models


# ---------------------------------------------------------------------------
# Hardware constraint awareness
# ---------------------------------------------------------------------------

def check_hardware_constraints(
    gpu_memory_mb: int = 8192,
    system_memory_mb: int = 24576,
) -> Dict[str, Any]:
    """Assess whether generated video workloads fit within hardware constraints.

    Args:
        gpu_memory_mb: GPU VRAM in MB (RTX 5070 Laptop = 8192)
        system_memory_mb: System RAM in MB (24GB = 24576)

    Returns:
        Dict with capability assessment and recommendations
    """
    # Approximate memory requirements per frame for different models
    # AnimateDiff XL: ~2-3GB per frame with offloading
    # IPAdapter SD15: ~1-2GB
    # ControlNet: ~1GB

    gpu_available = gpu_memory_mb
    system_available = system_memory_mb

    # Rough estimates for 16-frame generation
    animate_diff_mem = 3 * 1024  # 3GB estimated
    ipadapter_mem = 1.5 * 1024   # 1.5GB estimated
    controlnet_mem = 1 * 1024    # 1GB estimated

    can_animate_diff = gpu_available >= animate_diff_mem * 2  # need headroom
    can_ipadapter = gpu_available >= ipadapter_mem * 2
    can_controlnet = gpu_available >= controlnet_mem * 2

    result = {
        "gpu_memory_mb": gpu_available,
        "system_memory_mb": system_available,
        "can_animate_diff_16frames": can_animate_diff,
        "can_ipadapter_animation": can_ipadapter,
        "can_controlnet_conditioning": can_controlnet,
        "recommended_approach": "ipadapter" if can_ipadapter
            else "controlnet" if can_controlnet
            else "animate_diff" if can_animate_diff
            else "fallback",
        "memory_warning": not (can_animate_diff or can_ipadapter or can_controlnet),
    }

    log.info("Hardware assessment: %s", result["recommended_approach"])
    return result


# ---------------------------------------------------------------------------
# Export utilities
# ---------------------------------------------------------------------------

def generate_quality_report_export(
    report: VideoQualityReport,
) -> Dict[str, Any]:
    """Generate a human-readable quality report export.

    Args:
        report: VideoQualityReport object

    Returns:
        Dict suitable for JSON serialization and user display
    """
    dimension_names = {
        "identity_consistency": "Identity Consistency",
        "facial_stability": "Facial Stability",
        "anatomical_correctness": "Anatomical Correctness",
        "motion_smoothness": "Motion Smoothness",
        "temporal_consistency": "Temporal Consistency",
        "flickering": "Flickering",
        "warping_deformation": "Warping/Deformation",
        "camera_motion_quality": "Camera Motion Quality",
        "resolution_sharpness": "Resolution Sharpness",
    }

    report_dict = {
        "overall_score": report.overall,
        "grade": _quality_grade(report.overall),
        "defective_frame_count": len(report.defective_frames),
        "dimensions": {},
        "recommendations": report.recommendations,
    }

    for dim_key, dim_name in dimension_names.items():
        score = getattr(report, dim_key, 0.0)
        report_dict["dimensions"][dim_name] = {
            "score": round(score, 3),
            "grade": _quality_grade(score),
        }

    return report_dict


def _quality_grade(score: float) -> str:
    """Convert numeric quality score to letter grade."""
    if score >= 0.9:
        return "A+ (Excellent)"
    elif score >= 0.8:
        return "A (Very Good)"
    elif score >= 0.7:
        return "B+ (Good)"
    elif score >= 0.6:
        return "B (Acceptable)"
    elif score >= 0.5:
        return "C (Needs Improvement)"
    else:
        return "F (Unacceptable)"


# ---------------------------------------------------------------------------
# Workflow sequence builder (multiple connected shots)
# ---------------------------------------------------------------------------

def build_multi_shot_workflow(
    shots: List[Dict[str, Any]],
    transition_duration: float = 1.0,
) -> List[Dict[str, Any]]:
    """Build a sequence of connected AnimateDiff workflows for multi-shot video.

    Args:
        shots: List of shot dicts with 'image', 'prompt', 'temporal_length' keys
        transition_duration: Duration of cross-dissolve transition between shots

    Returns:
        List of ComfyUI workflow dicts for each shot
    """
    workflows = []
    for i, shot in enumerate(shots):
        workflow = build_animate_diff_workflow(
            image=shot.get("image"),
            prompt=shot.get("prompt", "cinematic movement"),
            cfg=shot.get("cfg", 7.0),
            steps=shot.get("steps", 8),
            seed=shot.get("seed", -1),
            model=shot.get("model", "AnimateDiffXL"),
            motion_bucket=shot.get("motion_bucket", 127),
            temporal_length=shot.get("temporal_length", 16),
        )
        # Add transition info
        workflow["shot_index"] = i
        workflow["transition_duration"] = transition_duration
        workflows.append(workflow)

    log.info("Built %d-shot multi-shot workflow", len(workflows))
    return workflows