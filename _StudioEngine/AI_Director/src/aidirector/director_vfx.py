"""AI Director integration for VFX and CGI workflow intelligence.

The Director analyzes creative briefs and available footage to decide:
# - Whether Blender is required
# - Whether ComfyUI is appropriate
# - Whether conventional compositing is preferable
# - Which tracking and masking operations are needed
# - Which effects are suitable for the available footage
# - Which operations require user approval
"""

from __future__ import annotations

import logging
from typing import Any, Dict, List, Optional, Tuple

from ..vfx_engine import (
    chroma_key, remove_object, track_object, camera_track,
    replace_screen, composite_environment, add_light_rays,
    generate_particles, update_particles, add_shadow, add_reflection,
    vfx_pipeline, get_vfx_recommendations
)
from ..blender_cgi_engine import (
    blender_version_check, blender_execute_script,
    create_procedural_scene, animate_camera,
    create_3d_text, create_material, render_scene,
    blender_cgi_pipeline
)
from ..cinematic_compositing import (
    cinematic_composite, match_colour_temperature,
    add_composite_shadow, add_composite_reflection,
    cinematic_compositing_pipeline
)
from ..motion_graphics import (
    animate_title, create_lower_third, animate_logo,
    kinetic_typography, create_hud_element, create_opening_sequence,
    get_motion_graphics_recommendations
)

log = logging.getLogger("director.vfx")


# ---------------------------------------------------------------------------
# Director VFX Selection
# ---------------------------------------------------------------------------

def director_vfx_select(
    brief: str,
    has_footage: bool = False,
    has_green_screen: bool = False,
    has_cgi_capability: bool = False,
    footage_info: Optional[Dict[str, Any]] = None,
    target_output: str = "cinema",  # "cinema", "web", "broadcast"
) -> Dict[str, Any]:
    """AI Director selects appropriate VFX workflow based on brief and resources.

    Chooses between:
# - Conventional compositing (green screen, object removal)
# - Blender CGI generation
# - ComfyUI generative assets
# - Motion graphics (titles, lower thirds)
# - Combination approach

    Args:
        brief: User's creative brief
        has_footage: Whether live-action footage is available
        has_green_screen: Whether footage has green screen backdrop
        has_cgi_capability: Whether Blender CGI is available
        footage_info: Additional footage metadata (resolution, duration, etc.)
        target_output: Target output platform

    Returns:
        Dict with selected VFX workflow and operations
    """
    brief_lower = brief.lower()
    decision = {
        "selected_workflow": "",
        "operations": [],  # List of recommended operations
        "requires_blender": False,
        "requires_comfyui": False,
        "requires_conventional": False,
        "requires_motion_graphics": False,
        "user_approval_needed": [],
        "reason": "",
        "confidence": 0.0,
    }

    # Analyze brief for VFX keywords
    vfx_keywords = [
        "green screen", "chroma key", "background remove", "object remove",
        "replace screen", "tracking", "camera track", "particles", "smoke",
        "fire", "title", "lower third", "logo", "kinetic typography",
        "composite", " CGI", "3D", "effect"
    ]
    mentions_vfx = any(kw in brief_lower for kw in vfx_keywords)

    # Analyze brief for motion graphics keywords
    mg_keywords = ["title", "lower third", "logo", "credit", "opening", "credits"]
    mentions_mg = any(kw in brief_lower for kw in mg_keywords)

    # Analyze brief for CGI/3D keywords
    cgi_keywords = ["3d", "cgi", "blender", "render", "model", "object", "scene"]
    mentions_cgi = any(kw in brief_lower for kw in cgi_keywords)

    # Check for specific operation keywords
    track_keywords = ["track", "follow", "motion"]
    mask_keywords = ["mask", "rotoscope", "isolate"]
    key_keywords = ["key", "screen", "background"]

    # ---------------------------
    # Workflow selection logic
    # ---------------------------

    # 1. Motion graphics first (if title/lower third/logo requested)
    if mentions_mg:
        decision["requires_motion_graphics"] = True
        decision["selected_workflow"] = "motion_graphics"

        if "title" in brief_lower and "opening" in brief_lower:
            decision["operations"].append({
                "type": "opening_sequence",
                "style": "cinematic",
            })
        elif "lower third" in brief_lower:
            decision["operations"].append({
                "type": "lower_third",
                "position": "bottom_center",
            })
        elif "logo" in brief_lower:
            decision["operations"].append({
                "type": "logo_animation",
            })

    # 2. CGI/3D if requested or no footage
    if mentions_cgi or (not has_footage and has_cgi_capability):
        decision["requires_blender"] = True
        decision["selected_workflow"] = "cgi" if not decision["selected_workflow"] else f"{decision['selected_workflow']}+cgi"

        if not decision["operations"]:
            decision["operations"].append({
                "type": "cgi_scene",
            })

        if "camera" in brief_lower or "motion" in brief_lower:
            decision["operations"].append({
                "type": "camera_animation",
            })

    # 3. Conventional VFX if footage available
    if has_footage:
        decision["requires_conventional"] = True
        decision["selected_workflow"] = "conventional" if not decision["selected_workflow"] else f"{decision['selected_workflow']}+conventional"

        # Green screen keying
        if has_green_screen or key_keywords.issubset(set(brief_lower.split())):
            decision["operations"].append({
                "type": "chroma_key",
            })

        # Object removal
        if "remove" in brief_lower or "erase" in brief_lower:
            decision["operations"].append({
                "type": "object_remove",
            })

        # Screen replacement
        if "screen" in brief_lower or "monitor" in brief_lower:
            decision["operations"].append({
                "type": "screen_replace",
            })

        # Motion tracking
        if track_keywords.issubset(set(brief_lower.split())):
            decision["operations"].append({
                "type": "object_track",
            })

        # Camera tracking
        if "camera track" in brief_lower or "camera movement" in brief_lower:
            decision["operations"].append({
                "type": "camera_track",
            })

    # 4. ComfyUI for generative effects
    if "particles" in brief_lower or "atmospheric" in brief_lower or "generative" in brief_lower:
        decision["requires_comfyui"] = True
        decision["selected_workflow"] = "comfyui" if not decision["selected_workflow"] else f"{decision['selected_workflow']}+comfyui"

        if not decision["operations"]:
            decision["operations"].append({
                "type": "generative_effects",
            })

    # 5. Combine operations into a coherent workflow
    # If multiple workflows selected, combine them
    if not decision["operations"]:
        # Default workflow based on available resources
        if has_footage and has_green_screen:
            decision["operations"] = [
                {"type": "chroma_key"},
                {"type": "colour_match"},
            ]
        elif has_footage:
            decision["operations"] = [
                {"type": "object_track"},
            ]
        elif has_cgi_capability:
            decision["operations"] = [
                {"type": "cgi_scene"},
            ]
        else:
            decision["operations"] = [
                {"type": "conventional_composite"},
            ]

    # Set reason and confidence
    operation_types = [op.get("type", "") for op in decision["operations"]]
    decision["reason"] = f"Selected {len(decision['operations'])} VFX operations: {', '.join(operation_types)}"

    # Confidence based on how well the brief matched available resources
    match_score = 0
    if has_footage:
        match_score += 0.3
    if has_green_screen:
        match_score += 0.2
    if has_cgi_capability:
        match_score += 0.2
    if mentions_mg:
        match_score += 0.15
    if mentions_cgi:
        match_score += 0.15

    decision["confidence"] = min(0.95, 0.5 + match_score)

    log.info(
        "Director VFX selection: workflow=%s, %d ops, confidence=%.2f",
        decision["selected_workflow"],
        len(decision["operations"]),
        decision["confidence"],
    )
    return decision


# ---------------------------------------------------------------------------
# Director VFX Execution Pipeline
# ---------------------------------------------------------------------------

def director_vfx_execute(
    operation_sequence: List[Dict[str, Any]],
    footage: Optional[np.ndarray] = None,
    frame_sequence: Optional[List[np.ndarray]] = None,
    blender_available: bool = False,
    composer_available: bool = False,
) -> Dict[str, Any]:
    """Execute a sequence of VFX operations as directed by the AI Director.

    Args:
        operation_sequence: List of operation dicts from director selection
        footage: Single frame of footage (for single-image operations)
        frame_sequence: List of frames for sequence operations
        blender_available: Whether Blender is available
        composer_available: Whether conventional compositing is available

    Returns:
        Dict with execution results and output media
    """
    execution_results = []
    output_frames = frame_sequence.copy() if frame_sequence else []

    for i, operation in enumerate(operation_sequence):
        op_type = operation.get("type", "")

        try:
            if op_type == "chroma_key":
                # Requires footage and a background
                if frame_sequence and len(frame_sequence) > i:
                    bg_idx = i + 1 if i + 1 < len(frame_sequence) else 0
                    bg_frame = frame_sequence[bg_idx]

                    result = chroma_key(
                        frame_sequence[i],
                        bg_frame,
                        screen_color=operation.get("screen_color", (0, 255, 0)),
                        tolerance=operation.get("tolerance", 30),
                        edge_feather=operation.get("edge_feather", 5),
                    )
                    output_frames[i] = result["result"]
                    execution_results.append({
                        "operation": i,
                        "type": op_type,
                        "status": "success",
                        "output_format": "composited_frame",
                    })
                else:
                    # Single frame - just mark
                    execution_results.append({
                        "operation": i,
                        "type": op_type,
                        "status": "skipped",
                        "note": "Requires frame sequence or background",
                    })

            elif op_type == "object_remove":
                if frame_sequence and len(frame_sequence) > i:
                    # Create a default mask (would be user-selected in practice)
                    mask = np.zeros(frame_sequence[i].shape[:2], dtype=np.uint8)
                    # Mark a central region as the object to remove
                    h, w = frame_sequence[i].shape[:2]
                    cx, cy = w // 2, h // 2
                    mask[cx - 50:cx + 50, cy - 50:cy + 50] = 255

                    result = remove_object(frame_sequence[i], mask, patch_method="telepaint")
                    output_frames[i] = result["result"]
                    execution_results.append({
                        "operation": i,
                        "type": op_type,
                        "status": "success",
                        "output_format": "object_removed",
                    })
                else:
                    execution_results.append({
                        "operation": i,
                        "type": op_type,
                        "status": "skipped",
                        "note": "Requires frame sequence",
                    })

            elif op_type == "object_track":
                if frame_sequence and len(frame_sequence) > 1:
                    # Track from first frame
                    initial_bbox = operation.get("initial_bbox", (100, 100, 200, 200))
                    track_result = track_object(frame_sequence, initial_bbox, tracker_type="csrt")

                    # Store tracking data
                    output_frames[i] = frame_sequence[i]
                    # Add tracking info as metadata (would need custom metadata format)
                    execution_results.append({
                        "operation": i,
                        "type": op_type,
                        "status": "completed",
                        "tracked_bboxes": track_result.get("tracked_bboxes", (0, 0, 0, 0)),
                        "total_distance": track_result.get("total_distance", 0.0),
                    })
                else:
                    execution_results.append({
                        "operation": i,
                        "type": op_type,
                        "status": "skipped",
                        "note": "Requires frame sequence with >1 frames",
                    })

            elif op_type == "camera_track":
                if frame_sequence and len(frame_sequence) > 1:
                    track_result = camera_track(frame_sequence)
                    output_frames[i] = frame_sequence[i]
                    execution_results.append({
                        "operation": i,
                        "type": op_type,
                        "status": "completed",
                        "translations": track_result.get("translations", []),
                        "rotations": track_result.get("rotations", []),
                    })
                else:
                    execution_results.append({
                        "operation": i,
                        "type": op_type,
                        "status": "skipped",
                        "note": "Requires frame sequence with >1 frames",
                    })

            elif op_type == "screen_replace":
                if frame_sequence and len(frame_sequence) > i:
                    screen_bbox = operation.get("screen_bbox", (100, 100, 200, 200))
                    # Generate placeholder new content (a simple colored rectangle)
                    new_content = np.zeros((200, 200, 3), dtype=np.uint8)
                    new_content[:] = (100, 150, 200)  # Blue-ish

                    result = replace_screen(
                        frame_sequence[i],
                        screen_bbox,
                        new_content,
                        blend_mode=operation.get("blend_mode", "replace"),
                    )
                    output_frames[i] = result["result"]
                    execution_results.append({
                        "operation": i,
                        "type": op_type,
                        "status": "success",
                        "output_format": "screen_replaced",
                    })
                else:
                    execution_results.append({
                        "operation": i,
                        "type": op_type,
                        "status": "skipped",
                        "note": "Requires frame sequence",
                    })

            elif op_type == "cgi_scene":
                if blender_available:
                    # Generate a simple procedural scene
                    script = f"""
import bpy
# Clear scene
bpy.ops.object.select_all(action='DESELECT')
bpy.ops.object.delete()

# Add camera
bpy.ops.object.camera_add(location=(0, -10, 0))
cam = bpy.context.object
bpy.context.scene.camera = cam

# Add a simple object
bpy.ops.mesh.primitive_cube_add(location=(0, 0, 1))
obj = bpy.context.object
obj.name = 'Generated_Cube'

# Add light
bpy.data.lights.new(name='Sun', type='SUN')
bpy.context.scene.world = bpy.data.worlds.new('World')

# Render single frame
bpy.ops.render.render(write_still=True)
"""
                    blender_result = blender_execute_script(script)
                    execution_results.append({
                        "operation": i,
                        "type": op_type,
                        "status": blender_result.get("status", "unknown"),
                        "blender_output": blender_result.get("output", "")[:200],
                    })
                else:
                    execution_results.append({
                        "operation": i,
                        "type": op_type,
                        "status": "failed",
                        "note": "Blender not available",
                    })

            elif op_type == "generative_effects":
                if composer_available:
                    # Use conventional compositing for generative effects
                    if frame_sequence and len(frame_sequence) > i:
                        # Add light rays as a generative effect
                        result = add_light_rays(
                            frame_sequence[i],
                            light_source=operation.get("light_source", (0.5, 0.5)),
                            intensity=operation.get("intensity", 1.0),
                            ray_count=operation.get("ray_count", 10),
                        )
                        output_frames[i] = result
                        execution_results.append({
                            "operation": i,
                            "type": op_type,
                            "status": "success",
                            "output_format": "enhanced_frame",
                        })
                else:
                    execution_results.append({
                        "operation": i,
                        "type": op_type,
                        "status": "failed",
                        "note": "Conventional compositing not available",
                    })

            elif op_type == "lower_third":
                if frame_sequence and len(frame_sequence) > i:
                    label = operation.get("label", "Label")
                    name = operation.get("name", "Name")
                    result = create_lower_third(
                        label=label,
                        name=name,
                        duration=operation.get("duration", 5.0),
                        fps=operation.get("fps", 30.0),
                    )
                    # In a real implementation, this would render the lower third
                    # onto the frame. For now, just record the parameters.
                    output_frames[i] = frame_sequence[i]
                    execution_results.append({
                        "operation": i,
                        "type": op_type,
                        "status": "planned",
                        "lower_third_params": {
                            "label": label,
                            "name": name,
                        },
                    })
                else:
                    execution_results.append({
                        "operation": i,
                        "type": op_type,
                        "status": "skipped",
                        "note": "Requires frame sequence",
                    })

            elif op_type == "logo_animation":
                if frame_sequence and len(frame_sequence) > i:
                    logo_img = operation.get("logo_image", np.zeros((100, 100, 3)))
                    result = animate_logo(
                        logo_image=logo_img,
                        duration=operation.get("duration", 3.0),
                        fps=operation.get("fps", 30.0),
                    )
                    execution_results.append({
                        "operation": i,
                        "type": op_type,
                        "status": "generated",
                        "animation_params": result.get("frames", [{}])[0] if result.get("frames") else {},
                    })
                else:
                    execution_results.append({
                        "operation": i,
                        "type": op_type,
                        "status": "skipped",
                        "note": "Requires frame sequence",
                    })

            elif op_type == "kinetic_typography":
                if frame_sequence and len(frame_sequence) > i:
                    text = operation.get("text", "TITLE")
                    result = kinetic_typography(
                        text=text,
                        duration=operation.get("duration", 5.0),
                        fps=operation.get("fps", 30.0),
                    )
                    execution_results.append({
                        "operation": i,
                        "type": op_type,
                        "status": "generated",
                        "typography_params": result.get("frames", [{}])[0] if result.get("frames") else {},
                    })
                else:
                    execution_results.append({
                        "operation": i,
                        "type": op_type,
                        "status": "skipped",
                        "note": "Requires frame sequence",
                    })

            elif op_type == "opening_sequence":
                if frame_sequence and len(frame_sequence) > i:
                    result = create_opening_sequence(
                        title=operation.get("title", "TITLE"),
                        subtitle=operation.get("subtitle"),
                        duration=operation.get("duration", 10.0),
                        fps=operation.get("fps", 24.0),
                    )
                    execution_results.append({
                        "operation": i,
                        "type": op_type,
                        "status": "generated",
                        "sequence_params": {
                            "title": operation.get("title", "TITLE"),
                            "duration": operation.get("duration", 10.0),
                        },
                    })
                else:
                    execution_results.append({
                        "operation": i,
                        "type": op_type,
                        "status": "skipped",
                        "note": "Requires frame sequence",
                    })

            else:
                execution_results.append({
                    "operation": i,
                    "type": op_type,
                    "status": "unknown_operation",
                    "error": f"Operation type '{op_type}' not implemented in execution",
                })

        except Exception as e:
            log.error("VFX execution operation %d failed: %s", i, str(e))
            execution_results.append({
                "operation": i,
                "type": op_type,
                "status": "failed",
                "error": str(e),
            })

    # Return results
    successful = sum(1 for r in execution_results if r.get("status") in ("success", "completed", "generated", "planned"))
    result = {
        "output_frames": output_frames,
        "execution_results": execution_results,
        "status": "completed" if successful > 0 else "failed",
        "output_format": "frame_sequence",
    }

    # Add reason summary
    result["reason"] = f"Executed {successful}/{len(operation_sequence)} VFX operations"

    log.info(
        "VFX execution: %d/%d operations successful",
        successful, len(operation_sequence),
    )
    return result


# ---------------------------------------------------------------------------
# AI Director VFX Pipeline
# ---------------------------------------------------------------------------

def director_vfx_pipeline(
    brief: str,
    footage: Optional[List[np.ndarray]] = None,
    has_green_screen: bool = False,
    has_cgi_capability: bool = False,
    target_output: str = "cinema",
) -> Dict[str, Any]:
    """Complete end-to-end VFX pipeline directed by the AI Director.

    Full pipeline:
    1. Director analyzes brief and resources
    2. Director selects appropriate VFX operations
    3. Operations executed
    4. Output produced with quality assessment

    Args:
        brief: User's creative brief
        footage: List of footage frames (optional)
        has_green_screen: Whether footage has green screen
        has_cgi_capability: Whether Blender CGI is available
        target_output: Target output platform

    Returns:
        Dict with complete VFX pipeline results
    """
    # Step 1: Director selection
    decision = director_vfx_select(
        brief=brief,
        has_footage=footage is not None,
        has_green_screen=has_green_screen,
        has_cgi_capability=has_cgi_capability,
        target_output=target_output,
    )

    # Step 2: Execute operations
    execution = director_vfx_execute(
        decision["operations"],
        footage=footage[0] if footage else None,
        frame_sequence=footage,
        blender_available=has_cgi_capability,
        composer_available=True,
    )

    # Step 3: Add motion graphics if needed
    if decision["requires_motion_graphics"] and footage:
        # Extract title from brief if possible
        title_match = None
        for keyword in ["opening", "title", "opening sequence"]:
            if keyword in brief_lower:
                # Extract text after the keyword, up to next period or newline
                idx = brief_lower.find(keyword)
                remainder = brief_lower[idx + len(keyword):]
                # Simple extraction - take first "sentence"
                period_idx = remainder.find(".")
                comma_idx = remainder.find(",")
                end_idx = min(i for i in [period_idx, comma_idx] if i > 0) if (period_idx > 0 or comma_idx > 0) else len(remainder)
                title_text = remainder[:end_idx].strip() if end_idx > 0 else remainder.strip()
                if title_text:
                    title_match = title_text

        if title_match:
            mg_result = animate_title(
                text=title_match,
                duration=5.0,
                fps=30.0,
            )
            # In a real implementation, this would composite the title onto the frames
            # For now, just record the parameters
            execution["motion_graphics_params"] = {
                "title": title_match,
                "animation": "bounce",
                "duration": 5.0,
            }

    # Combine results
    result = {
        "brief": brief,
        "director_decision": decision,
        "execution_results": execution,
        "output_frames": execution.get("output_frames", footage),
        "output_format": execution.get("output_format", "frame_sequence"),
        "overall_status": "completed"
        if execution.get("status") == "completed"
        else "partial",
        "reason": execution.get("reason", "VFX pipeline executed"),
    }

    # Add operation summary
    all_ops = decision["operations"] + [
        r.get("type", "unknown") for r in execution.get("execution_results", [])
    ]
    result["operation_summary"] = {
        "selected": len(decision["operations"]),
        "executed": sum(1 for r in execution.get("execution_results", []) if r.get("status") in ("success", "completed", "generated", "planned")),
        "failed": sum(1 for r in execution.get("execution_results", []) if r.get("status") == "failed"),
        "operations": all_ops,
    }

    log.info(
        "VFX pipeline: %s -> %s (%d ops selected, %d executed)",
        brief[:30],
        result["overall_status"],
        len(decision["operations"]),
        result["operation_summary"]["executed"],
    )
    return result