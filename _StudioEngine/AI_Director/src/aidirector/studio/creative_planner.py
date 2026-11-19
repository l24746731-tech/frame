"""Creative Planner and Production Bible Generator for FRAME Studio.

Produces narrative structure, 7-beat rhythms, camera language, color palette,
lighting cues, and a formal Production Bible from a natural-language brief.
"""

from __future__ import annotations

import json
import sqlite3
import uuid
from dataclasses import asdict, dataclass, field
from datetime import datetime
from typing import Any, Dict, List, Optional


@dataclass
class ProductionBible:
    title: str
    logline: str
    genre: str
    visual_style: str
    color_palette: List[str]
    lighting_grammar: str
    camera_language: str
    sound_motif: str
    continuity_guidelines: List[str]
    target_duration: float
    aspect_ratio: str = "16:9"
    resolution: str = "1920x1080"


@dataclass
class ShotBeat:
    scene_idx: int
    shot_idx: int
    title: str
    visual_method: str  # still_motion | ai_video | blender_3d
    duration: float
    prompt: str
    camera_movement: str
    lighting_mood: str
    narration: Optional[str] = None
    audio_cue: Optional[str] = None
    transition_in: str = "cut"
    transition_out: str = "cut"
    params: Dict[str, Any] = field(default_factory=dict)


class CreativePlanner:
    """Orchestrates creative direction and compiles story outlines into shot beats."""

    def __init__(self, conn: sqlite3.Connection) -> None:
        self.conn = conn

    def create_production_bible(
        self,
        project_id: str,
        title: str,
        brief: str,
        genre: str = "cinematic_travel",
        target_duration: float = 35.0,
    ) -> ProductionBible:
        """Create and persist a cohesive Production Bible for the project."""
        bible = ProductionBible(
            title=title,
            logline=brief[:200] if len(brief) > 200 else brief,
            genre=genre,
            visual_style="Cinematic Documentary Realism, 35mm anamorphic aesthetics, organic film grain, naturalistic contrast",
            color_palette=[
                "#0d282e (Deep Teal)",
                "#c98a3c (Warm Amber / Ochre)",
                "#141c24 (Slate Shadow)",
                "#e8e2d5 (Ivory Mist)",
                "#3d5a45 (Highland Moss)",
            ],
            lighting_grammar="Natural directional sunlight, mountain mist volumetric scattering, soft ambient golden hour edge lights",
            camera_language="Stabilized slow moves, deliberate reveals, 24fps film cadence, varied shot scales (Extreme Wide to Macro)",
            sound_motif="Deep ambient sub-bass drone, mountain wind foley, gentle piano & acoustic string theme, warm baritone voiceover",
            continuity_guidelines=[
                "Maintain directional travel momentum from left to right across progressive shots.",
                "Color grade must adhere to consistent teal/ochre palette across all production methods.",
                "Transitions should follow audio transients and story rhythm rather than arbitrary pacing.",
                "Titles must be integrated cleanly into the 3D space with matching lighting.",
            ],
            target_duration=target_duration,
        )

        bible_id = f"bib_{uuid.uuid4().hex[:12]}"
        self.conn.execute(
            """
            INSERT INTO production_bibles (
                id, project_id, version, bible_json, visual_style,
                color_palette, camera_language, audio_motif, created_at
            ) VALUES (?, ?, 1, ?, ?, ?, ?, ?, datetime('now'))
            """,
            (
                bible_id,
                project_id,
                json.dumps(asdict(bible), ensure_ascii=False),
                bible.visual_style,
                ", ".join(bible.color_palette),
                bible.camera_language,
                bible.sound_motif,
            ),
        )
        self.conn.commit()
        return bible

    def plan_cinematic_shots(
        self,
        bible: ProductionBible,
    ) -> List[ShotBeat]:
        """Generate a complete cinematic shot manifest incorporating all three visual methods.

        Guarantees:
        - AI-generated still-image shots with camera motion
        - At least one AI-generated moving video clip (Wan 2.2 TI2V)
        - At least one Blender 3D animated shot (title sequence / terrain flythrough)
        - Synchronized narration and audio cues
        - Target duration between 30 and 45 seconds
        """
        shots = [
            # Shot 1: Blender 3D Animated Title & Spatial Cartography (Scene 1)
            ShotBeat(
                scene_idx=1,
                shot_idx=1,
                title="Cold Open — 3D Topographic Genesis",
                visual_method="blender_3d",
                duration=5.0,
                prompt="3D Topographic animated contour lines rising in deep teal and gold, cinematic 3D title text floating above terrain",
                camera_movement="Slow forward orthographic dolly tracking across topographic contours",
                lighting_mood="Subtle volumetric edge illumination against deep slate night",
                narration="Every journey begins before the first step is taken.",
                audio_cue="low_sub_drone_and_atmospheric_wind",
                transition_in="fade_from_black",
                transition_out="crossfade",
                params={
                    "title": bible.title.upper(),
                    "subtitle": "FRAME STUDIO CINEMATIC TEST",
                    "accent": "teal",
                    "fps": 24,
                },
            ),
            # Shot 2: AI Still Image + 2.5D Camera Drift (Scene 2)
            ShotBeat(
                scene_idx=2,
                shot_idx=2,
                title="The Silent Horizon — Dawn over the Highlands",
                visual_method="still_motion",
                duration=6.0,
                prompt="Photorealistic cinematic travel photograph, misty mountain ridge in Meghalaya at dawn, lush pine forest emerging from sea of clouds, golden hour sun cresting the hill, 35mm film stock, high dynamic range",
                camera_movement="Slow cinematic push-in with subtle leftward panoramic drift (Ken Burns 2.5D)",
                lighting_mood="Warm morning backlight with atmospheric silver mist",
                narration="In the highland mists, silence has its own voice.",
                audio_cue="gentle_acoustic_strings_and_bird_calls",
                transition_in="crossfade",
                transition_out="cut",
                params={
                    "width": 1920,
                    "height": 1080,
                    "motion_type": "slow_zoom_in",
                    "zoom_factor": 1.15,
                },
            ),
            # Shot 3: AI-Generated Moving Video Clip (Scene 3)
            ShotBeat(
                scene_idx=3,
                shot_idx=3,
                title="The Living Stream — Motion of Nature",
                visual_method="ai_video",
                duration=6.0,
                prompt="Cinematic drone footage flowing over a crystal clear forest river cascading over moss-covered river stones, sunlight shimmering on water surface, soft water mist, 24fps motion blur, hyper-realistic physics",
                camera_movement="Forward tracking movement low above the rushing water",
                lighting_mood="Dappled midday forest sunlight penetrating dense canopy",
                narration="Where ancient waters carve the stone, time moves differently.",
                audio_cue="flowing_water_ambience_and_swell",
                transition_in="cut",
                transition_out="cut",
                params={
                    "motion_strength": 0.75,
                    "fps": 24,
                    "steps": 20,
                },
            ),
            # Shot 4: AI Still Image + Parallax Camera Motion (Scene 4)
            ShotBeat(
                scene_idx=4,
                shot_idx=4,
                title="The Hidden Ridge — Solitary Traveler",
                visual_method="still_motion",
                duration=6.5,
                prompt="Cinematic wide-angle shot of a lone traveler standing on a cliff edge overlooking a vast valley bathed in golden sunset, dramatic clouds, breathtaking landscape depth, filmic grading, cinematic composition",
                camera_movement="Slow crane elevation with expansive field of view reveal",
                lighting_mood="Dramatic golden hour side lighting with warm ochre highlights",
                narration="Here, on the threshold of the known, the horizon opens.",
                audio_cue="piano_theme_crescendo",
                transition_in="cut",
                transition_out="crossfade",
                params={
                    "width": 1920,
                    "height": 1080,
                    "motion_type": "slow_pan_right",
                    "pan_factor": 0.08,
                },
            ),
            # Shot 5: Blender 3D Animated Shot — Topographic Climax & Spatial Geometry (Scene 5)
            ShotBeat(
                scene_idx=5,
                shot_idx=5,
                title="3D Cartographic Synthesis — Path Traced",
                visual_method="blender_3d",
                duration=5.5,
                prompt="Dynamic 3D geometric contour rings pulsing with light, camera descending into the terrain grid",
                camera_movement="3D orbiting descent with smooth deceleration",
                lighting_mood="Warm amber glow emanating from terrain center",
                narration="Every elevation crossed becomes part of the memory.",
                audio_cue="rhythmic_cymbal_swell_and_sub_hit",
                transition_in="crossfade",
                transition_out="cut",
                params={
                    "title": "ELEVATION 2400M",
                    "subtitle": "EXPEDITION COMPLETE",
                    "accent": "amber",
                    "fps": 24,
                },
            ),
            # Shot 6: AI Still Image — Closing Stillness & Resolution (Scene 6)
            ShotBeat(
                scene_idx=6,
                shot_idx=6,
                title="Twilight Serenity — Final Resolution",
                visual_method="still_motion",
                duration=6.0,
                prompt="Photorealistic twilight photograph of a quiet lakeside surrounded by pine trees, deep indigo sky with first evening stars, warm cabin lantern reflection in glass-like water, tranquil atmosphere, cinematic realism",
                camera_movement="Slow gentle pull-back into dusk",
                lighting_mood="Blue hour cool ambience contrasted with warm golden window light",
                narration="The road returns. But you are no longer the same.",
                audio_cue="final_piano_chord_decay_and_evening_crickets",
                transition_in="cut",
                transition_out="dip_to_black",
                params={
                    "width": 1920,
                    "height": 1080,
                    "motion_type": "slow_zoom_out",
                    "zoom_factor": 0.90,
                },
            ),
        ]
        return shots
