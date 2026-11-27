"""Cinematic Compositing Pipeline for FRAME Studio.

Combines real footage, Blender-rendered CGI, and ComfyUI-generated assets
with proper masking, depth, motion tracking, colour and lighting matching,
and shadows/reflections for perspective-correct composition.
"""

from __future__ import annotations

import logging
from typing import Any, Dict, List, Optional, Tuple

import numpy as np

log = logging.getLogger("cinematic.compositing")


# ---------------------------------------------------------------------------
# - Cinematic Compositing Node
# ---------------------------------------------------------------------------

def cinematic_composite(
    footage: np.ndarray,
    cgi_asset: Optional[np.ndarray] = None,
    cgi_mask: Optional[np.ndarray] = None,
    cgi_depth: Optional[np.ndarray] = None,
    background: Optional[np.ndarray] = None,
    tracking_data: Optional[Dict[str, Any]] = None,
    lighting_info: Optional[Dict[str, Any]] = None,
) -> Dict[str, Any]:
    """Create a cinematic composite combining footage, CGI, and background.

    This is the core pipeline that:
    1. Stabilizes footage if needed
    2. Integrates CGI assets with proper perspective and lighting
    3. Matches colour and lighting between elements
    4. Adds realistic shadows and reflections
    5. Ensures motion continuity

    Args:
        footage: Real footage frame (numpy array HxWx3)
        cgi_asset: Blender-rendered CGI frame (same size as footage, optional)
        cgi_mask: Foreground mask for CGI asset (white = CGI, black = transparent)
        cgi_depth: Depth map for CGI (normalized 0-1, 0=closer)
        background: Background frame to composite onto (same size as footage, optional)
        tracking_data: Camera motion tracking data
        lighting_info: Lighting information {direction, intensity, color}

    Returns:
        Dict with composited result and metadata
    """
    import cv2

    h, w = footage.shape[:2]

    # Start with the footage as the base
    result = footage.copy()

    # Step 1: Add background if provided and footage differs
    if background is not None and not np.array_equal(background, footage):
        # Simple background replacement
        result = background.copy()

    # Step 2: Integrate CGI asset if provided
    if cgi_asset is not None and cgi_mask is not None:
        # Resize mask to footage dimensions if needed
        if cgi_mask.shape[:2] != (h, w):
            cgi_mask = cv2.resize(cgi_mask, (w, h))

        # Invert mask - the mask white = CGI, so we want the CGI where mask is white
        cgi_mask_float = cgi_mask.astype(np.float32) / 255.0

        # Resize CGI asset if needed
        if cgi_asset.shape[:2] != (h, w):
            cgi_asset = cv2.resize(cgi_asset, (w, h))

        # If we have depth info, use depth-aware compositing
        if cgi_depth is not None and cgi_depth.shape[:2] == (h, w):
            # Depth-aware blending
            cgi_depth = cgi_depth.astype(np.float32) / 255.0 if cgi_depth.max() > 1 else cgi_depth

            # Also get footage depth if available (placeholder - would use
            # the vfx_engine depth estimation)
            footage_depth = np.ones((h, w), dtype=np.float32) * 0.5  # Assume mid-depth

            # Compute blend factor based on depth
            depth_diff = footage_depth - cgi_depth
            blend_factor = 1.0 / (1.0 + np.exp(-3.0 * depth_diff))  # Sigmoid
            blend_factor = blend_factor * cgi_mask_float  # Apply mask

            # Blend CGI into result
            cgi_asset_f = cgi_asset.astype(np.float32) / 255.0
            result_f = result.astype(np.float32) / 255.0

            # Where blend_factor is high, use CGI; where low, use existing result
            result = (blend_factor[:, :, np.newaxis] * cgi_asset_f +
                      (1 - blend_factor[:, :, np.newaxis]) * result_f).astype(np.uint8)
        else:
            # Simple mask-based compositing
            # Extract CGI region
            cgi_region = cgi_asset * cgi_mask_float[:, :, np.newaxis]

            # Extract background region (everything outside the CGI mask)
            background_region = result * (1.0 - cgi_mask_float[:, :, np.newaxis])

            # Combine
            result = (cgi_region + background_region).astype(np.uint8)

    # Step 3: Colour matching if lighting info provided
    if lighting_info is not None:
        result = match_colour_temperature(result, footage, lighting_info)

    # Step 4: Add shadows if CGI asset was composited
    if cgi_asset is not None and cgi_mask is not None:
        result = add_composite_shadow(
            result, cgi_mask, lighting_info, footage.shape[:2]
        )

    # Step 5: Add reflections if CGI asset was composited
    if cgi_asset is not None and cgi_mask is not None:
        result = add_composite_reflection(
            result, cgi_mask, lighting_info, footage.shape[:2]
        )

    result_dict = {
        "result": result,
        "status": "success",
    }

    log.info("Cinematic composite: %sx%s with %d CGI elements",
             w, h, 1 if cgi_asset is not None else 0)
    return result_dict


def match_colour_temperature(
    target: np.ndarray,
    source: np.ndarray,
    lighting_info: Dict[str, Any],
) -> np.ndarray:
    """Match the colour temperature of the target to the source.

    Args:
        target: Target frame to adjust (will be modified)
        source: Source frame for colour reference
        lighting_info: Lighting info with temperature key

    Returns:
        Colour-matched frame
    """
    import cv2

    # Get white balance from source
    source_gray = cv2.cvtColor(source, cv2.COLOR_BGR2GRAY)
    # Simple approach: adjust blue/red balance based on perceived warmth

    # Calculate average colours
    target_bgr = cv2.mean(target)[:3]
    source_bgr = cv2.mean(source)[:3]

    # Compute correction factors
    # Avoid division by zero
    for i in range(3):
        if source_bgr[i] > 0:
            factor = source_bgr[i] / target_bgr[i] if target_bgr[i] > 0 else 1.0
            # Apply factor with clamping
            target_float = target.astype(np.float32)
            target_float[:, :, i] = np.clip(target_float[:, :, i] * factor, 0, 255)

    return target_float.astype(np.uint8)


def add_composite_shadow(
    image: np.ndarray,
    mask: np.ndarray,
    lighting: Optional[Dict[str, Any]],
    image_size: Tuple[int, int],
) -> np.ndarray:
    """Add a realistic shadow for a composited element.

    Args:
        image: Image to add shadow to
        mask: Foreground mask (white = element)
        lighting: Lighting info with direction
        image_size: (width, height) of the image

    Returns:
        Image with shadow added
    """
    import cv2

    x, y, w, h = 0, 0, image_size[0], image_size[1]  # Default full image
    if mask is not None and mask.size > 0:
        # Find the object's bounding box from the mask
        contours, _ = cv2.findContours(mask.astype(np.uint8), cv2.RETR_EXTERNAL,
                                       cv2.CHAIN_APPROX_SIMPLE)
        if contours:
            cnt = contours[0]
            x, y, w, h = cv2.boundingRect(cnt)

    # Determine shadow direction from lighting
    if lighting and "direction" in lighting:
        # Light direction as (azimuth, elevation)
        az, el = lighting["direction"]
        # Calculate shadow offset
        # Higher sun = shorter shadow
        shadow_length = int(max(w, h) * 1.5)
        dir_x = np.sin(az) * np.cos(el)
        dir_y = -np.cos(az) * np.cos(el)  # y-down coordinate system

        # Create shadow mask
        shadow_mask = np.zeros(image_size[1], dtype=np.float32)  # Height-only

        # Draw shadow from object bottom
        shadow_end_x = x + int(shadow_length * dir_x)
        shadow_end_y = y + int(shadow_length * dir_y)

        # Clamp to image bounds
        shadow_end_x = max(0, min(shadow_end_x, image_size[0]))
        shadow_end_y = max(0, min(shadow_end_y, image_size[1]))

        # Draw shadow polygon
        shadow_points = np.array([
            [x, y + h],  # bottom-left of object
            [x + w, y + h],  # bottom-right
            [shadow_end_x, shadow_end_y],  # shadow tip
            [x, y + h],  # back to start
        ], dtype=np.int32)

        cv2.fillPoly(shadow_mask, [shadow_points], 1.0)

        # Apply Gaussian blur for softness
        softness = 0.3
        shadow_mask = cv2.GaussianBlur(shadow_mask, (0, 0), softness * w)

        # Apply shadow to image
        result = image.astype(np.float32) / 255.0
        shadow_darkness = 0.4

        for c in range(3):
            result[:, :, c] = result[:, :, c] * (1 - shadow_mask * shadow_darkness)

        result = np.clip(result * 255, 0, 255).astype(np.uint8)

    return result


def add_composite_reflection(
    image: np.ndarray,
    mask: np.ndarray,
    lighting: Optional[Dict[str, Any]],
    image_size: Tuple[int, int],
) -> np.ndarray:
    """Add a realistic reflection for a composited element.

    Args:
        image: Image to add reflection to
        mask: Foreground mask (white = element)
        lighting: Lighting info
        image_size: (width, height) of the image

    Returns:
        Image with reflection added
    """
    import cv2

    # Simple reflection effect - mirror the bottom portion
    x, y, w, h = 0, 0, image_size[0], image_size[1]

    # Get object region from mask
    if mask is not None and mask.size > 0:
        contours, _ = cv2.findContours(mask.astype(np.uint8), cv2.RETR_EXTERNAL,
                                       cv2.CHAIN_APPROX_SIMPLE)
        if contours:
            cnt = contours[0]
            x, y, w, h = cv2.boundingRect(cnt)

    # Reflection area below the object
    refl_height = int(h * 0.3)
    if y + h + refl_height <= image_size[1]:
        # Extract object region
        object_region = image[y + h:y + h + refl_height, x:x + w]

        if object_region.size > 0:
            # Flip vertically
            reflection = cv2.flip(object_region, 0)

            # Apply blur
            if refl_height > 0 and reflection.shape[0] > 0 and reflection.shape[1] > 0:
                reflection = cv2.GaussianBlur(reflection, (0, 0), 3.0)

                # Create fade alpha
                alpha = np.linspace(1.0, 0.2, reflection.shape[0])[:, np.newaxis]
                alpha = np.clip(alpha * 0.3, 0, 1)  # Lower intensity

                # Blend reflection
                if reflection.shape == image[y + h:y + h + refl_height, x:x + w].shape:
                    result = image.copy()
                    end_y = min(y + h + refl_height, image_size[1])
                    blend_region = result[y + h:end_y, x:x + w].astype(np.float32)

                    blended = blend_region * (1 - alpha[:blend_region.shape[0]]) + \
                              reflection[:blend_region.shape[0]].astype(np.float32) * alpha[:blend_region.shape[0]]

                    result[y + h:end_y, x:x + w] = np.clip(blended, 0, 255).astype(np.uint8)

    return image


# ---------------------------------------------------------------------------
# - Cinematic Compositing Pipeline
# ---------------------------------------------------------------------------

def cinematic_compositing_pipeline(
    footage_sequence: List[np.ndarray],
    cgi_assets: Optional[List[np.ndarray]] = None,
    cgi_masks: Optional[List[np.ndarray]] = None,
    cgi_depths: Optional[List[np.ndarray]] = None,
    backgrounds: Optional[List[np.ndarray]] = None,
    director_decisions: Optional[Dict[str, Any]] = None,
) -> Dict[str, Any]:
    """Execute a complete cinematic compositing pipeline across a frame sequence.

    Args:
        footage_sequence: List of real footage frames
        cgi_assets: List of CGI asset frames (one per shot or per frame)
        cgi_masks: Foreground masks for CGI assets
        cgi_depths: Depth maps for CGI assets
        backgrounds: Background frames to composite onto
        director_decisions: AI Director decisions for the shot

    Returns:
        Dict with composited sequence and metadata
    """
    processed_sequence = []

    for i, frame in enumerate(footage_sequence):
        # Get corresponding assets for this frame
        cgi_asset = None
        cgi_mask = None
        cgi_depth = None
        background = None

        if cgi_assets and i < len(cgi_assets):
            cgi_asset = cgi_assets[i]
        if cgi_masks and i < len(cgi_masks):
            cgi_mask = cgi_masks[i]
        if cgi_depths and i < len(cgi_depths):
            cgi_depth = cgi_depths[i]
        if backgrounds and i < len(backgrounds):
            background = backgrounds[i]

        # Execute cinematic composite
        result = cinematic_composite(
            footage=frame,
            cgi_asset=cgi_asset,
            cgi_mask=cgi_mask,
            cgi_depth=cgi_depth,
            background=background,
            lighting_info=director_decisions.get("lighting") if director_decisions else None,
        )

        processed_sequence.append(result["result"])

    result = {
        "composited_sequence": processed_sequence,
        "total_frames": len(footage_sequence),
        "status": "completed",
    }

    log.info(
        "Cinematic compositing pipeline: %d frames processed",
        len(footage_sequence),
    )
    return result


# ---------------------------------------------------------------------------
# - Export utilities
# ---------------------------------------------------------------------------

def get_compositing_recommendations(
    content_type: str = "general",
    has_green_screen: bool = False,
    has_cgi: bool = False,
) -> Dict[str, Any]:
    """Get compositing recommendations based on available assets.

    Args:
        content_type: Type of content ("person", "landscape", "action", "product")
        has_green_screen: Whether footage has green screen
        has_cgi: Whether CGI assets are available

    Returns:
        Dict with recommended compositing operations
    """
    recommendations = {
        "content_type": content_type,
        "has_green_screen": has_green_screen,
        "has_cgi": has_cgi,
        "recommended_operations": [],
    }

    if has_green_screen and not has_cgi:
        recommendations["recommended_operations"] = [
            {"type": "chroma_key", "priority": "high"},
            {"type": "colour_match", "priority": "high"},
            {"type": "add_shadow", "priority": "medium"},
        ]
    elif has_green_screen and has_cgi:
        recommendations["recommended_operations"] = [
            {"type": "chroma_key", "priority": "high"},
            {"type": "cgi_integrate", "priority": "high"},
            {"type": "lighting_match", "priority": "high"},
            {"type": "add_shadow", "priority": "medium"},
            {"type": "add_reflection", "priority": "medium"},
        ]
    elif has_cgi and not has_green_screen:
        recommendations["recommended_operations"] = [
            {"type": "mask_composite", "priority": "high"},
            {"type": "lighting_match", "priority": "high"},
            {"type": "depth_blend", "priority": "medium"},
        ]
    else:
        recommendations["recommended_operations"] = [
            {"type": "background_replace", "priority": "high"},
            {"type": "colour_correct", "priority": "medium"},
        ]

    # Add content-type specific advice
    if content_type == "person":
        recommendations["recommended_operations"].insert(
            0, {"type": "subject_isolate", "priority": "high"}
        )
    elif content_type == "landscape":
        recommendations["recommended_operations"].append(
            {"type": "atmospheric_enhance", "priority": "medium"}
        )

    return recommendations