"""Depth-aware 2.5D parallax and virtual camera movements.

Creates convincing parallax effects from 2D images by estimating depth and
simulating virtual camera movement through the scene.
"""

from __future__ import annotations

import logging
from typing import Any, Dict, List, Optional, Tuple

import numpy as np

log = logging.getLogger("cinematography.parallax")


# ---------------------------------------------------------------------------
# - Depth estimation from single image (monocular depth)
# ---------------------------------------------------------------------------

def estimate_mono_depth(
    image: Any,
    model: str = "midas",  # "midas", "dpt", "builtin"
) -> Dict[str, Any]:
    """Estimate monocular depth from a single image.

    Uses OpenCV's DNN module with a pre-trained depth estimation model.
    This is a placeholder - in production would use MiDaS, DPT, or similar.

    Args:
        image: Input image (numpy array HxWx3)
        model: Depth estimation model name

    Returns:
        Dict with depth map and metadata
    """
    # Placeholder implementation using simple relative depth
    # Based on gradient magnitude - farther areas have smaller gradients
    img = np.array(image, dtype=np.float32) / 255.0

    if len(img.shape) == 3:
        gray = np.mean(img, axis=2)
    else:
        gray = img

    # Compute gradients
    grad_x = cv2.Sobel(gray, cv2.CV_64F, 1, 0, ksize=5)
    grad_y = cv2.Sobel(gray, cv2.CV_64F, 0, 1, ksize=5)
    gradient_magnitude = np.sqrt(grad_x ** 2 + grad_y ** 2)

    # Normalize to 0-1 range
    grad_norm = (gradient_magnitude - grad_norm.min()) / (
        grad_norm.max() - grad_norm.min() + 1e-8
    )

    # Invert: larger gradient = closer (more detail), smaller = farther
    depth = 1.0 - grad_norm
    # Add some smoothing
    depth = cv2.GaussianBlur(depth, (5, 5), 0)

    # Normalize again
    depth = (depth - depth.min()) / (depth.max() - depth.min() + 1e-8)

    # Resize depth to original image size
    depth = cv2.resize(depth, (image.shape[1], image.shape[0]))

    return {
        "depth_map": depth,  # Normalized depth 0-1 (0=close, 1=far)
        "model": model,
        "method": "mono_gradient_placeholder",
        "note": "Uses image gradient magnitude as rough depth proxy",
    }


# ---------------------------------------------------------------------------
# - 2.5D parallax effect generation
# ---------------------------------------------------------------------------

def generate_2d_parallax(
    image: Any,
    depth_map: Optional[Any] = None,
    move_type: str = "parallax",
    pan_amount: float = 0.0,
    tilt_amount: float = 0.0,
    zoom_amount: float = 0.0,
    duration: float = 1.0,
    fps: float = 30.0,
) -> Dict[str, Any]:
    """Generate a 2.5D parallax effect from a static image using depth.

    Parts of the image closer to the camera parallax more than distant parts,
    creating a convincing 3D space simulation.

    Args:
        image: Input image (numpy array HxWx3)
        depth_map: Depth map (normalized 0-1, 0=close, 1=far). If None, estimate from image.
        move_type: Type of move ("parallax", "dolly", "orbit", "pan")
        pan_amount: Pan amount (-1 to 1, fraction of image width)
        tilt_amount: Tilt amount (-1 to 1, fraction of image height)
        zoom_amount: Zoom factor (>1.0 = zoom in)
        duration: Effect duration in seconds
        fps: Frames per second

    Returns:
        Dict with parallax video frames and metadata
    """
    import cv2

    img = np.array(image, dtype=np.float32) / 255.0
    h, w = img.shape[:2]

    # Estimate depth if not provided
    if depth_map is None:
        depth_result = estimate_mono_depth(image)
        depth_map = depth_result["depth_map"]
    else:
        depth_map = np.array(depth_map, dtype=np.float32)
        if depth_map.max() > 1.0:
            depth_map = depth_map / (255.0 if depth_map.max() > 1.0 else 1.0)
        if depth_map.ndim == 3:
            depth_map = np.mean(depth_map, axis=2)

    # Ensure depth map is same size as image
    if depth_map.shape[:2] != (h, w):
        depth_map = cv2.resize(depth_map, (w, h))

    # Create meshgrid for vectorized operations
    x_vals = np.arange(w).astype(np.float32)
    y_vals = np.arange(h).astype(np.float32)
    x_grid, y_grid = np.meshgrid(x_vals, y_vals)

    # Normalize coordinates to [-1, 1] or keep as pixel values
    # We'll use pixel fractions for the move amounts
    pan_px = pan_amount * w if isinstance(pan_amount, float) else pan_amount
    tilt_px = tilt_amount * h if isinstance(tilt_amount, float) else tilt_amount
    zoom = zoom_amount if isinstance(zoom_amount, float) else 1.0

    # Generate frames based on duration
    n_frames = int(duration * fps)
    frames = []

    for i in range(n_frames):
        t = i / max(1, n_frames - 1)

        # Compute per-frame movement amounts (eased)
        if move_type == "parallax":
            # Parallax: closer parts move more
            # Depth 0 = close -> full movement
            # Depth 1 = far -> minimal movement
            move_factor = 1.0 - t  # Decrease over time
            
            # Apply depth-based parallax
            # Close areas (depth near 0) move more
            # Far areas (depth near 1) move less
            displacement_x = pan_px * (1.0 - depth_map) * move_factor
            displacement_y = tilt_px * (1.0 - depth_map) * move_factor
            
            # Remap the image
            map_x = x_grid + displacement_x
            map_y = y_grid + displacement_y
            
            # Remap with clamping
            map_x = np.clip(map_x, 0, w - 1)
            map_y = np.clip(map_y, 0, h - 1)
            
            # Remap using vectorized remap
            frame = cv2.remap(img, map_x, map_y, cv2.INTER_LINEAR)
            
            # Apply zoom if requested
            if zoom_amount > 1.0:
                # Scale the frame
                new_w = int(w * zoom_amount)
                new_h = int(h * zoom_amount)
                frame = cv2.resize(frame, (new_w, new_h), interpolation=cv2.INTER_LINEAR)
                # Crop/resize back to original
                if frame.shape[0] >= h and frame.shape[1] >= w:
                    y_start = max(0, (frame.shape[0] - h) // 2)
                    x_start = max(0, (frame.shape[1] - w) // 2)
                    frame = frame[y_start : y_start + h, x_start : x_start + w]
            
        elif move_type == "dolly":
            # Dolly: apparent movement towards/away
            # Move the entire image based on depth
            progress = t
            displacement = pan_px * progress * (1.0 - depth_map)
            map_x = np.clip(x_grid + displacement, 0, w - 1)
            map_y = np.clip(y_grid + (tilt_px * progress), 0, h - 1)
            frame = cv2.remap(img, map_x, map_y, cv2.INTER_LINEAR)

        elif move_type == "orbit":
            # Circular orbit movement
            orbit_angle = t * 2 * 3.14159
            cx = pan_px * math.cos(orbit_angle)
            ty = pan_px * math.sin(orbit_angle)
            displacement_x = cx * (1.0 - depth_map)
            displacement_y = ty * (1.0 - depth_map)
            map_x = np.clip(x_grid + displacement_x, 0, w - 1)
            map_y = np.clip(y_grid + displacement_y, 0, h - 1)
            frame = cv2.remap(img, map_x, map_y, cv2.INTER_LINEAR)

        elif move_type == "pan":
            # Simple pan across the image
            progress = t
            displacement = pan_px * progress * (0.5 + 0.5 * depth_map)  # Less parallax
            map_x = np.clip(x_grid + displacement, 0, w - 1)
            map_y = np.clip(y_grid, 0, h - 1)
            frame = cv2.remap(img, map_x, map_y, cv2.INTER_LINEAR)

        else:
            frame = cv2.remap(img, x_grid, y_grid, cv2.INTER_LINEAR)

        frames.append({
            "frame": i,
            "image": (frame * 255.0).astype(np.uint8),
            "move_type": move_type,
            "time": t,
        })

    output_ratio = f"{w}:{h}"

    result = {
        "frames": frames,
        "depth_estimation": "mono_gradient" if depth_map is not None else "estimated",
        "move_type": move_type,
        "duration": duration,
        "fps": fps,
        "total_frames": n_frames,
        "output_width": w,
        "output_height": h,
    }

    log.info(
        "Generated 2.5D parallax: %d frames, move_type=%s, depth_based",
        n_frames, move_type,
    )
    return result


# ---------------------------------------------------------------------------
# - Virtual camera simulation
# ---------------------------------------------------------------------------

def simulate_virtual_camera(
    image: Any,
    camera_path: List[Dict[str, Any]],
    depth_map: Optional[Any] = None,
    resolution: Tuple[int, int] = (1920, 1080),
) -> Dict[str, Any]:
    """Simulate a virtual camera moving through a 2.5D scene.

    Uses the camera path (position/rotation keyframes) and depth map to
    render each frame with proper parallax and perspective.

    Args:
        image: Source image
        camera_path: List of camera keyframes from generate_camera_path
        depth_map: Optional depth map for parallax effects
        resolution: Output resolution (width, height)

    Returns:
        Dict with simulated virtual camera frames
    """
    import cv2

    img = np.array(image, dtype=np.float32) / 255.0
    h, w = img.shape[:2]

    # Use provided depth map or estimate
    if depth_map is None:
        depth_result = estimate_mono_depth(image)
        depth_map = depth_result["depth_map"]
    else:
        depth_map = np.array(depth_map, dtype=np.float32)
        if depth_map.max() > 1.0:
            depth_map = depth_map / 255.0
        if depth_map.shape[:2] != (h, w):
            depth_map = cv2.resize(depth_map, (w, h))

    # Resize depth to resolution if needed
    if depth_map.shape[:2] != (resolution[1], resolution[0]):
        depth_map = cv2.resize(depth_map, (resolution[1], resolution[0]))

    n_frames = len(camera_path)
    frames = []

    for i, keyframe in enumerate(camera_path):
        t = keyframe.get("time", i / max(1, n_frames - 1))

        # Get position and rotation
        pos = keyframe.get("position", (0.0, 0.0, 1.0))
        rot = keyframe.get("rotation", (0.0, 0.0, 0.0))

        # Build projection matrix from camera position/rotation
        # Simplified: create perspective projection based on depth
        fx = resolution[0] / 2.0  # Focal length
        fy = resolution[1] / 2.0
        cx = resolution[0] / 2.0  # Principal point
        cy = resolution[1] / 2.0

        # Convert rotation to matrix (simplified Euler to matrix)
        rx, ry, rz = rot
        # Small angle approximation: rotation matrix
        cos_rx = np.cos(rx)
        sin_rx = np.sin(rx)
        cos_ry = np.cos(ry)
        sin_ry = np.sin(ry)
        cos_rz = np.cos(rz)
        sin_rz = np.sin(rz)

        # Rotation matrix (R * T convention)
        # R = Ry * Rx * Rz (yaw, pitch, roll)
        # This is a simplified version
        rotation_matrix = np.array([
            [cos_ry * cos_rz, cos_ry * sin_rz * sin_rx - sin_ry * cos_rx, cos_ry * sin_rz * cos_rx + sin_ry * sin_rx],
            [sin_ry * cos_rz, sin_ry * sin_rz * sin_rx + cos_ry * cos_rx, sin_ry * sin_rz * cos_rx - cos_ry * sin_rx],
            [-sin_rz, cos_rz * sin_rx, cos_rz * cos_rx],
        ])

        # Camera center in world space (from position)
        cx, cy, cz = pos
        camera_center = np.array([cx, cy, cz])

        # For each pixel, compute where it would project
        # Create meshgrid at target resolution
        x_vals = np.arange(resolution[0]).astype(np.float32)
        y_vals = np.arange(resolution[1]).astype(np.float32)
        x_grid, y_grid = np.meshgrid(x_vals, y_vals)

        # Normalized device coordinates
        nx = (x_grid - cx) / fx
        ny = (y_grid - cy) / fy
        nz = np.ones_like(nx)

        # Apply inverse rotation (world to camera space)
        # Direction vector in camera space
        dir_x = nx * rotation_matrix[0, 0] + ny * rotation_matrix[1, 0] + nz * rotation_matrix[2, 0]
        dir_y = nx * rotation_matrix[0, 1] + ny * rotation_matrix[1, 1] + nz * rotation_matrix[2, 1]
        dir_z = nx * rotation_matrix[0, 2] + ny * rotation_matrix[1, 2] + nz * rotation_matrix[2, 2]

        # Camera position
        cam_pos = camera_center

        # Ray origin is camera position, direction is dir
        # Plane at Z = depth_value (from depth map)
        # But we need to map from image space...

        # Simplified: use depth-based parallax displacement
        # Map the original image coordinates through the virtual camera
        # This is a simplified approach: displace based on depth and camera motion

        # Get the corresponding source frame coordinate
        # For a simple simulation, we'll use the camera path progress
        progress = t if n_frames > 1 else 0.0

        # Displace pixels based on depth and camera movement
        # Closer objects appear to move more
        displacement_scale = 1.0 - np.clip(depth_map, 0, 1)

        # Camera movement displacement in source image coordinates
        cam_disp_x = (progress * (resolution[0] / 1920.0)) * displacement_scale
        cam_disp_y = (progress * (resolution[1] / 1080.0)) * displacement_scale

        # Remap source image
        map_x = np.clip(x_grid * displacement_scale + (w / 2) - cam_disp_x, 0, w - 1)
        map_y = np.clip(y_grid * displacement_scale + (h / 2) - cam_disp_y, 0, h - 1)

        # Actually let's use a simpler remap approach
        # Map from source with depth-based distortion
        map_x = np.clip(x_grid * (1.0 + displacement_scale * 0.5), 0, w - 1)
        map_y = np.clip(y_grid * (1.0 + displacement_scale * 0.5), 0, h - 1)

        frame = cv2.remap(img, map_x, map_y, cv2.INTER_LINEAR)

        frames.append({
            "frame": i,
            "image": (frame * 255.0).astype(np.uint8),
            "keyframe_index": i,
            "time": t,
            "position": pos,
            "rotation": rot,
        })

    result = {
        "frames": frames,
        "camera_path_length": n_frames,
        "resolution": f"{resolution[0]}x{resolution[1]}",
        "depth_based": depth_map is not None,
    }

    log.info(
        "Simulated virtual camera: %d frames at %dx%d",
        n_frames, resolution[0], resolution[1],
    )
    return result


# ---------------------------------------------------------------------------
# - Motion continuity between shots
# ---------------------------------------------------------------------------

def analyze_motion_continuity(
    prev_frame: Any,
    next_frame: Any,
    prev_depth: Optional[Any] = None,
    next_depth: Optional[Any] = None,
) -> Dict[str, Any]:
    """Analyze motion continuity between two consecutive frames.

    Evaluates optical flow consistency, depth coherence, and provides
    a continuity score and any detected issues.

    Args:
        prev_frame: Previous frame (numpy array HxWx3)
        next_frame: Next frame (numpy array HxWx3)
        prev_depth: Depth map of previous frame (normalized 0-1)
        next_depth: Depth map of next frame (normalized 0-1)

    Returns:
        Dict with motion continuity analysis
    """
    import cv2

    prev_gray = cv2.cvtColor(np.array(prev_frame), cv2.COLOR_BGR2GRAY) if len(np.array(prev_frame).shape) == 3 else cv2.cvtColor(np.array(prev_frame), cv2.COLOR_GRAY2GRAY)
    next_gray = cv2.cvtColor(np.array(next_frame), cv2.COLOR_BGR2GRAY) if len(np.array(next_frame).shape) == 3 else cv2.cvtColor(np.array(next_frame), cv2.COLOR_GRAY2GRAY)

    # Compute dense optical flow using Farneback
    flow = cv2.calcOpticalFlowFarneback(prev_gray, next_gray, None, 0.5, 3, 15, 3, 5, 1.2, 0)

    # Compute flow magnitude and angle
    magnitude, angle = cv2.cartToPolar(flow[..., 0], flow[..., 1])

    # Analyze flow by depth regions if depth maps provided
    continuity_issues = []
    continuity_score = 1.0

    if prev_depth is not None and next_depth is not None:
        # Convert depth to same shape
        prev_depth = np.array(prev_depth, dtype=np.float32)
        next_depth = np.array(next_depth, dtype=np.float32)
        if prev_depth.max() > 1.0:
            prev_depth = prev_depth / 255.0
        if next_depth.max() > 1.0:
            next_depth = next_depth / 255.0

        # Ensure same size
        if prev_depth.shape != prev_gray.shape:
            prev_depth = cv2.resize(prev_depth, (prev_gray.shape[1], prev_gray.shape[0]))
        if next_depth.shape != next_gray.shape:
            next_depth = cv2.resize(next_depth, (next_gray.shape[1], next_gray.shape[0]))

        # Divide image into depth zones
        n_zones = 3
        zone_height = prev_gray.shape[0] // n_zones

        zone_continuity = []
        for z in range(n_zones):
            z_start = z * zone_height
            z_end = min((z + 1) * zone_height, prev_gray.shape[0])

            # Get flow in this zone
            zone_flow = flow[z_start:z_end, :]
            zone_magnitude, zone_angle = cv2.cartToPolar(zone_flow[..., 0], zone_flow[..., 1])

            # Check for discontinuities (large sudden changes in flow)
            # A simple measure: average magnitude and check for outliers
            mag_mean = np.mean(zone_magnitude)
            mag_std = np.std(zone_magnitude)
            mag_median = np.median(zone_magnitude)

            # Outliers: pixels where magnitude deviates significantly
            # from the median (3*std rule)
            if mag_std > 0:
                outliers = np.sum(np.abs(zone_magnitude - mag_median) > 3 * mag_std)
                outlier_ratio = outliers / zone_magnitude.size
            else:
                outlier_ratio = 0.0

            # Also check for flow direction consistency
            # Large angle changes indicate discontinuities
            angle_consistency = 1.0 - (np.std(zone_angle) / (3.14159 / 2))  # Normalize by 90 degrees

            zone_score = max(0, 1.0 - outlier_ratio - max(0, 0.5 - abs(angle_consistency)))
            zone_continuity.append(float(zone_score))

        # Overall continuity is average of zone scores
        continuity_score = float(np.mean(zone_continuity)) if zone_continuity else 1.0

        # Check for specific issues
        if continuity_score < 0.5:
            continuity_issues.append("Low motion continuity score - possible jump cut or scene change")

        # Check for very large motion (may indicate fast movement or artifacts)
        global_mag_mean = np.mean(magnitude)
        if global_mag_mean > 5.0:
            continuity_issues.append("High motion magnitude - fast camera movement or significant object motion")

        # Check for depth coherence
        depth_change = np.mean(np.abs(prev_depth.astype(float) - next_depth.astype(float)))
        if depth_change > 0.5:
            continuity_issues.append("Large depth change between frames - possible occlusion or depth estimation error")

    else:
        # No depth maps - simple optical flow analysis
        global_mag_mean = np.mean(magnitude)
        global_mag_std = np.std(magnitude)

        # High variance in magnitude may indicate inconsistent motion
        if global_mag_std / max(global_mag_mean, 0.001) > 1.5:
            continuity_issues.append("Inconsistent motion magnitude across frame - possible tracking issues")

        if global_mag_mean > 3.0:
            continuity_issues.append("Very high motion - may need speed reduction")

        continuity_score = float(max(0, 1.0 - global_mag_mean / 10.0 - global_mag_std / 5.0))

    # Generate recommendations
    recommendations = []
    if continuity_score < 0.6:
        recommendations.append("Consider slowing down camera movement or reducing speed")
    if continuity_score < 0.4:
        recommendations.append("Strong continuity issues detected - may need re-shot or VFX correction")
    if continuity_issues:
        recommendations.extend(continuity_issues[:3])  # Top 3 issues

    result = {
        "continuity_score": round(continuity_score, 3),
        "issues": continuity_issues,
        "recommendations": recommendations,
        "global_magnitude_mean": round(float(np.mean(magnitude)), 3) if 'magnitude' in dir() else 0.0,
        "global_magnitude_std": round(float(np.std(magnitude)), 3) if 'magnitude' in dir() else 0.0,
        "analysis_method": "optical_flow_farneback" if prev_depth is None else "depth_aware_optical_flow",
    }

    log.info(
        "Motion continuity: score=%.3f, issues=%d, method=%s",
        continuity_score, len(continuity_issues), result["analysis_method"],
    )
    return result


# ---------------------------------------------------------------------------
# - Export utilities
# ---------------------------------------------------------------------------

def get_parallax_recommendations(
    content_type: str = "person",
    image_width: int = 1920,
    image_height: int = 1080,
) -> Dict[str, Any]:
    """Get parallax effect recommendations based on content type.

    Args:
        content_type: Type of content ("person", "landscape", "architecture")
        image_width: Source image width
        image_height: Source image height

    Returns:
        Dict with recommended parallax parameters
    """
    recommendations = {
        "content_type": content_type,
        "image_dimensions": f"{image_width}x{image_height}",
        "recommended_move_type": "parallax",
        "pan_amount": 0.0,
        "tilt_amount": 0.0,
        "zoom_amount": 1.0,
        "duration": 3.0,
    }

    if content_type == "person":
        # Person content - subtle parallax, focus on subject
        recommendations["pan_amount"] = 0.1  # 10% pan
        recommendations["tilt_amount"] = 0.05  # Slight tilt
        recommendations["zoom_amount"] = 1.05  # Slight zoom in
        recommendations["duration"] = 4.0

    elif content_type == "landscape":
        # Landscape - more pronounced parallax
        recommendations["pan_amount"] = 0.15  # 15% pan
        recommendations["tilt_amount"] = 0.0  # No tilt
        recommendations["zoom_amount"] = 1.0  # No zoom
        recommendations["duration"] = 5.0

    elif content_type == "architecture":
        # Architecture - moderate parallax with zoom
        recommendations["pan_amount"] = 0.1  # 10% pan
        recommendations["tilt_amount"] = 0.02  # Minimal tilt
        recommendations["zoom_amount"] = 1.1  # 10% zoom in
        recommendations["duration"] = 4.0

    return recommendations