"""AI Director integration for Sprint 9: Motion Graphics, Transitions, Sound Design.

The Director analyzes creative briefs and available footage to decide:
- Which motion graphics to apply
- Which transitions to use between shots
- How to design the sound (music, SFX, dialogue balance)
- Where to place titles, lower thirds, and credits
"""

from __future__ import annotations

import logging
from typing import Any, Dict, List, Optional, Tuple

import numpy as np

log = logging.getLogger("director.sprint9")

from .transitions import TRANSITION_TYPES, TransitionEngine, get_transition_recommendations
from .sound_design import analyze_audio, process_dialogue, mix_audio_tracks, normalize_audio, sync_audio_video
from .motion_graphics_advanced import (
    render_title_sequence, render_lower_third, render_kinetic_typography,
    render_credits, composite_graphics_on_video
)


# ---------------------------------------------------------------------------
# Director Sprint 9 Selection
# ---------------------------------------------------------------------------

def director_sprint9_select(
    brief: str,
    has_footage: bool = False,
    has_audio: bool = False,
    target_output: str = "cinema",
) -> Dict[str, Any]:
    """AI Director selects Sprint 9 operations based on brief.

    Args:
        brief: Creative brief
        has_footage: Whether footage is available
        has_audio: Whether audio is available
        target_output: Target output platform

    Returns:
        Dict with selected operations
    """
    brief_lower = brief.lower()
    decision = {
        "selected_workflow": "sprint9_cinematic",
        "operations": [],
        "requires_motion_graphics": False,
        "requires_transitions": False,
        "requires_sound_design": False,
        "reason": "",
        "confidence": 0.0,
    }

    # Motion graphics keywords
    mg_keywords = ["title", "lower third", "credits", "typography", "hud", "nameplate", "callout"]
    mentions_mg = any(kw in brief_lower for kw in mg_keywords)

    # Transition keywords
    trans_keywords = ["transition", "dissolve", "wipe", "fade", "cut", "whip", "zoom"]
    mentions_trans = any(kw in brief_lower for kw in trans_keywords)

    # Sound design keywords
    sound_keywords = ["audio", "music", "sound", "dialogue", "voice", "mix", "normalize", "beat"]
    mentions_sound = any(kw in brief_lower for kw in sound_keywords)

    # Opening/title
    if "opening" in brief_lower or "title" in brief_lower:
        decision["requires_motion_graphics"] = True
        decision["operations"].append({
            "type": "render_title",
            "title": "FRAME Studio Production",
            "animation": "fade_in",
            "duration": 5.0,
        })

    # Lower third
    if "lower third" in brief_lower or "nameplate" in brief_lower:
        decision["requires_motion_graphics"] = True
        decision["operations"].append({
            "type": "render_lower_third",
            "name": "Speaker Name",
            "title": "Title",
            "duration": 5.0,
            "position": "bottom_left",
        })

    # Credits
    if "credits" in brief_lower or "outro" in brief_lower:
        decision["requires_motion_graphics"] = True
        decision["operations"].append({
            "type": "render_credits",
            "credits": ["Directed by FRAME Studio", "Produced by AI Director"],
            "duration": 10.0,
        })

    # Kinetic typography
    if "kinetic" in brief_lower or "typography" in brief_lower or "caption" in brief_lower:
        decision["requires_motion_graphics"] = True
        decision["operations"].append({
            "type": "render_kinetic",
            "text": "CINEMATIC TITLE",
            "effect": "reveal",
            "duration": 5.0,
        })

    # Transitions
    if mentions_trans or has_footage:
        decision["requires_transitions"] = True
        # Default transition based on content
        trans_type = "cross_dissolve"
        if "whip" in brief_lower:
            trans_type = "smooth_left"
        elif "zoom" in brief_lower:
            trans_type = "zoom_in"
        elif "wipe" in brief_lower:
            trans_type = "wipe_left"
        elif "fade" in brief_lower:
            trans_type = "fade_black"

        decision["operations"].append({
            "type": "apply_transition",
            "transition_type": trans_type,
            "duration": 1.0,
        })

    # Sound design
    if mentions_sound or has_audio:
        decision["requires_sound_design"] = True
        decision["operations"].append({
            "type": "analyze_audio",
        })
        decision["operations"].append({
            "type": "normalize_audio",
            "target_lufs": -14.0,
        })
        if "ducking" in brief_lower or "balance" in brief_lower:
            decision["operations"].append({
                "type": "mix_audio",
                "tracks": [],
            })

    # Default: if nothing selected, add basic title + transition
    if not decision["operations"]:
        decision["operations"] = [
            {"type": "render_title", "title": "FRAME Studio", "animation": "fade_in", "duration": 5.0},
            {"type": "apply_transition", "transition_type": "cross_dissolve", "duration": 1.0},
        ]
        decision["requires_motion_graphics"] = True
        decision["requires_transitions"] = True

    # Set confidence
    match_score = 0
    if has_footage:
        match_score += 0.2
    if has_audio:
        match_score += 0.2
    if mentions_mg:
        match_score += 0.2
    if mentions_trans:
        match_score += 0.2
    if mentions_sound:
        match_score += 0.2

    decision["confidence"] = min(0.95, 0.5 + match_score)

    op_types = [op.get("type", "") for op in decision["operations"]]
    decision["reason"] = f"Selected {len(decision['operations'])} Sprint 9 operations: {', '.join(op_types)}"

    log.info("Director Sprint 9 selection: %d ops, confidence=%.2f", len(decision["operations"]), decision["confidence"])
    return decision


# ---------------------------------------------------------------------------
# Director Sprint 9 Execution
# ---------------------------------------------------------------------------

def director_sprint9_execute(
    operation_sequence: List[Dict[str, Any]],
    footage: Optional[Any] = None,
    audio_path: Optional[str] = None,
    output_dir: str = ".",
) -> Dict[str, Any]:
    """Execute Sprint 9 operations.

    Args:
        operation_sequence: List of operation dicts
        footage: Footage path or array
        audio_path: Audio file path
        output_dir: Output directory

    Returns:
        Dict with execution results
    """
    import os
    os.makedirs(output_dir, exist_ok=True)

    execution_results = []
    outputs = {}

    for i, operation in enumerate(operation_sequence):
        op_type = operation.get("type", "")

        try:
            if op_type == "render_title":
                result = render_title_sequence(
                    title=operation.get("title", "Title"),
                    output_path=os.path.join(output_dir, f"sprint9_title_{i}.mp4"),
                    duration=operation.get("duration", 5.0),
                    animation=operation.get("animation", "fade_in"),
                )
                execution_results.append({"operation": i, "type": op_type, "status": result["status"]})
                if result["status"] == "success":
                    outputs[f"title_{i}"] = result["output_path"]

            elif op_type == "render_lower_third":
                result = render_lower_third(
                    name=operation.get("name", "Name"),
                    title=operation.get("title", "Title"),
                    output_path=os.path.join(output_dir, f"sprint9_lower_third_{i}.mp4"),
                    duration=operation.get("duration", 5.0),
                    position=operation.get("position", "bottom_left"),
                )
                execution_results.append({"operation": i, "type": op_type, "status": result["status"]})
                if result["status"] == "success":
                    outputs[f"lower_third_{i}"] = result["output_path"]

            elif op_type == "render_kinetic":
                result = render_kinetic_typography(
                    text=operation.get("text", "TEXT"),
                    output_path=os.path.join(output_dir, f"sprint9_kinetic_{i}.mp4"),
                    duration=operation.get("duration", 5.0),
                    effect=operation.get("effect", "reveal"),
                )
                execution_results.append({"operation": i, "type": op_type, "status": result["status"]})
                if result["status"] == "success":
                    outputs[f"kinetic_{i}"] = result["output_path"]

            elif op_type == "render_credits":
                result = render_credits(
                    credits=operation.get("credits", ["Credits"]),
                    output_path=os.path.join(output_dir, f"sprint9_credits_{i}.mp4"),
                    duration=operation.get("duration", 10.0),
                )
                execution_results.append({"operation": i, "type": op_type, "status": result["status"]})
                if result["status"] == "success":
                    outputs[f"credits_{i}"] = result["output_path"]

            elif op_type == "apply_transition":
                # Would need two clips - skip for now, record as planned
                execution_results.append({"operation": i, "type": op_type, "status": "planned"})

            elif op_type == "analyze_audio":
                if audio_path and os.path.exists(audio_path):
                    result = analyze_audio(audio_path)
                    execution_results.append({"operation": i, "type": op_type, "status": result["status"]})
                else:
                    execution_results.append({"operation": i, "type": op_type, "status": "skipped", "note": "No audio file"})

            elif op_type == "normalize_audio":
                if audio_path and os.path.exists(audio_path):
                    output = os.path.join(output_dir, f"sprint9_normalized_{i}.wav")
                    result = normalize_audio(audio_path, output, target_lufs=operation.get("target_lufs", -14.0))
                    execution_results.append({"operation": i, "type": op_type, "status": result["status"]})
                    if result["status"] == "success":
                        outputs[f"normalized_audio_{i}"] = result["output_path"]
                else:
                    execution_results.append({"operation": i, "type": op_type, "status": "skipped", "note": "No audio file"})

            elif op_type == "mix_audio":
                tracks = operation.get("tracks", [])
                if tracks:
                    output = os.path.join(output_dir, f"sprint9_mixed_{i}.wav")
                    result = mix_audio_tracks(tracks, output)
                    execution_results.append({"operation": i, "type": op_type, "status": result["status"]})
                    if result["status"] == "success":
                        outputs[f"mixed_audio_{i}"] = result["output_path"]
                else:
                    execution_results.append({"operation": i, "type": op_type, "status": "skipped", "note": "No tracks"})

            else:
                execution_results.append({"operation": i, "type": op_type, "status": "unknown_operation"})

        except Exception as e:
            execution_results.append({"operation": i, "type": op_type, "status": "failed", "error": str(e)})

    successful = sum(1 for r in execution_results if r.get("status") == "success")
    all_succeeded = bool(execution_results) and successful == len(execution_results)
    result = {
        "execution_results": execution_results,
        "outputs": outputs,
        "status": "completed" if all_succeeded else ("partial" if successful else "failed"),
        "reason": f"Executed {successful}/{len(operation_sequence)} Sprint 9 operations; planned/skipped operations are not counted as completed.",
    }

    log.info("Sprint 9 execution: %d/%d operations successful", successful, len(operation_sequence))
    return result


# ---------------------------------------------------------------------------
# Director Sprint 9 Pipeline
# ---------------------------------------------------------------------------

def director_sprint9_pipeline(
    brief: str,
    footage: Optional[str] = None,
    audio_path: Optional[str] = None,
    output_dir: str = ".",
) -> Dict[str, Any]:
    """Complete Sprint 9 pipeline.

    Args:
        brief: Creative brief
        footage: Footage path
        audio_path: Audio file path
        output_dir: Output directory

    Returns:
        Dict with complete pipeline results
    """
    import os
    os.makedirs(output_dir, exist_ok=True)

    # Step 1: Director selection
    decision = director_sprint9_select(
        brief=brief,
        has_footage=footage is not None,
        has_audio=audio_path is not None,
    )

    # Step 2: Execute operations
    execution = director_sprint9_execute(
        decision["operations"],
        footage=footage,
        audio_path=audio_path,
        output_dir=output_dir,
    )

    # Combine results
    result = {
        "brief": brief,
        "director_decision": decision,
        "execution_results": execution,
        "outputs": execution.get("outputs", {}),
        "overall_status": "completed" if execution.get("status") == "completed" else "partial",
        "reason": execution.get("reason", "Sprint 9 pipeline executed"),
    }

    log.info("Sprint 9 pipeline: %s -> %s", brief[:30], result["overall_status"])
    return result