"""Camera movement planning for cinematography.

Provides intelligent camera movement patterns (dolly, pan, tilt, orbit, crane,
tracking) with path planning and virtual camera control for 2.5D and full 3D
simulation.
"""

from __future__ import annotations

import logging
from typing import Any, Dict, List, Optional, Tuple

import numpy as np

log = logging.getLogger("cinematography.camera")


# ---------------------------------------------------------------------------
# - Camera movement types
# ---------------------------------------------------------------------------

CAMERA_MOVE_DOLLY = "dolly"       # Camera moving towards/away from subject
CAMERA_MOVE_PAN = "pan"           # Horizontal rotation
CAMERA_MOVE_TILT = "tilt"         # Vertical rotation
CAMERA_MOVE_ORBIT = "orbit"       # Circular around subject
CAMERA_MOVE_CRANE = "crane"       # Vertical movement
CAMERA_MOVE_TRACK = "track"       # Following a moving subject
CAMERA_MOVE_ZOOM = "zoom"         # Lens zoom (not physical movement)
CAMERA_MOVE_PULL_BACK = "pull_back"  # Reverse dolly

# Standard camera move patterns
CAMERA_MOVEMENT_PRESETS: Dict[str, Dict[str, Any]] = {
    "subtle_dolly": {
        "type": CAMERA_MOVE_DOLLY,
        "distance": 0.1,       # 10% of frame
        "duration": 2.0,       # seconds
        "easing": "ease_in_out",
    },
    "orbit_subject": {
        "type": CAMERA_MOVE_ORBIT,
        "radius": 5.0,         # Units around subject
        "duration": 5.0,
        "easing": "linear",
    },
    "dolly_zoom": {
        "type": CAMERA_MOVE_DOLLY,
        "combine_with": CAMERA_MOVE_ZOOM,
        "distance": 0.25,
        "zoom_factor": 2.0,
        "duration": 3.0,
    },
    "slow_pan": {
        "type": CAMERA_MOVE_PAN,
        "angle": 30.0,          # degrees
        "duration": 4.0,
        "easing": "ease_out",
    },
    "crane_up": {
        "type": CAMERA_MOVE_CRANE,
        "height_change": 10.0,  # Units
        "duration": 6.0,
        "easing": "ease_out",
    },
}


# ---------------------------------------------------------------------------
# - Camera move path generation
# ---------------------------------------------------------------------------

def generate_camera_path(
    move_type: str,
    duration: float,
    fps: float = 30.0,
    **params: Any,
) -> List[Dict[str, Any]]:
    """Generate a camera path (position/rotation keyframes) for a given move type.

    Args:
        move_type: Type of camera movement (dolly, pan, tilt, orbit, crane, track)
        duration: Duration in seconds
        fps: Frames per second
        **params: Move-specific parameters

    Returns:
        List of keyframe dicts with frame, position, rotation
    """
    n_frames = int(duration * fps)
    keyframes = []

    if move_type == CAMERA_MOVE_DOLLY:
        # Z-axis movement towards/away from subject
        distance = params.get("distance", 0.1)  # Fraction of depth
        easing = params.get("easing", "linear")
        for i in range(n_frames):
            t = i / max(1, n_frames - 1)
            # Apply easing
            if easing == "ease_in":
                t = t ** 2
            elif easing == "ease_out":
                t = 1 - (1 - t) ** 2
            elif easing == "ease_in_out":
                t = t if t < 0.5 else 1 - (1 - t) ** 2
                t = t * 2 if t < 0.5 else 2 * (1 - t)
            
            # Z position: start at 1.0, move by distance
            z_pos = 1.0 - t * distance
            keyframes.append({
                "frame": i,
                "position": (0.0, 0.0, z_pos),  # X, Y, Z in camera space
                "rotation": (0.0, 0.0, 0.0),
                "move_type": move_type,
            })

    elif move_type == CAMERA_MOVE_PAN:
        # Horizontal rotation
        angle = params.get("angle", 30.0)  # degrees
        angle_rad = np.radians(angle)
        for i in range(n_frames):
            t = i / max(1, n_frames - 1)
            if params.get("easing") == "ease_in_out":
                t = t if t < 0.5 else 1 - (1 - t) ** 2
                t = t * 2 if t < 0.5 else 2 * (1 - t)
            
            rotation_y = t * angle_rad
            keyframes.append({
                "frame": i,
                "position": (0.0, 0.0, 1.0),  # Fixed Z
                "rotation": (0.0, rotation_y, 0.0),  # Pan rotation
                "move_type": move_type,
            })

    elif move_type == CAMERA_MOVE_TILT:
        # Vertical rotation (up/down)
        angle = params.get("angle", 20.0)  # degrees
        angle_rad = np.radians(angle)
        for i in range(n_frames):
            t = i / max(1, n_frames - 1)
            if params.get("easing") == "ease_in_out":
                t = t if t < 0.5 else 1 - (1 - t) ** 2
                t = t * 2 if t < 0.5 else 2 * (1 - t)
            
            rotation_x = -t * angle_rad  # Negative = look up
            keyframes.append({
                "frame": i,
                "position": (0.0, 0.0, 1.0),
                "rotation": (rotation_x, 0.0, 0.0),  # Tilt rotation
                "move_type": move_type,
            })

    elif move_type == CAMERA_MOVE_ORBIT:
        # Circular orbit around subject
        radius = params.get("radius", 5.0)
        duration_sec = params.get("duration", 5.0)
        orbit_duration = params.get("orbit_duration", duration_sec)
        clockwise = params.get("clockwise", True)
        
        # If orbit_duration differs from total duration, we have multiple orbits
        orbits = duration / max(0.01, orbit_duration)
        steps_per_orbit = int(orbit_duration * fps)
        
        for i in range(n_frames):
            # Which orbit are we in?
            orbit_idx = i // steps_per_orbit
            within_orbit = i % steps_per_orbit
            t = within_orbit / max(1, steps_per_orbit - 1)
            
            # Angle depends on orbit and position within orbit
            if clockwise:
                total_angle = orbit_idx * 2 * np.pi + t * 2 * np.pi
            else:
                total_angle = orbit_idx * 2 * np.pi - t * 2 * np.pi
            
            x = radius * np.cos(total_angle)
            y = radius * np.sin(total_angle)
            
            keyframes.append({
                "frame": i,
                "position": (x, y, 1.0),  # Orbit position
                "rotation": (0.0, 0.0, 0.0),
                "move_type": move_type,
            })

    elif move_type == CAMERA_MOVE_CRANE:
        # Vertical movement (height change)
        height_change = params.get("height_change", 10.0)
        easing = params.get("easing", "ease_out")
        for i in range(n_frames):
            t = i / max(1, n_frames - 1)
            if easing == "ease_out":
                t = 1 - (1 - t) ** 2
            elif easing == "ease_in":
                t = t ** 2
            
            height = height_change * t
            keyframes.append({
                "frame": i,
                "position": (0.0, height, 1.0),  # X, Y(vertical), Z
                "rotation": (0.0, 0.0, 0.0),
                "move_type": move_type,
            })

    elif move_type == CAMERA_MOVE_TRACK:
        # Following a moving subject
        # Simplified: linear motion in X with Z adjustment to keep subject framed
        for i in range(n_frames):
            t = i / max(1, n_frames - 1)
            # X position moves across frame
            x = t * 10  # 10 units of motion
            # Z adjusts to keep subject in frame (simplified)
            z = 1.0 - t * 0.5  # Slightly move closer
            keyframes.append({
                "frame": i,
                "position": (x, 0.0, z),
                "rotation": (0.0, 0.0, 0.0),
                "move_type": move_type,
            })

    else:
        log.warning("Unknown camera move type: %s", move_type)

    return keyframes


# ---------------------------------------------------------------------------
# - Camera move interpolation and execution
# ---------------------------------------------------------------------------

def interpolate_camera_moves(
    move1: Dict[str, Any],
    move2: Dict[str, Any],
    blend: float = 1.0,
) -> List[Dict[str, Any]]:
    """Interpolate between two camera moves for smooth transitions.

    Args:
        move1: First camera move keyframes
        move2: Second camera move keyframes
        blend: Blend factor (0.0 = move1 only, 1.0 = move2 only)

    Returns:
        Interpolated camera path
    """
    if not move1 or not move2:
        return move1 or move2 or []

    # Simple interpolation: blend corresponding keyframes
    min_len = min(len(move1), len(move2))
    interpolated = []

    for i in range(min_len):
        k1 = move1[i]
        k2 = move2[i]
        
        # Interpolate position
        pos1 = k1.get("position", (0.0, 0.0, 1.0))
        pos2 = k2.get("position", (0.0, 0.0, 1.0))
        interpolated_pos = tuple(
            (1 - blend) * p1 + blend * p2 for p1, p2 in zip(pos1, pos2)
        )
        
        # Interpolate rotation
        rot1 = k1.get("rotation", (0.0, 0.0, 0.0))
        rot2 = k2.get("rotation", (0.0, 0.0, 0.0))
        interpolated_rot = tuple(
            (1 - blend) * r1 + blend * r2 for r1, r2 in zip(rot1, rot2)
        )
        
        interpolated.append({
            "frame": k1.get("frame", i),
            "position": interpolated_pos,
            "rotation": interpolated_rot,
            "move_type": k1.get("move_type", "unknown"),
        })

    # Append remaining frames from the longer move
    if len(move1) > len(move2):
        interpolated.extend(move1[len(move2):])
    elif len(move2) > len(move1):
        interpolated.extend(move2[len(move1):])

    return interpolated


# ---------------------------------------------------------------------------
# - Cinematic camera move planner
# ---------------------------------------------------------------------------

def plan_cinematic_moves(
    shot_description: str,
    subject_info: Optional[Dict[str, Any]] = None,
    target_ratio: Tuple[int, int] = (16, 9),
    duration: float = 5.0,
    fps: float = 30.0,
    style: str = "standard",
) -> Dict[str, Any]:
    """Plan a sequence of camera movements for a shot based on description.

    Uses the shot description and subject information to select appropriate
    camera moves that enhance the cinematic quality.

    Args:
        shot_description: Natural language description of the shot
        subject_info: Detected subject info (center, size, etc.)
        target_ratio: Target aspect ratio for the shot
        duration: Total shot duration in seconds
        fps: Frames per second
        style: Camera style ("standard", "cinematic", "dynamic", "static")

    Returns:
        Dict with planned camera moves and parameters
    """
    brief_lower = shot_description.lower()

    # Determine move sequence based on shot content
    moves = []

    # Default: a simple subtle dolly if no specific patterns detected
    if style == "standard":
        moves.append({
            "type": CAMERA_MOVE_DOLLY,
            "params": {"distance": 0.1, "easing": "ease_in_out", "duration": duration},
        })
    elif style == "cinematic":
        # Classic cinematic: slow pan + subtle dolly
        moves.append({
            "type": CAMERA_MOVE_PAN,
            "params": {"angle": 20.0, "easing": "ease_out", "duration": duration * 0.6},
        })
        moves.append({
            "type": CAMERA_MOVE_DOLLY,
            "params": {"distance": 0.15, "easing": "ease_in_out", "duration": duration * 0.4},
        })
    elif style == "dynamic":
        # More aggressive moves
        moves.append({
            "type": CAMERA_MOVE_TRACK,
            "params": {"duration": duration},
        })
        moves.append({
            "type": CAMERA_MOVE_ORBIT,
            "params": {"radius": 3.0, "duration": duration, "orbit_duration": duration},
        })
    elif style == "static":
        # No camera movement, just a zoom
        moves.append({
            "type": CAMERA_MOVE_ZOOM,
            "params": {"zoom_factor": 1.0, "duration": duration},
        })

    # Subject-aware adjustments
    if subject_info:
        # If subject is off-center, add compensating move
        if subject_info.get("center_x", 0.5) < 0.3:
            # Subject on left - add rightward pan
            moves.append({
                "type": CAMERA_MOVE_PAN,
                "params": {"angle": 10.0, "easing": "ease_out", "duration": duration * 0.3},
            })
        elif subject_info.get("center_x", 0.5) > 0.7:
            # Subject on right - add leftward pan
            moves.append({
                "type": CAMERA_MOVE_PAN,
                "params": {"angle": -10.0, "easing": "ease_out", "duration": duration * 0.3},
            })

    # Generate keyframes for each move
    planned_path = []
    for move in moves:
        keyframes = generate_camera_path(
            move["type"],
            params=move["params"],
            duration=duration,
            fps=fps,
        )
        planned_path.append({
            "move_type": move["type"],
            "keyframes": keyframes,
            "move_params": move["params"],
        })

    result = {
        "shot_description": shot_description,
        "target_ratio": f"{target_ratio[0]}:{target_ratio[1]}",
        "duration": duration,
        "fps": fps,
        "style": style,
        "subject_info": subject_info,
        "camera_moves": planned_path,
        "total_keyframes": sum(len(p["keyframes"]) for p in planned_path),
    }

    log.info(
        "Planned %d camera moves, %d total keyframes for '%s' (%s style)",
        len(planned_path),
        result["total_keyframes"],
        shot_description[:30],
        style,
    )
    return result


# ---------------------------------------------------------------------------
# - Preset camera move generators
# ---------------------------------------------------------------------------

def generate_dolly_zoom_path(
    duration: float = 3.0,
    fps: float = 30.0,
    zoom_factor: float = 2.0,
) -> List[Dict[str, Any]]:  # pragma: no cover
    """Generate a dolly-zoom (Vertigo effect) camera path.

    Args:
        duration: Duration in seconds
        fps: Frames per second
        zoom_factor: How much to zoom (2.0 = double focal length)

    Returns:
        Camera path keyframes
    """
    n_frames = int(duration * fps)
    keyframes = []

    # Dolly moves out while zoom moves in inversely
    for i in range(n_frames):
        t = i / max(1, n_frames - 1)
        # Ease out for natural feel
        t = 1 - (1 - t) ** 2
        
        # Dolly: move out by t * 0.5 units
        z = 1.0 + t * 0.5
        # Zoom: inverse of dolly movement
        zoom = zoom_factor ** (1.0 - t)
        
        keyframes.append({
            "frame": i,
            "position": (0.0, 0.0, z),
            "rotation": (0.0, 0.0, 0.0),
            "zoom": zoom,
            "move_type": CAMERA_MOVE_DOLLY,
        })

    return keyframes


def generate_orbit_path(
    subject_position: Tuple[float, float] = (0.5, 0.5),
    radius: float = 5.0,
    duration: float = 5.0,
    fps: float = 30.0,
    elevation: float = 1.5,
) -> List[Dict[str, Any]]:  # pragma: no cover
    """Generate an orbit camera path around a subject.

    Args:
        subject_position: Normalized (x, y) of subject in frame
        radius: Orbit radius in camera space units
        duration: Duration in seconds
        fps: Frames per second
        elevation: Vertical elevation angle (radians) looking down

    Returns:
        Camera path keyframes with position and target
    """
    n_frames = int(duration * fps)
    keyframes = []

    import math

    for i in range(n_frames):
        t = i / max(1, n_frames - 1)
        # Angle around the subject
        angle = t * 2 * math.pi
        
        # Position on orbit circle
        x = radius * math.cos(angle)
        y = radius * math.sin(angle)
        
        # Target looks at subject position (normalized to some units)
        # Convert normalized subject position to camera space
        tx = subject_position[0] * 10  # Scale to roughly same units
        ty = subject_position[1] * 10
        tz = -elevation  # Looking down at subject
        
        keyframes.append({
            "frame": i,
            "position": (x, y, elevation),
            "target": (tx, ty, tz),
            "move_type": CAMERA_MOVE_ORBIT,
        })

    return keyframes


# ---------------------------------------------------------------------------
# - Export utilities
# ---------------------------------------------------------------------------

def get_camera_move_recommendations(
    content_type: str = "general",
    subject_position: Optional[Tuple[float, float]] = None,
) -> Dict[str, Any]:
    """Recommend camera moves based on content type and subject position.

    Args:
        content_type: Type of content ("person", "landscape", "action", "dialogue")
        subject_position: Normalized (x, y) of main subject (0-1)

    Returns:
        Dict with recommended move types and parameters
    """
    recommendations = {
        "content_type": content_type,
        "subject_position": subject_position or (0.5, 0.5),
        "recommended_moves": [],
        "reasoning": "",
    }

    sx, sy = subject_position if subject_position else (0.5, 0.5)

    if content_type == "person":
        # Person-centric content
        if sx < 0.3:
            recommendations["recommended_moves"].append({
                "move": "pan_right",
                "move_type": "pan",
                "reason": "Subject on left, pan to keep in frame",
            })
        elif sx > 0.7:
            recommendations["recommended_moves"].append({
                "move": "pan_left",
                "move_type": "pan",
                "reason": "Subject on right, pan to keep in frame",
            })
        
        # Always add subtle dolly for depth
        recommendations["recommended_moves"].append({
            "move": "subtle_dolly",
            "move_type": "dolly",
            "reason": "Add depth and cinematic quality",
        })
        
        if sy < 0.3:
            recommendations["recommended_moves"].append({
                "move": "tilt_up",
                "move_type": "tilt",
                "reason": "Subject high in frame, tilt down",
            })
        elif sy > 0.7:
            recommendations["recommended_moves"].append({
                "move": "tilt_down",
                "move_type": "tilt",
                "reason": "Subject low in frame, tilt up",
            })

    elif content_type == "landscape":
        # Landscape - subtle orbit or pan
        recommendations["recommended_moves"].append({
            "move": "slow_orbit",
            "move_type": "orbit",
            "reason": "Reveal scene context slowly",
        })
        recommendations["recommended_moves"].append({
            "move": " gentle_pan",
            "move_type": "pan",
            "reason": "Cross the scene horizontally",
        })

    elif content_type == "action":
        # Action needs dynamic moves
        recommendations["recommended_moves"].append({
            "move": "track_subject",
            "move_type": "track",
            "reason": "Follow moving subject",
        })
        recommendations["recommended_moves"].append({
            "move": "quick_pan",
            "move_type": "pan",
            "reason": "Convey speed and urgency",
        })

    elif content_type == "dialogue":
        # Dialogue - static or subtle moves
        recommendations["recommended_moves"].append({
            "move": "static_shot",
            "move_type": "none",
            "reason": "Keep focus on speakers, minimal movement",
        })
        recommendations["recommended_moves"].append({
            "move": "subtle_nod",
            "move_type": "tilt",
            "reason": "Subtle attention shifts",
        })

    return recommendations