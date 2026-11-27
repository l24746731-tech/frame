"""Motion Graphics Engine for FRAME Studio.

Provides animated titles, lower thirds, typography animation, logo animations,
infographics, kinetic typography, HUD graphics, and cinematic opening sequences.
"""

from __future__ import annotations

import logging
from typing import Any, Dict, List, Optional, Tuple

import numpy as np

log = logging.getLogger("motion.graphics")


# ---------------------------------------------------------------------------
# - Title Animation
# ---------------------------------------------------------------------------

def animate_title(
    text: str,
    duration: float = 3.0,
    fps: float = 30.0,
    font_size: int = 100,
    font_color: Tuple[int, int, int] = (255, 255, 255),
    background_color: Optional[Tuple[int, int, int]] = None,
    animation_style: str = "fade_in",  # "fade_in", "typewriter", "slide", "bounce"
    position: Tuple[float, float] = (0.5, 0.5),  # Normalized (x, y)
) -> Dict[str, Any]:
    """Generate title animation frames.

    Args:
        text: Title text to animate
        duration: Animation duration in seconds
        fps: Frames per second
        font_size: Font size in pixels
        font_color: RGB color text
        background_color: Optional background color
        animation_style: Type of animation

    Returns:
        Dict with animation frames and metadata
    """
    n_frames = int(duration * fps)
    frames = []
    positions = []
    opacities = []

    # Calculate screen dimensions (assuming 1920x1080)
    screen_w, screen_h = 1920, 1080

    # Calculate position in pixels
    pos_x = position[0] * screen_w
    pos_y = position[1] * screen_h

    for i in range(n_frames):
        t = i / max(1, n_frames - 1)

        # Calculate frame-specific properties based on style
        frame_opacity = 0.0
        frame_pos_x = pos_x
        frame_pos_y = pos_y

        if animation_style == "fade_in":
            frame_opacity = t
        elif animation_style == "typewriter":
            # Characters appear progressively
            char_progress = min(1.0, i / (n_frames * 0.8))
            frame_opacity = char_progress
        elif animation_style == "slide":
            # Slide in from off-screen
            slide_dist = 200
            frame_opacity = t
            frame_pos_x = pos_x - 200 * (1 - t)
            frame_pos_y = pos_y
        elif animation_style == "bounce":
            # Bounce in with easing
            bounce_progress = t * 2
            if bounce_progress > 1:
                bounce_progress = 2 - bounce_progress
            frame_opacity = t * (1 + 0.3 * np.sin(bounce_progress * 3.14159))
            frame_pos_x = pos_x - 100 * (1 - t)
            frame_pos_y = pos_y + 50 * np.sin(bounce_progress * 3.14159)

        positions.append((frame_pos_x, frame_pos_y))
        opacities.append(frame_opacity)

        # Create a blank frame with the title
        frame = np.zeros((1080, 1920, 3), dtype=np.uint8)

        # Draw the text (simulated - in real implementation would use PIL or pygame)
        # For now, just record the animation parameters
        frames.append({
            "frame": i,
            "opacity": round(frame_opacity, 3),
            "position": (frame_pos_x, frame_pos_y),
            "text": text,
        })

    result = {
        "text": text,
        "duration": duration,
        "fps": fps,
        "total_frames": n_frames,
        "animation_style": animation_style,
        "frames": frames,
        "status": "generated",
    }

    log.info("Title animation generated: '%s' %dx%d %ss", text, n_frames, fps, animation_style)
    return result


# ---------------------------------------------------------------------------
# - Lower Third
# ---------------------------------------------------------------------------

def create_lower_third(
    label: str,
    name: str,
    duration: float = 5.0,
    fps: float = 30.0,
    position: str = "bottom_left",  # "bottom_left", "bottom_center", "top_right"
    color: Tuple[int, int, int] = (255, 255, 255),
    background_opacity: float = 0.5,
) -> Dict[str, Any]:
    """Create a lower third graphic.

    Args:
        label: The label text (e.g., "Interviewer")
        name: The person's name
        duration: Duration in seconds
        fps: Frames per second
        position: Position on screen
        color: Text color
        background_opacity: Background opacity (0-1)

    Returns:
        Dict with lower third animation
    """
    n_frames = int(duration * fps)

    # Determine position in pixels
    screen_w, screen_h = 1920, 1080
    margin = 50

    if position == "bottom_left":
        px, py = margin, screen_h - margin
    elif position == "bottom_center":
        px = screen_w // 2
        py = screen_h - margin
    elif position == "top_right":
        px = screen_w - margin
        py = margin
    else:
        px, py = margin, margin  # default

    # Build text lines
    text_lines = [name, label]

    # Generate frames (simulated - parameters only)
    frames = []
    for i in range(n_frames):
        t = i / max(1, n_frames - 1)

        # Fade in/out
        if i < n_frames * 0.1:
            opacity = t / (n_frames * 0.1)  # Fade in
        elif i > n_frames * 0.9:
            opacity = 1 - (i - n_frames * 0.9) / (n_frames * 0.1)  # Fade out
        else:
            opacity = 1.0

        frames.append({
            "frame": i,
            "opacity": opacity,
            "position": (px, py),
            "text_lines": text_lines,
        })

    result = {
        "label": label,
        "name": name,
        "duration": duration,
        "fps": fps,
        "total_frames": n_frames,
        "position": position,
        "color": color,
        "background_opacity": background_opacity,
        "frames": frames,
        "status": "generated",
    }

    log.info("Lower third created: '%s' - '%s'", name, label)
    return result


# ---------------------------------------------------------------------------
# - Logo Animation
# ---------------------------------------------------------------------------

def animate_logo(
    logo_image: np.ndarray,
    duration: float = 3.0,
    fps: float = 30.0,
    animation: str = "fade_in",  # "fade_in", "spin", "pulse", "pop"
    position: Tuple[float, float] = (0.5, 0.5),
) -> Dict[str, Any]:
    """Generate logo animation frames.

    Args:
        logo_image: Logo frame (numpy array HxWx3 or RGBA)
        duration: Animation duration in seconds
        fps: Frames per second
        animation: Type of animation
        position: Normalized (x, y) position

    Returns:
        Dict with logo animation frames
    """
    n_frames = int(duration * fps)
    h, w = logo_image.shape[:2] if len(logo_image.shape) == 3 else (100, 100)

    # Calculate position in pixels
    pos_x = position[0] * 1920 - w // 2
    pos_y = position[1] * 1080 - h // 2

    frames = []
    rotations = []
    scales = []

    for i in range(n_frames):
        t = i / max(1, n_frames - 1)

        if animation == "fade_in":
            opacity = t
            rotation = 0.0
            scale = 1.0
        elif animation == "spin":
            rotation = t * 360.0
            opacity = 1.0
            scale = 1.0
        elif animation == "pulse":
            pulse = abs(np.sin(t * 3.14159 * 2))
            rotation = 0.0
            scale = 1.0 + 0.2 * pulse
            opacity = 1.0
        elif animation == "pop":
            # Scale up quickly then hold
            if t < 0.3:
                scale = 1.0 + (1.0 - t) * 2.0  # Scale from 3x to 1x
                opacity = t / 0.3
            else:
                scale = 1.0
                opacity = 1.0

        rotations.append(rotation)
        scales.append(scale)

        frames.append({
            "frame": i,
            "opacity": round(opacity, 3),
            "rotation": rotation,
            "scale": round(scale, 3),
            "position": (pos_x, pos_y),
        })

    result = {
        "logo_image": logo_image.shape if len(logo_image.shape) == 3 else (w, h),
        "duration": duration,
        "fps": fps,
        "total_frames": n_frames,
        "animation": animation,
        "position": position,
        "frames": frames,
        "status": "generated",
    }

    log.info("Logo animation generated: %s, %d frames", animation, n_frames)
    return result


# ---------------------------------------------------------------------------
# - Kinetic Typography
# ---------------------------------------------------------------------------

def kinetic_typography(
    text: str,
    duration: float = 5.0,
    fps: float = 30.0,
    effect: str = "reveal",  # "reveal", "typewriter", "breakapart", "mosaic"
    font_size: int = 60,
    font_color: Tuple[int, int, int] = (255, 255, 255),
) -> Dict[str, Any]:
    """Generate kinetic typography animation.

    Args:
        text: Text to animate
        duration: Animation duration in seconds
        fps: Frames per second
        effect: Animation effect style
        font_size: Font size
        font_color: Text color

    Returns:
        Dict with kinetic typography animation
    """
    n_frames = int(duration * fps)
    chars = list(text.replace(" ", ""))  # Remove spaces for animation

    # Calculate frame layout
    char_width = font_size * 0.6  # Approximate character width
    total_width = len(chars) * char_width

    frames = []

    for i in range(n_frames):
        t = i / max(1, n_frames - 1)
        frame_data = {"frame": i, "chars": []}

        for j, char in enumerate(chars):
            char_progress = j / max(1, len(chars))

            # Calculate character position and state based on effect
            if effect == "reveal":
                # Characters appear left-to-right
                char_shown = j < i * len(chars) / n_frames
                char_opacity = 1.0 if char_shown else 0.0
                char_x = j * char_width
                char_y = 0

            elif effect == "typewriter":
                # Characters appear one by one
                char_shown = j <= i
                char_opacity = 1.0 if char_shown else 0.0
                char_x = j * char_width
                char_y = 0

            elif effect == "breakapart":
                # Characters start together and break apart
                char_shown = True
                # Horizontal position based on progress and character index
                char_x = j * char_width * (1 - t) + (screen_w // 2 - total_width // 2)
                char_y = 0
                char_opacity = 1.0

            elif effect == "mosaic":
                # Characters dissolve into mosaic
                char_shown = t > j / len(chars)
                char_opacity = 1.0 if char_shown else 0.0
                char_x = (j % 10) * (font_size // 2) + 100  # X position in mosaic grid
                char_y = (j // 10) * (font_size // 2) + 400  # Y position

            frame_data["chars"].append({
                "char": char,
                "opacity": round(char_opacity, 3),
                "x": round(char_x, 1),
                "y": round(char_y, 1),
            })

        frames.append(frame_data)

    result = {
        "text": text,
        "duration": duration,
        "fps": fps,
        "total_frames": n_frames,
        "effect": effect,
        "font_size": font_size,
        "font_color": font_color,
        "frames": frames,
        "status": "generated",
    }

    log.info("Kinetic typography generated: '%s' %dx%d %s", text, n_frames, fps, effect)
    return result


# ---------------------------------------------------------------------------
# - HUD Graphics
# ---------------------------------------------------------------------------

def create_hud_element(
    element_type: str,  # "health_bar", "ammo_counter", "minimap", "score"
    value: Optional[Any] = None,
    max_value: Optional[Any] = None,
    duration: float = 5.0,
    fps: float = 30.0,
) -> Dict[str, Any]:
    """Create a HUD (Heads-Up Display) graphic element.

    Args:
        element_type: Type of HUD element
        value: Current value (e.g., health percentage)
        max_value: Maximum value (e.g., 100 for health)
        duration: Duration in seconds
        fps: Frames per second

    Returns:
        Dict with HUD element animation
    """
    n_frames = int(duration * fps)

    # HUD dimensions and positioning
    screen_w, screen_h = 1920, 1080

    frames = []

    for i in range(n_frames):
        t = i / max(1, n_frames - 1)

        frame_data = {"frame": i}

        if element_type == "health_bar":
            # Health bar at top-left
            bar_width = 300
            bar_height = 30
            bar_x = 50
            bar_y = 50

            # Calculate fill proportion
            if value is not None and max_value is not None:
                fill = min(max(value / max_value, 0), 1)
            else:
                fill = 0.5  # Default 50%

            bar_fill_width = int(bar_width * fill)

            frame_data.update({
                "element": element_type,
                "value": value,
                "max_value": max_value,
                "bar_bbox": (bar_x, bar_y, bar_width, bar_height),
                "bar_fill_width": bar_fill_width,
                "bar_background": (20, 20, 20),  # Dark gray
                "bar_fill_color": (0, 200, 0) if fill > 0.5 else (200, 50, 50),  # Green/Red
                "bar_border_color": (255, 255, 255),
            })

        elif element_type == "ammo_counter":
            # Ammo counter at top-right
            frame_data.update({
                "element": element_type,
                "value": value,
                "position": (screen_w - 100, 50),
                "text_color": (255, 255, 255),
            })

        elif element_type == "score":
            # Score at top-left
            frame_data.update({
                "element": element_type,
                "value": value,
                "position": (50, 100),
                "text_color": (255, 255, 255),
            })

        elif element_type == "minimap":
            # Minimap at bottom-right
            frame_data.update({
                "element": element_type,
                "position": (screen_w - 250, screen_h - 250),
                "size": (200, 200),
            })

        frames.append(frame_data)

    result = {
        "element_type": element_type,
        "value": value,
        "max_value": max_value,
        "duration": duration,
        "fps": fps,
        "total_frames": n_frames,
        "frames": frames,
        "status": "generated",
    }

    log.info("HUD element created: %s", element_type)
    return result


# ---------------------------------------------------------------------------
# - Cinematic Opening Sequence
# ---------------------------------------------------------------------------

def create_opening_sequence(
    title: str,
    subtitle: Optional[str] = None,
    duration: float = 10.0,
    fps: float = 24.0,
    style: str = "cinematic",  # "cinematic", "minimal", "dramatic"
) -> Dict[str, Any]:
    """Create a cinematic opening sequence combining title, lower third, and graphics.

    Args:
        title: Main title text
        subtitle: Optional subtitle text
        duration: Total duration in seconds
        fps: Frames per second
        style: Visual style

    Returns:
        Dict with complete opening sequence
    """
    # Break down the opening into segments
    segments = []

    # Segment 1: Title animation (first 25% of duration)
    title_duration = duration * 0.25
    title_anim = animate_title(
        text=title,
        duration=title_duration,
        fps=fps,
        animation_style="bounce",
        font_size=120,
    )
    segments.append({
        "segment": "title",
        "duration": title_duration,
        "animation": title_anim,
    })

    # Segment 2: Lower third (middle 50%)
    lower_third_duration = duration * 0.5
    if subtitle:
        segments.append({
            "segment": "lower_third",
            "duration": lower_third_duration,
            "animation": create_lower_third(
                label="",
                name=subtitle,
                duration=lower_third_duration,
                fps=fps,
            ),
        })
    else:
        segments.append({
            "segment": "lower_third",
            "duration": lower_third_duration,
            "animation": create_lower_third(
                label="Production",
                name="FRAME Studio",
                duration=lower_third_duration,
                fps=fps,
            ),
        })

    # Segment 3: HUD/graphics elements (last 25%)
    graphics_duration = duration * 0.25
    segments.append({
        "segment": "graphics",
        "duration": graphics_duration,
        "animation": create_hud_element(
            element_type="score",
            value=0,
            duration=graphics_duration,
            fps=fps,
        ),
    })

    # Compile total frames
    total_frames = int(duration * fps)

    result = {
        "title": title,
        "subtitle": subtitle,
        "duration": duration,
        "fps": fps,
        "style": style,
        "total_frames": total_frames,
        "segments": segments,
        "status": "generated",
    }

    log.info("Opening sequence created: '%s' %dx%d", title, total_frames, fps)
    return result


# ---------------------------------------------------------------------------
# - Export utilities
# ---------------------------------------------------------------------------

def get_motion_graphics_recommendations(
    content_type: str = "general",
    target_platform: str = "cinema",
) -> Dict[str, Any]:
    """Get motion graphics recommendations.

    Args:
        content_type: Type of content ("cinema", "social_media", "corporate", " YouTube")
        target_platform: Target platform

    Returns:
        Dict with recommended motion graphics operations
    """
    recommendations = {
        "content_type": content_type,
        "target_platform": target_platform,
        "recommended_sequences": [],
    }

    if target_platform == "cinema":
        recommendations["recommended_sequences"] = [
            {"type": "opening_sequence", "style": "cinematic"},
            {"type": "lower_third", "position": "bottom_center"},
        ]
    elif target_platform == "social_media":
        recommendations["recommended_sequences"] = [
            {"type": "title_animation", "style": "quick"},
            {"type": "kinetic_typography", "effect": "reveal"},
        ]
    elif target_platform == "corporate":
        recommendations["recommended_sequences"] = [
            {"type": "lower_third", "position": "bottom_center"},
            {"type": "hud_element", "element_type": "score"},
        ]

    return recommendations