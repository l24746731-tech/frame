"""Intelligent aspect-ratio conversion for cinematography.

Supports converting between common cinematic ratios (9:16, 16:9, 1:1, 2.35:1, 4:3)
with subject-aware content preservation and background extension.
"""

from __future__ import annotations

import logging
from typing import Any, Dict, List, Optional, Tuple

log = logging.getLogger("cinematography.aspect")


# ---------------------------------------------------------------------------
#- Target cinematic aspect ratios
# ---------------------------------------------------------------------------

# Standard cinematic and display aspect ratios
RATIO_16x9 = (16, 9)  # 1.78:1 - HD TV, YouTube
RATIO_9x16 = (9, 16)  # 0.56:1 - Vertical mobile
RATIO_1x1 = (1, 1)    # 1:1 - Square
RATIO_2_35x1 = (21, 9)  # 2.35:1 - Anamorphic cinematic
RATIO_4x3 = (4, 3)    # 1.33:1 - NTSC TV, early digital
RATIO_21x9 = (21, 9)  # 2.33:1 - Ultra widescreen

# Preset definitions: name -> (width, height) in normalized units
PRESETS = {
    "vertical_mobile": RATIO_9x16,    # 9:16 - phone vertical
    "horizontal_16x9": RATIO_16x9,    # 16:9 - horizontal HD
    "square": RATIO_1x1,              # 1:1 - Instagram square
    "cinematic_2_35": RATIO_2_35x1,   # 2.35:1 - anamorphic
    "ntsc_4x3": RATIO_4x3,            # 4:3 - standard square
    "ultrawide_21x9": RATIO_21x9,     # 2.33:1 - ultra widescreen
}


def get_preset(name):
    """Get a named aspect-ratio preset.

    Args:
        name: Preset name from PRESETS dict

    Returns:
        Tuple of (width, height) normalized units, or None if not found
    """
    return PRESETS.get(name)


def compute_target_dimensions(orig_width, orig_height, target_ratio, mode="fit"):
    """Compute target dimensions for aspect-ratio conversion.

    Args:
        orig_width: Original width in pixels
        orig_height: Original height in pixels
        target_ratio: Target (width, height) ratio in normalized units
        mode: Conversion mode: "fit", "fill", or "subject-aware"

    Returns:
        Tuple of (target_width, target_height) in pixels
    """
    tw, th = target_ratio
    src_aspect = orig_width / orig_height if orig_height != 0 else 1.0
    tgt_aspect = tw / th if th != 0 else 1.0

    if mode == "fit":
        if src_aspect > tgt_aspect:
            new_w = orig_width
            new_h = int(orig_width / tgt_aspect)
        else:
            new_h = orig_height
            new_w = int(orig_height * tgt_aspect)
    elif mode == "fill":
        if src_aspect > tgt_aspect:
            new_h = int(orig_width / tgt_aspect)
            new_w = orig_width
        else:
            new_w = int(orig_height * tgt_aspect)
            new_h = orig_height
    else:  # subject-aware
        new_w = orig_width
        new_h = orig_height

    return (new_w, new_h)


def convert_aspect_ratio(image, target_ratio, mode="fit", subject_position=None, background_color=(0, 0, 0)):
    """Convert an image to a target aspect ratio.

    Uses OpenCV for the actual resize/convert operation.

    Args:
        image: Input image (numpy array HxWx3 or similar)
        target_ratio: Target aspect ratio (width, height) in normalized units
        mode: Conversion mode ("fit", "fill", "subject-aware")
        subject_position: Normalized (x, y) position of main subject (0-1)
            used for "subject-aware" mode
        background_color: RGB color for letterboxing/background

    Returns:
        Dict with:
#        - "image": converted image
#        - "output_ratio": target ratio string
#        - "mode": used mode
#        - "canvas_info": dict with offset/letterbox info
#        - "status": success/failure
    """
    import numpy as np
    import cv2

    orig_height, orig_width = image.shape[:2] if len(image.shape) >= 3 else (image.shape[0], image.shape[1])

    target_w, target_h = compute_target_dimensions(orig_width, orig_height, target_ratio, mode)

    if mode == "subject-aware" and subject_position is not None:
        sx, sy = subject_position
        x_offset = int(sx * (target_w - orig_width))
        y_offset = int(sy * (target_h - orig_height))
    else:
        x_offset = 0
        y_offset = 0

    # Resize the image
    if len(image.shape) == 3:
        resized = cv2.resize(image, (target_w, target_h), interpolation=cv2.INTER_LINEAR)
    else:
        resized = cv2.resize(image, (target_w, target_h), interpolation=cv2.INTER_NEAREST)

    # Create canvas with background color
    if len(image.shape) == 3 and image.shape[2] == 3:
        canvas = np.full((target_h, target_w, 3), background_color, dtype=np.uint8)
    else:
        canvas = np.full((target_h, target_w), background_color % 256, dtype=np.uint8)

    # Place the resized image on the canvas
    if mode == "fit":
        # Center the resized image
        x_start = (target_w - target_w) // 2
        y_start = (target_h - target_h) // 2
    elif mode == "subject-aware":
        # Place at the computed offset
        x_start = x_offset
        y_start = y_offset
    else:  # fill mode
        x_start = 0
        y_start = 0

    # Ensure we don't go out of bounds
    x_start = max(0, min(x_start, target_w - orig_width))
    y_start = max(0, min(y_start, target_h - orig_height))

    canvas[y_start:y_start + orig_height, x_start:x_start + orig_width] = resized

    output_ratio_str = str(target_ratio[0]) + ":" + str(target_ratio[1])

    result = {
        "image": canvas,
        "output_ratio": output_ratio_str,
        "mode": mode,
        "canvas_info": {
            "output_width": target_w,
            "output_height": target_h,
            "x_offset": x_offset,
            "y_offset": y_offset,
            "letterbox_color": background_color,
        },
        "status": "success",
    }

    return result


# ---------------------------------------------------------------------------
#- Preset conversion functions
# ---------------------------------------------------------------------------

def to_vertical_mobile(image, subject_position=None):
    """Convert image to vertical mobile (9:16) format.

    Args:
        image: Input image
        subject_position: Normalized (x, y) of main subject for smart cropping

    Returns:
        Converted image dict
    """
    return convert_aspect_ratio(image, RATIO_9x16, mode="subject-aware", subject_position=subject_position)


def to_horizontal_16x9(image, subject_position=None):
    """Convert image to horizontal 16:9 format.

    Args:
        image: Input image
        subject_position: Normalized (x, y) of main subject for smart cropping

    Returns:
        Converted image dict
    """
    return convert_aspect_ratio(image, RATIO_16x9, mode="subject-aware", subject_position=subject_position)


def to_square(image, subject_position=None):
    """Convert image to square (1:1) format.

    Args:
        image: Input image
        subject_position: Normalized (x, y) of main subject for smart cropping

    Returns:
        Converted image dict
    """
    return convert_aspect_ratio(image, RATIO_1x1, mode="subject-aware", subject_position=subject_position)


def to_cinematic_2_35(image, subject_position=None):
    """Convert image to cinematic 2.35:1 format.

    Args:
        image: Input image
        subject_position: Normalized (x, y) of main subject for smart cropping

    Returns:
        Converted image dict
    """
    return convert_aspect_ratio(image, RATIO_2_35x1, mode="subject-aware", subject_position=subject_position)


def from_vertical_to_horizontal(vertical_image, horizontal_image, blend_strength=0.3):
    """Blend a vertical video into a horizontal composition.

    Creates a cross-dissolve transition at the overlap region.

    Args:
        vertical_image: The vertical video frame (9:16)
        horizontal_image: The horizontal canvas (16:9) with letterboxed vertical area
        blend_strength: Strength of the cross-dissolve (0.0-1.0)

    Returns:
        Blended frame ready for horizontal output
    """
    import numpy as np
    import cv2

    v_h, v_w = vertical_image.shape[:2]
    h_h, h_w = horizontal_image.shape[:2]

    # The vertical region in the horizontal canvas (typically centered)
    vertical_canvas_h = int(h_h * 10 / 16)

    # Resize vertical to fit the vertical area
    if v_h != vertical_canvas_h or v_w != h_w:
        resized_v = cv2.resize(vertical_image, (h_w, vertical_canvas_h), interpolation=cv2.INTER_LINEAR)
    else:
        resized_v = vertical_image

    # Create a copy of the horizontal image
    result = horizontal_image.copy()

    # Place the resized vertical video in the center of the horizontal canvas
    y_start = (h_h - vertical_canvas_h) // 2
    result[y_start:y_start + vertical_canvas_h, :] = resized_v

    # Apply cross-dissolve blend at the top and bottom edges
    top_blend = int(vertical_canvas_h * blend_strength)
    if top_blend > 0:
        for i in range(top_blend):
            ratio = i / top_blend
            if y_start + i < h_h:
                result[y_start + i] = (
                    result[y_start + i] * (1.0 - ratio) + resized_v[top_blend - 1 - i] * ratio
                ).astype(np.uint8)

    bottom_blend = int(vertical_canvas_h * blend_strength)
    if bottom_blend > 0:
        for i in range(bottom_blend):
            ratio = i / bottom_blend
            bottom_y = h_h - bottom_blend + i
            if bottom_y < h_h:
                result[bottom_y] = (
                    result[bottom_y] * (1.0 - ratio) + resized_v[vertical_canvas_h - bottom_blend + i] * ratio
                ).astype(np.uint8)

    output_ratio_str = "16:9 with 9:16 content centered"

    result_dict = {
        "image": result,
        "output_ratio": output_ratio_str,
        "mode": "vertical-to-horizontal-blend",
        "canvas_info": {
            "vertical_area_height": vertical_canvas_h,
            "blend_strength": blend_strength,
        },
        "status": "success",
    }

    return result_dict


# ---------------------------------------------------------------------------
#- Horizontal-to-vertical conversion
# ---------------------------------------------------------------------------

def from_horizontal_to_vertical(horizontal_image, target_ratio=(9, 16), subject_position=None, content_areas=None):
    """Convert horizontal image to vertical format with subject-aware cropping.

    Args:
        horizontal_image: Input image (16:9 or similar)
        target_ratio: Target ratio for output (default 9:16)
        subject_position: Normalized (x, y) of main subject
        content_areas: List of (x1, y1, x2, y2) normalized rectangles
            from the horizontal source to preserve

    Returns:
        Vertical format image dict
    """
    import numpy as np
    import cv2

    h_h, h_w = horizontal_image.shape[:2]

    # Determine the main subject area if not provided
    if subject_position is not None:
        sx, sy = subject_position
        subject_rect = (
            int(sx * h_w - 0.2 * h_w),
            int(sy * h_h - 0.2 * h_h),
            int(sx * h_w + 0.2 * h_w),
            int(sy * h_h + 0.2 * h_h),
        )
    elif content_areas and len(content_areas) > 0:
        x1, y1, x2, y2 = content_areas[0]
        subject_rect = (
            max(0, min(x2, h_w)),
            max(0, min(y2, h_h)),
            min(h_w, max(0, x2)),
            min(h_h, max(0, y2)),
        )
    else:
        subject_rect = (0, 0, h_w, h_h)

    # Extract the subject region from horizontal image
    sx1, sy1, sx2, sy2 = subject_rect
    sx1, sy1 = max(0, sx1), max(0, sy1)
    sx2, sy2 = min(h_w, sx2), min(h_h, sy2)

    if sx2 <= sx1 or sy2 <= sy1:
        sx1, sy1, sx2, sy2 = 0, 0, h_w, h_h

    cropped = horizontal_image[sy1:sy2, sx1:sx2]

    # Resize to target vertical ratio
    cropped_h, cropped_w = cropped.shape[:2]

    # Target 9:16 ratio: keep width, adjust height
    final_w = cropped_w
    final_h = int(cropped_w * 16 / 9)

    if final_h <= cropped_h:
        top_crop = (cropped_h - final_h) // 2
        cropped_region = cropped[top_crop:top_crop + final_h, :]
    else:
        cropped_region = cv2.resize(cropped, (cropped_w, final_h), interpolation=cv2.INTER_LINEAR)

    # Create canvas with 9:16 ratio
    actual_ratio = final_w / final_h
    target_ratio_val = 9 / 16  # 0.5625

    if abs(actual_ratio - target_ratio_val) > 0.01:
        if actual_ratio > target_ratio_val:
            new_w = int(final_h * target_ratio_val)
            new_h = final_h
            canvas = cv2.resize(cropped_region, (new_w, new_h), interpolation=cv2.INTER_LINEAR)
        else:
            new_w = final_w
            new_h = int(final_w / target_ratio_val)
            canvas = cv2.resize(cropped_region, (new_w, new_h), interpolation=cv2.INTER_LINEAR)
    else:
        canvas = cropped_region

    output_ratio_str = "9:16"

    result_dict = {
        "image": canvas,
        "output_ratio": output_ratio_str,
        "mode": "horizontal-to-vertical",
        "canvas_info": {
            "subject_rect": {"x1": sx1, "y1": sy1, "x2": sx2, "y2": sy2},
            "cropped_from": str(h_w) + "x" + str(h_h) + " horizontal",
        },
        "status": "success",
    }

    return result_dict


# ---------------------------------------------------------------------------
#- Multi-ratio conversion pipeline
# ---------------------------------------------------------------------------

def convert_to_common_ratios(image, subject_position=None):
    """Convert an image to all common cinematic aspect ratios.

    Args:
        image: Input image
        subject_position: Normalized (x, y) of main subject for smart cropping

    Returns:
        Dict mapping ratio names to conversion results
    """
    results = {}

    for name, ratio in PRESETS.items():
        if name == "vertical_mobile":
            results[name] = to_vertical_mobile(image, subject_position)
        elif name == "horizontal_16x9":
            results[name] = to_horizontal_16x9(image, subject_position)
        elif name == "square":
            results[name] = to_square(image, subject_position)
        elif name == "cinematic_2_35":
            results[name] = to_cinematic_2_35(image, subject_position)
        elif name == "ntsc_4x3":
            results[name] = convert_aspect_ratio(image, ratio, mode="subject-aware", subject_position=subject_position)
        elif name == "ultrawide_21x9":
            results[name] = convert_aspect_ratio(image, ratio, mode="subject-aware", subject_position=subject_position)

    return results


# ---------------------------------------------------------------------------
#- Export utilities
# ---------------------------------------------------------------------------

def get_optimal_ratio_for_content(width, height, preferred="horizontal_16x9", content_hint="person"):
    """Suggest the optimal aspect ratio based on content type and dimensions.

    Args:
        width: Source width in pixels
        height: Source height in pixels
        preferred: User's preferred ratio
        content_hint: Type of content ("person", "landscape", "architecture", etc.)

    Returns:
        Recommended ratio name string
    """
    src_aspect = width / height

    hints = {
        "person": "vertical_mobile" if src_aspect > 1.5 else "horizontal_16x9",
        "landscape": "horizontal_16x9",
        "architecture": "cinematic_2_35",
        "portrait": "vertical_mobile",
    }

    hint = hints.get(content_hint, preferred)

    # If the hint makes sense given the source aspect, use it
    # Otherwise fall back to preferred
    if content_hint in hints:
        hinted_aspect = {"vertical_mobile": 9 / 16, "horizontal_16x9": 16 / 9}[hints[content_hint]]
        if abs(src_aspect - hinted_aspect) < abs(src_aspect - 16 / 9):
            return hints[content_hint]

    return preferred