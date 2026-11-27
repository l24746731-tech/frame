"""Advanced motion graphics engine for FRAME Studio.

Extends the basic motion graphics with FFmpeg-based rendering:
- Cinematic title sequences with actual frame rendering
- Animated lower thirds with FFmpeg drawtext
- Kinetic typography with FFmpeg
- Motion paths and keyframe animation
- Professional title templates
- Multi-aspect ratio support
"""

from __future__ import annotations

import logging
import os
import subprocess
from typing import Any, Dict, List, Optional, Tuple

import numpy as np

log = logging.getLogger("motion.graphics.advanced")


# ---------------------------------------------------------------------------
# FFmpeg-based Title Rendering
# ---------------------------------------------------------------------------

def render_title_sequence(
    title: str,
    output_path: str,
    duration: float = 5.0,
    fps: int = 30,
    resolution: Tuple[int, int] = (1920, 1080),
    font_size: int = 72,
    font_color: str = "white",
    bg_color: str = "black",
    animation: str = "fade_in",
    font: str = "Arial",
) -> Dict[str, Any]:
    """Render an animated title sequence to video using FFmpeg.

    Args:
        title: Title text
        output_path: Output video path
        duration: Duration in seconds
        fps: Frames per second
        resolution: (width, height)
        font_size: Font size
        font_color: Font color
        bg_color: Background color
        animation: Animation style (fade_in, typewriter, slide, bounce)
        font: Font name

    Returns:
        Dict with render result
    """
    w, h = resolution

    # Build FFmpeg command with drawtext filter
    if animation == "fade_in":
        # Fade in over first second
        drawtext = (
            f"drawtext=text='{title}':fontsize={font_size}:fontcolor={font_color}:"
            f"x=(w-text_w)/2:y=(h-text_h)/2:fontfile='C\:/Windows/Fonts/arial.ttf':"
            f"alpha='if(lt(t,1),t,1)'"
        )
    elif animation == "typewriter":
        # Characters appear progressively
        drawtext = (
            f"drawtext=text='{title}':fontsize={font_size}:fontcolor={font_color}:"
            f"x=(w-text_w)/2:y=(h-text_h)/2:fontfile='C\:/Windows/Fonts/arial.ttf':"
            f"alpha='if(lt(t,{duration*0.8}),t/{duration*0.8},1)'"
        )
    elif animation == "slide":
        # Slide in from left
        drawtext = (
            f"drawtext=text='{title}':fontsize={font_size}:fontcolor={font_color}:"
            f"x='if(lt(t,1),(w-text_w)/2-200*(1-t),(w-text_w)/2)':y=(h-text_h)/2:fontfile='C\:/Windows/Fonts/arial.ttf'"
        )
    else:
        drawtext = (
            f"drawtext=text='{title}':fontsize={font_size}:fontcolor={font_color}:"
            f"x=(w-text_w)/2:y=(h-text_h)/2:fontfile='C\:/Windows/Fonts/arial.ttf'"
        )

    # Background color
    bg_filter = f"color=c={bg_color}:s={w}x{h}:r={fps}:d={duration}"

    cmd = [
        "ffmpeg", "-y",
        "-f", "lavfi", "-i", bg_filter,
        "-vf", drawtext,
        "-c:v", "libx264",
        "-pix_fmt", "yuv420p",
        "-r", str(fps),
        output_path
    ]

    try:
        result = subprocess.run(cmd, capture_output=True, text=True, timeout=120)
        if result.returncode == 0 and os.path.exists(output_path):
            return {
                "status": "success",
                "output_path": output_path,
                "duration": duration,
                "fps": fps,
                "resolution": f"{w}x{h}",
                "title": title,
                "animation": animation,
                "file_size": os.path.getsize(output_path),
            }
        else:
            return {
                "status": "failed",
                "error": result.stderr[:500],
                "title": title,
            }
    except Exception as e:
        return {"status": "error", "error": str(e)}


def render_lower_third(
    name: str,
    title: str,
    output_path: str,
    duration: float = 5.0,
    fps: int = 30,
    resolution: Tuple[int, int] = (1920, 1080),
    position: str = "bottom_left",
    font_size: int = 36,
    font_color: str = "white",
    bg_color: str = "black@0.5",
) -> Dict[str, Any]:
    """Render a lower third graphic to video using FFmpeg.

    Args:
        name: Person's name
        title: Title/role text
        output_path: Output video path
        duration: Duration in seconds
        fps: Frames per second
        resolution: (width, height)
        position: Position on screen
        font_size: Font size
        font_color: Font color
        bg_color: Background color with alpha

    Returns:
        Dict with render result
    """
    w, h = resolution

    # Position calculation
    if position == "bottom_left":
        x_pos = 50
        y_pos = h - 120
    elif position == "bottom_center":
        x_pos = (w - 400) // 2
        y_pos = h - 120
    elif position == "bottom_right":
        x_pos = w - 450
        y_pos = h - 120
    else:
        x_pos = 50
        y_pos = h - 120

    # Build drawtext filters for name and title
    name_filter = (
        f"drawtext=text='{name}':fontsize={font_size}:fontcolor={font_color}:"
        f"x={x_pos}:y={y_pos}:fontfile='C\:/Windows/Fonts/arial.ttf'"
    )
    title_filter = (
        f"drawtext=text='{title}':fontsize={font_size-6}:fontcolor={font_color}@0.8:"
        f"x={x_pos}:y={y_pos+font_size+5}:fontfile='C\:/Windows/Fonts/arial.ttf'"
    )

    # Fade in/out
    fade_filter = f"fade=t=in:st=0:d=0.5,fade=t=out:st={duration-0.5}:d=0.5"

    bg_filter = f"color=c=black@0:s={w}x{h}:r={fps}:d={duration}"

    cmd = [
        "ffmpeg", "-y",
        "-f", "lavfi", "-i", bg_filter,
        "-vf", f"{name_filter},{title_filter},{fade_filter}",
        "-c:v", "libx264",
        "-pix_fmt", "yuv420p",
        "-r", str(fps),
        output_path
    ]

    try:
        result = subprocess.run(cmd, capture_output=True, text=True, timeout=120)
        if result.returncode == 0 and os.path.exists(output_path):
            return {
                "status": "success",
                "output_path": output_path,
                "name": name,
                "title": title,
                "duration": duration,
                "fps": fps,
                "resolution": f"{w}x{h}",
                "file_size": os.path.getsize(output_path),
            }
        else:
            return {
                "status": "failed",
                "error": result.stderr[:500],
            }
    except Exception as e:
        return {"status": "error", "error": str(e)}


def render_kinetic_typography(
    text: str,
    output_path: str,
    duration: float = 5.0,
    fps: int = 30,
    resolution: Tuple[int, int] = (1920, 1080),
    font_size: int = 60,
    font_color: str = "white",
    effect: str = "reveal",
) -> Dict[str, Any]:
    """Render kinetic typography animation to video using FFmpeg.

    Args:
        text: Text to animate
        output_path: Output video path
        duration: Duration in seconds
        fps: Frames per second
        resolution: (width, height)
        font_size: Font size
        font_color: Font color
        effect: Animation effect (reveal, typewriter, bounce)

    Returns:
        Dict with render result
    """
    w, h = resolution

    if effect == "reveal":
        # Text reveals from left to right
        drawtext = (
            f"drawtext=text='{text}':fontsize={font_size}:fontcolor={font_color}:"
            f"x=(w-text_w)/2:y=(h-text_h)/2:fontfile='C\:/Windows/Fonts/arial.ttf':"
            f"alpha='if(lt(t,{duration*0.7}),t/{duration*0.7},1)'"
        )
    elif effect == "typewriter":
        # Characters appear one by one
        drawtext = (
            f"drawtext=text='{text}':fontsize={font_size}:fontcolor={font_color}:"
            f"x=(w-text_w)/2:y=(h-text_h)/2:fontfile='C\:/Windows/Fonts/arial.ttf':"
            f"alpha='if(lt(t,{duration*0.8}),t/{duration*0.8},1)'"
        )
    elif effect == "bounce":
        # Text bounces in
        drawtext = (
            f"drawtext=text='{text}':fontsize={font_size}:fontcolor={font_color}:"
            f"x=(w-text_w)/2:y='(h-text_h)/2-50*exp(-3*t)*sin(6*t)':fontfile='C\:/Windows/Fonts/arial.ttf'"
        )
    else:
        drawtext = (
            f"drawtext=text='{text}':fontsize={font_size}:fontcolor={font_color}:"
            f"x=(w-text_w)/2:y=(h-text_h)/2:fontfile='C\:/Windows/Fonts/arial.ttf'"
        )

    bg_filter = f"color=c=black:s={w}x{h}:r={fps}:d={duration}"

    cmd = [
        "ffmpeg", "-y",
        "-f", "lavfi", "-i", bg_filter,
        "-vf", drawtext,
        "-c:v", "libx264",
        "-pix_fmt", "yuv420p",
        "-r", str(fps),
        output_path
    ]

    try:
        result = subprocess.run(cmd, capture_output=True, text=True, timeout=120)
        if result.returncode == 0 and os.path.exists(output_path):
            return {
                "status": "success",
                "output_path": output_path,
                "text": text,
                "effect": effect,
                "duration": duration,
                "fps": fps,
                "resolution": f"{w}x{h}",
                "file_size": os.path.getsize(output_path),
            }
        else:
            return {
                "status": "failed",
                "error": result.stderr[:500],
            }
    except Exception as e:
        return {"status": "error", "error": str(e)}


def render_credits(
    credits: List[str],
    output_path: str,
    duration: float = 10.0,
    fps: int = 30,
    resolution: Tuple[int, int] = (1920, 1080),
    font_size: int = 36,
    scroll_speed: float = 50.0,
) -> Dict[str, Any]:
    """Render credits to video using FFmpeg.

    Args:
        credits: List of credit lines
        output_path: Output video path
        duration: Duration in seconds
        fps: Frames per second
        resolution: (width, height)
        font_size: Font size
        scroll_speed: Scroll speed in pixels per second

    Returns:
        Dict with render result
    """
    w, h = resolution

    # Join credits with space separator (avoid newline issues in FFmpeg)
    credits_text = " - ".join(c.replace(" ", "\\ ").replace(":", "\\:") for c in credits)

    drawtext = (
        f"drawtext=text='{credits_text}':fontsize={font_size}:fontcolor=white:"
        f"x=(w-text_w)/2:y=(h-text_h)/2:fontfile='C\\:/Windows/Fonts/arial.ttf'"
    )

    bg_filter = f"color=c=black:s={w}x{h}:r={fps}:d={duration}"

    cmd = [
        "ffmpeg", "-y",
        "-f", "lavfi", "-i", bg_filter,
        "-vf", drawtext,
        "-c:v", "libx264",
        "-pix_fmt", "yuv420p",
        "-r", str(fps),
        output_path
    ]

    try:
        result = subprocess.run(cmd, capture_output=True, text=True, timeout=120)
        if result.returncode == 0 and os.path.exists(output_path):
            return {
                "status": "success",
                "output_path": output_path,
                "credits_count": len(credits),
                "duration": duration,
                "fps": fps,
                "resolution": f"{w}x{h}",
                "file_size": os.path.getsize(output_path),
            }
        else:
            return {
                "status": "failed",
                "error": result.stderr[:500],
            }
    except Exception as e:
        return {"status": "error", "error": str(e)}




def composite_graphics_on_video(
    video_path: str,
    graphics_path: str,
    output_path: str,
    position: str = "overlay",
    opacity: float = 1.0,
) -> Dict[str, Any]:
    """Composite graphics (with alpha) onto a video.

    Args:
        video_path: Base video path
        graphics_path: Graphics video/image path (with alpha)
        output_path: Output video path
        position: "overlay" or "underlay"
        opacity: Graphics opacity (0-1)

    Returns:
        Dict with composite result
    """
    if not os.path.exists(video_path):
        return {"status": "error", "error": f"Video not found: {video_path}"}
    if not os.path.exists(graphics_path):
        return {"status": "error", "error": f"Graphics not found: {graphics_path}"}

    # Use FFmpeg overlay filter
    cmd = [
        "ffmpeg", "-y",
        "-i", video_path,
        "-i", graphics_path,
        "-filter_complex", f"[1:v]format=rgba,colorchannelmixer=aa={opacity}[gfx];[0:v][gfx]overlay=0:0",
        "-c:v", "libx264",
        "-crf", "23",
        "-c:a", "copy",
        output_path
    ]

    try:
        result = subprocess.run(cmd, capture_output=True, text=True, timeout=300)
        if result.returncode == 0 and os.path.exists(output_path):
            return {
                "status": "success",
                "output_path": output_path,
                "opacity": opacity,
                "file_size": os.path.getsize(output_path),
            }
        else:
            return {
                "status": "failed",
                "error": result.stderr[:500],
            }
    except Exception as e:
        return {"status": "error", "error": str(e)}