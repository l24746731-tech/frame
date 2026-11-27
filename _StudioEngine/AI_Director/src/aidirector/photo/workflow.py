"""Photorealistic photo editing and compositing workflow.

Integrates subject extraction, scene matching, compositing, and quality evaluation
into a complete pipeline for placing people from one photograph into another.
"""

from __future__ import annotations

import logging
from typing import Any, Dict, List, Optional, Tuple

from ..photo.extraction import extract_persons_from_image, extract_multi_subject_clipseg
from ..photo.compositing import (
    composite_subject, analyse_lighting, analyse_colour_profile,
    generate_contact_shadow, generate_cast_shadow,
    match_colour_temperature, match_colour_balance,
)
from ..photo.scene_matching import analyze_scene, recommend_placement, SceneAnalysis
from ..photo.quality import evaluate_composite_quality, QualityDimensions, generate_quality_report, identify_quality_issues

log = logging.getLogger("photo.workflow")

# ---------------------------------------------------------------------------
# Photo editing result container
# ---------------------------------------------------------------------------

class PhotoEditResult:
    """Container for photo editing results with traceability."""
    
    def __init__(
        self,
        original_source: Any,      # Original source image
        original_background: Any,  # Original background image
        subject_mask: Any,         # Final segmentation mask
        composite_image: Any,      # Final composited image
        shadow_layer: Any,         # Generated shadow
        placement: Tuple[float, float],  # Normalized (x, y) placement
        scaling: Tuple[float, float],   # (width_scale, height_scale)
        quality_dims: QualityDimensions,  # Quality evaluation
        quality_report: Dict[str, Any],   # Human-readable report
        traceability: Dict[str, Any],   # Source-to-output mapping
    ):
        self.original_source = original_source
        self.original_background = original_background
        self.subject_mask = subject_mask
        self.composite_image = composite_image
        self.shadow_layer = shadow_layer
        self.placement = placement
        self.scaling = scaling
        self.quality_dims = quality_dims
        self.quality_report = quality_report
        self.traceability = traceability


# ---------------------------------------------------------------------------
# Main photo editing workflow
# ---------------------------------------------------------------------------

def edit_photo_composite(
    source_image: Any,              # Photo containing person(s)
    background_image: Any,          # Target background photo
    *,
    subject_prompt: str = "person",
    subject_threshold: float = 0.5,
    generate_shadows: bool = True,
    placement_style: str = "auto",  # "auto", "rule_of_thirds", "center"
    quality_target: float = 0.80,   # Target quality threshold
) -> PhotoEditResult:
    """Complete photorealistic photo compositing workflow.
    
    Pipeline:
    1. Analyze both images
    2. Extract subject from source
    3. Analyze destination scene
    4. Determine optimal placement
    5. Composite with lighting/colour matching
    6. Generate shadows
    7. Evaluate quality
    8. Return result with full traceability
    
    Args:
        source_image: Photo containing person to extract
        background_image: Target background photograph
        subject_prompt: Text prompt for subject segmentation
        subject_threshold: Segmentation threshold (0.0-1.0)
        generate_shadows: Whether to generate shadows
        placement_style: "auto", "rule_of_thirds", or "center"
        quality_target: Minimum acceptable quality score
    
    Returns:
        PhotoEditResult with composite and full quality assessment
    """
    log.info("=== Starting photorealistic photo composite ===")
    log.info("Source: person extraction from photograph")
    log.info("Background: destination photographic environment")
    
    # ---- Step 1: Analyze source image ----
    source_analysis = extract_persons_from_image(
        source_image, subject_prompt, subject_threshold,
    )
    log.info("Step 1: Extracted subject - %d person(s)", 
             source_analysis.get("num_persons", 1))
    
    # ---- Step 2: Analyze background scene ----
    scene_analysis = analyze_scene(background_image)
    log.info("Step 2: Scene analysis - horizon: %.2f, lighting: %.0fK",
             scene_analysis.horizon_position, scene_analysis.light_direction[0])
    
    # ---- Step 2b: Generate placement suggestions ----
    subject_scale = source_analysis.get("mask") is not None  # placeholder
    placement_rec = recommend_placement(
        {"scale": subject_scale, "prompt": subject_prompt},
        scene_analysis,
        background_image.width if hasattr(background_image, 'width') else 1920,
        background_image.height if hasattr(background_image, 'height') else 1080,
    )
    placement = placement_rec["placement"]
    log.info("Step 3: Placement recommended: (%.2f, %.2f)", *placement)
    
    # ---- Step 4: Composite subject onto background ----
    # Extract the subject with mask
    mask = source_analysis.get("mask")
    segmented = source_analysis.get("segmented")
    
    if mask is None or segmented is None:
        raise ValueError("Subject extraction failed - no mask generated")
    
    # Analyze lighting from both images
    sub_lighting = analyse_lighting(source_image)
    tgt_lighting = analyse_lighting(background_image)
    target_profile = analyse_colour_profile(background_image)
    
    # Composite the subject
    composite_result = composite_subject(
        subject_image=segmented,
        subject_mask=mask,
        background_image=background_image,
        subject_lighting=sub_lighting,
        target_lighting=tgt_lighting,
        target_profile=target_profile,
        placement=placement,
        generate_shadows=generate_shadows,
    )
    
    # ---- Step 5: Quality evaluation ----
    dims = evaluate_composite_quality(
        composite_result["composite"],
        mask,
        background_image,
        source_image,  # subject original
        shadows=result.get("shadow", []) if 'result' in dir() else None,
        subject_lighting=sub_lighting,
        target_lighting=tgt_lighting,
    )
    
    # Generate quality report
    report = generate_quality_report(dims)
    
    # Identify any issues
    issues = identify_quality_issues(dims)
    
    # Compute scaling based on placement and subject size
    # (placeholder - in production would compute from actual dimensions)
    scaling = (1.0, 1.0)
    
    # Build traceability map
    traceability = {
        "source_image_analyzed": True,
        "background_image_analyzed": True,
        "subject_prompt_used": subject_prompt,
        "placement_style": placement_style,
        "quality_target_met": dims.overall >= quality_target,
    }
    
    # Build and return result
    result = PhotoEditResult(
        original_source=source_image,
        original_background=background_image,
        subject_mask=mask,
        composite_image=result["composite"],
        shadow_layer=result.get("shadow"),
        placement=placement,
        scaling=scaling,
        quality_dims=dims,
        quality_report=report,
        traceability=traceability,
    )
    
    # Log quality assessment
    log.info("=== Composite quality: %.3f (%s) ===", 
             dims.overall, report["grade"])
    log.info("Strengths: %s", ", ".join(report.get("strengths", [])))
    log.info("Weaknesses: %s", ", ".join(report.get("weaknesses", [])))
    log.info("Recommendations: %s", ", ".join(report.get("recommendations", [])))
    log.info("Issues: %s", ", ".join(issues) if issues else "None")
    
    if issues and dims.overall < quality_target:
        log.warning("Quality below target (%.2f < %.2f)", dims.overall, quality_target)
    
    log.info("=== Photo composite complete ===")
    return result


# ---------------------------------------------------------------------------
# Batch/auto workflow
# ---------------------------------------------------------------------------

def auto_composite_from_brief(
    brief: str,
    source_images: List[Any],
    background_images: List[Any],
) -> List[PhotoEditResult]:
    """Auto-composite from a natural language brief.

    Uses the brief to determine:
    - Subject prompts
    - Placement style
    - Quality expectations
    - Shadow generation

    Args:
        brief: Natural language brief (e.g., "person in winter coat into snowy landscape")
        source_images: List of source photos with people
        background_images: List of target backgrounds

    Returns:
        List of PhotoEditResult objects
    """
    results = []
    
    # Parse brief for subject prompts
    brief_lower = brief.lower()
    if "person" in brief_lower:
        subject_prompt = "person"
    elif "man" in brief_lower:
        subject_prompt = "man"
    elif "woman" in brief_lower:
        subject_prompt = "woman"
    elif "people" in brief_lower:
        subject_prompt = "people"
    else:
        subject_prompt = "person"
    
    # Determine placement style
    if "portrait" in brief_lower or "center" in brief_lower:
        placement_style = "center"
    elif "action" in brief_lower or "dynamic" in brief_lower:
        placement_style = "rule_of_thirds"
    else:
        placement_style = "auto"
    
    # Process pairs (source, background)
    n_pairs = min(len(source_images), len(background_images))
    for i in range(n_pairs):
        try:
            result = edit_photo_composite(
                source_images[i],
                background_images[i],
                subject_prompt=subject_prompt,
                placement_style=placement_style,
            )
            results.append(result)
        except Exception as e:
            log.error("Failed composite pair %d: %s", i, e)
    
    log.info("Auto-composite from brief: %d/%d pairs successful", 
             len(results), n_pairs)
    return results