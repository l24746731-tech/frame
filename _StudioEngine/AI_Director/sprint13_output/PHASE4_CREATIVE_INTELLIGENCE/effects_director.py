#!/usr/bin/env python3
"""Effects Director for FRAME Studio AI Director.

Provides transition recommendations, motion graphics, light leaks, lens flares,
motion blur, parallax, tracking, stabilization, atmospheric effects,
title animations, and cinematic overlays.
"""

from __future__ import annotations

from dataclasses import dataclass, field
from enum import Enum
from typing import Any, Dict, List, Optional

import sys
sys.path.insert(0, r'C:\davinci ai\_VideoProductionStudio\_StudioEngine\AI_Director')
sys.path.insert(0, r'C:\davinci ai\_VideoProductionStudio\_StudioEngine\AI_Director\sprint13_output/PHASE4_CREATIVE_INTELLIGENCE')

from cinematic_direction_engine import CinematicDecision, DecisionType
from shot_selection_intelligence import ShotSelection, ShotInfo


class EffectCategory(Enum):
    """Categories of visual effects."""
    TRANSITION = "transition"
    MOTION_GRAPHICS = "motion_graphics"
    LIGHT_LEAKS = "light_leaks"
    LENS_FLARES = "lens_flares"
    MOTION_BLUR = "motion_blur"
    PARALLAX = "parallax"
    TRACKING = "tracking"
    STABILIZATION = "stabilization"
    ATMOSPHERIC = "atmospheric"
    TITLE_ANIMATIONS = "title_animations"
    CINEMATIC_OVERLAYS = "cinematic_overlays"


@dataclass
class TransitionRecommendation:
    """A transition recommendation between shots."""
    id: str = field(default_factory=lambda: "transition_generic")
    from_shot_id: str = ""
    to_shot_id: str = ""
    transition_type: str = "cut"
    duration: float = 0.0
    priority: str = "recommended"
    description: str = ""
    confidence: float = 0.8


@dataclass
class MotionGraphicsElement:
    """A motion graphics element."""
    id: str = field(default_factory=lambda: "motion_graphics_generic")
    element_type: str = "lower_third"
    content: str = ""
    position: str = "top_left"
    duration: float = 0.0
    animation_style: str = "fade"
    color: str = ""
    font_family: str = "sans"
    font_size: int = 36


@dataclass
class LightLeakEffect:
    """A light leak effect specification."""
    id: str = field(default_factory=lambda: "light_leak_generic")
    intensity: float = 0.5
    color: str = "warm"
    position: str = "center"
    duration: float = 1.0
    fade_in: float = 0.5
    fade_out: float = 0.5


@dataclass
class LensFlaresEffect:
    """A lens flare effect specification."""
    id: str = field(default_factory=lambda: "lens_flare_generic")
    intensity: float = 0.3
    position: str = "highlight"
    type: str = "optical"
    color: str = "white"
    zoom: float = 1.0
    rotation: float = 0.0


@dataclass
class MotionBlurSettings:
    """Motion blur configuration."""
    id: str = field(default_factory=lambda: "motion_blur_generic")
    shutter_angle: float = 180.0
    blur_length: float = 1.0
    direction: str = "forward"
    quality: str = "high"


@dataclass
class ParallaxSettings:
    """Parallax/multiplane composition settings."""
    id: str = field(default_factory=lambda: "parallax_generic")
    depth_factor: float = 1.0
    horizontal_speed: float = 1.0
    vertical_speed: float = 1.0
    center_x: float = 0.5
    center_y: float = 0.5
    layers: List[Dict[str, Any]] = field(default_factory=list)


@dataclass
class TrackingSettings:
    """Camera tracking/lock settings."""
    id: str = field(default_factory=lambda: "tracking_generic")
    track_type: str = "none"
    smoothness: float = 1.0
    lead_fraction: float = 0.1
    follow_subject: bool = False


@dataclass
class StabilizationSettings:
    """Camera stabilization settings."""
    id: str = field(default_factory=lambda: "stabilization_generic")
    stabilize: bool = True
    smooth_level: float = 0.8
    crop_factor: float = 1.0
    remove_jello: bool = False


@dataclass
class AtmosphericEffects:
    """Atmospheric effects configuration."""
    id: str = field(default_factory=lambda: "atmospheric_generic")
    fog: float = 0.0
    haze: float = 0.0
    dust: float = 0.0
    particles: float = 0.0
    snow: float = 0.0
    rain: float = 0.0
    mist: float = 0.0


@dataclass
class TitleAnimation:
    """A title animation specification."""
    id: str = field(default_factory=lambda: "title_animation_generic")
    text: str = ""
    position: str = "center"
    duration: float = 0.0
    animation: str = "fade"
    font_family: str = "serif"
    font_size: int = 48
    font_color: str = "white"
    font_style: str = "normal"
    background: str = "transparent"
    transition_in: str = "fade"
    transition_out: str = "fade"


@dataclass
class CinematicOverlay:
    """A cinematic overlay specification."""
    id: str = field(default_factory=lambda: "cinematic_overlay_generic")
    overlay_type: str = "vintage"
    intensity: float = 0.3
    color: str = "black"
    opacity: float = 0.5
    duration: float = -1
    start_time: float = 0.0


@dataclass
class EffectsDirectorOutput:
    """Complete output from the Effects Director."""
    transitions: List[TransitionRecommendation] = field(default_factory=list)
    motion_graphics: List[MotionGraphicsElement] = field(default_factory=list)
    light_leaks: List[LightLeakEffect] = field(default_factory=list)
    lens_flares: List[LensFlaresEffect] = field(default_factory=list)
    motion_blur: MotionBlurSettings = field(default_factory=MotionBlurSettings)
    parallax: ParallaxSettings = field(default_factory=ParallaxSettings)
    tracking: TrackingSettings = field(default_factory=TrackingSettings)
    stabilization: StabilizationSettings = field(default_factory=StabilizationSettings)
    atmospheric: AtmosphericEffects = field(default_factory=AtmosphericEffects)
    title_animations: List[TitleAnimation] = field(default_factory=list)
    cinematic_overlays: List[CinematicOverlay] = field(default_factory=list)
    overall_rationale: str = ""
    model_analysis_available: bool = False


class EffectsDirector:
    """Director responsible for effects and transition recommendations."""
    
    # Effect presets per project type
    EFFECT_PRESETS: Dict[str, Dict[str, Any]] = {
        "travel_film": {
            "transitions": [
                TransitionRecommendation(
                    transition_type="cross_dissolve",
                    duration=1.0,
                    priority="recommended",
                    description="Cross dissolve transitions between scenes for smooth flow",
                    confidence=0.9
                ),
                TransitionRecommendation(
                    transition_type="fade",
                    duration=0.5,
                    priority="optional",
                    description="Fade transitions for emotional moments",
                    confidence=0.7
                ),
            ],
            "motion_graphics": [
                MotionGraphicsElement(
                    element_type="lower_third",
                    content="[Subject Name]",
                    position="bottom_left",
                    duration=5.0,
                    animation_style="fade_up",
                    color="#FFC107",
                    font_family="serif",
                    font_size=32,
                ),
            ],
            "light_leaks": [
                LightLeakEffect(
                    intensity=0.3,
                    color="warm",
                    position="center",
                    duration=2.0,
                    fade_in=0.5,
                    fade_out=0.5,
                ),
            ],
            "lens_flares": [
                LensFlaresEffect(
                    intensity=0.2,
                    position="highlight",
                    type="optical",
                    color="white",
                    zoom=1.0,
                ),
            ],
            "motion_blur": MotionBlurSettings(
                shutter_angle=180.0,
                blur_length=1.0,
                direction="forward",
                quality="high",
            ),
            "parallax": ParallaxSettings(
                depth_factor=1.2,
                horizontal_speed=0.5,
                vertical_speed=0.3,
                center_x=0.5,
                center_y=0.5,
            ),
            "tracking": TrackingSettings(
                track_type="follow",
                smoothness=0.9,
                lead_fraction=0.15,
            ),
            "stabilization": StabilizationSettings(
                stabilize=True,
                smooth_level=0.9,
                crop_factor=1.05,
            ),
            "atmospheric": AtmosphericEffects(
                fog=0.1,
                haze=0.2,
                dust=0.1,
            ),
            "title_animations": [
                TitleAnimation(
                    id="title_001",
                    text="[Film Title]",
                    position="center",
                    duration=3.0,
                    animation="fade",
                    font_family="display",
                    font_size=60,
                    font_color="#FFC107",
                ),
            ],
            "cinematic_overlays": [
                CinematicOverlay(
                    overlay_type="vintage",
                    intensity=0.2,
                    color="sepia",
                    opacity=0.4,
                ),
            ],
            "overall_rationale": "Travel film effects: smooth transitions, warm light leaks, subtle lens flares, cinematic motion blur, gentle parallax movement, follow tracking, stable footage, light atmospheric haze, titled openings with warm accents, vintage overlay for nostalgic feel."
        },
        "documentary": {
            "transitions": [
                TransitionRecommendation(
                    transition_type="cut",
                    duration=0.0,
                    priority="mandatory",
                    description="Hard cuts for documentary realism",
                    confidence=0.95
                ),
            ],
            "motion_graphics": [],
            "light_leaks": [],
            "lens_flares": [],
            "motion_blur": MotionBlurSettings(
                shutter_angle=180.0,
                blur_length=0.5,
                direction="forward",
                quality="medium",
            ),
            "parallax": ParallaxSettings(),
            "tracking": TrackingSettings(
                track_type="locked",
                smoothness=1.0,
            ),
            "stabilization": StabilizationSettings(
                stabilize=True,
                smooth_level=0.95,
                crop_factor=1.0,
            ),
            "atmospheric": AtmosphericEffects(),
            "title_animations": [],
            "cinematic_overlays": [],
            "overall_rationale": "Documentary effects: hard cuts for realism, minimal effects, stabilized footage, truthful representation."
        },
        "cinematic_travel": {
            "transitions": [
                TransitionRecommendation(
                    transition_type="wipe",
                    duration=1.5,
                    priority="recommended",
                    description="Directional wipe transitions for dynamic travel pacing",
                    confidence=0.85
                ),
            ],
            "motion_graphics": [
                MotionGraphicsElement(
                    id="logo_001",
                    element_type="logo_anim",
                    content="[Channel Logo]",
                    position="top_right",
                    duration=4.0,
                    animation_style="spin",
                    color="#45B7D1",
                ),
            ],
            "light_leaks": [
                LightLeakEffect(
                    intensity=0.4,
                    color="warm",
                    position="left",
                    duration=3.0,
                    fade_in=0.8,
                    fade_out=0.8,
                ),
            ],
            "lens_flares": [
                LensFlaresEffect(
                    intensity=0.4,
                    position="amorph",
                    type="anamorphic",
                    color="orange",
                    zoom=1.2,
                ),
            ],
            "motion_blur": MotionBlurSettings(
                shutter_angle=200.0,
                blur_length=1.5,
                direction="forward",
                quality="high",
            ),
            "parallax": ParallaxSettings(
                depth_factor=1.5,
                horizontal_speed=0.8,
                vertical_speed=0.5,
            ),
            "tracking": TrackingSettings(
                track_type="follow",
                smoothness=0.8,
                lead_fraction=0.1,
            ),
            "stabilization": StabilizationSettings(
                stabilize=True,
                smooth_level=0.85,
                crop_factor=1.0,
            ),
            "atmospheric": AtmosphericEffects(
                fog=0.2,
                haze=0.3,
            ),
            "title_animations": [
                TitleAnimation(
                    id="title_001",
                    text="[Film Title]",
                    position="center",
                    duration=3.0,
                    animation="slide",
                    font_family="display",
                    font_size=54,
                    font_color="#FF6B6B",
                ),
            ],
            "cinematic_overlays": [
                CinematicOverlay(
                    overlay_type="film_burn",
                    intensity=0.3,
                    color="orange",
                    opacity=0.3,
                ),
            ],
            "overall_rationale": "Cinematic travel effects: dynamic wipes, animated logos, warm light leaks, anamorphic lens flares, pronounced motion blur, dynamic parallax, follow tracking, stable but lively footage, titled openings, film burn overlays for cinematic texture."
        }
    }
    
    def __init__(self, enable_model_analysis: bool = False):
        self.enable_model_analysis = enable_model_analysis
    
    def analyze_effects(self,
                       brief: Any,
                       story_intel: Any,
                       shot_selection: Any,
                       visual_analysis: Any) -> EffectsDirectorOutput:
        """Analyze and generate effects recommendations.
        
        Args:
            brief: The creative brief
            story_intel: Story intelligence from the coordinator
            shot_selection: Shot selection results
            visual_analysis: Visual analysis results
            
        Returns:
            EffectsDirectorOutput with all effects recommendations
        """
        # Determine project type
        project_type = getattr(brief, 'project_type', 'travel_film') if brief else 'travel_film'
        
        # Initialize output
        output = EffectsDirectorOutput(
            model_analysis_available=self.enable_model_analysis or (visual_analysis is not None and visual_analysis.model_analysis_available if visual_analysis else False)
        )
        
        # Apply effect preset or generate custom effects
        if project_type in self.EFFECT_PRESETS:
            preset = self.EFFECT_PRESETS[project_type]
            output.transitions = preset.get("transitions", [])
            output.motion_graphics = preset.get("motion_graphics", [])
            output.light_leaks = preset.get("light_leaks", [])
            output.lens_flares = preset.get("lens_flares", [])
            output.motion_blur = preset.get("motion_blur", MotionBlurSettings())
            output.parallax = preset.get("parallax", ParallaxSettings())
            output.tracking = preset.get("tracking", TrackingSettings())
            output.stabilization = preset.get("stabilization", StabilizationSettings())
            output.atmospheric = preset.get("atmospheric", AtmosphericEffects())
            output.title_animations = preset.get("title_animations", [])
            output.cinematic_overlays = preset.get("cinematic_overlays", [])
            output.overall_rationale = preset.get(
                "overall_rationale", 
                f"Effects for {project_type} project"
            )
        else:
            # Generate custom effects based on brief and story
            output = self._generate_custom_effects(brief, story_intel, project_type, output)
        
        # Shot-specific effect recommendations
        output.transitions = self._generate_shot_transitions(shot_selection, output)
        
        return output
    
    def _generate_custom_effects(self, brief: Any, story_intel: Any,
                                 project_type: str, output: EffectsDirectorOutput) -> EffectsDirectorOutput:
        """Generate custom effects based on brief and story intelligence."""
        emotional_direction = getattr(brief, 'emotional_direction', None) or "neutral"
        
        # Default: minimal but effective effects
        # Transitions
        output.transitions = [
            TransitionRecommendation(
                transition_type="cross_dissolve",
                duration=1.0,
                priority="recommended",
                description="Cross dissolve transitions for smooth narrative flow",
                confidence=0.8,
            ),
        ]
        
        # Motion graphics based on title needs
        if getattr(brief, 'titles', None):
            output.motion_graphics = [
                MotionGraphicsElement(
                    element_type="lower_third",
                    content=getattr(brief, 'titles', 'Title'),
                    position="bottom_left",
                    duration=5.0,
                    animation_style="fade_up",
                    color="#FFFFFF",
                    font_family="serif",
                    font_size=36,
                ),
            ]
        
        # Light leaks for cinematic feel
        output.light_leaks = [
            LightLeakEffect(
                intensity=0.3,
                color="warm" if emotional_direction in ["warm", "positive"] else "cool",
                position="center",
                duration=2.0,
                fade_in=0.5,
                fade_out=0.5,
            ),
        ]
        
        # Lens flare for highlights
        output.lens_flares = [
            LensFlaresEffect(
                intensity=0.2,
                position="highlight",
                type="optical",
                color="white",
            ),
        ]
        
        # Motion blur
        output.motion_blur = MotionBlurSettings(
            shutter_angle=180.0,
            blur_length=1.0,
            direction="forward",
        )
        
        # Minimal parallax
        output.parallax = ParallaxSettings()
        
        # Tracking
        output.tracking = TrackingSettings()
        
        # Stabilization
        output.stabilization = StabilizationSettings()
        
        # No atmospheric effects by default
        output.atmospheric = AtmosphericEffects()
        
        # Title animations if titles specified
        if getattr(brief, 'titles', None):
            output.title_animations = [
                TitleAnimation(
                    text=getattr(brief, 'titles', 'Title'),
                    position="center",
                    duration=3.0,
                    animation="fade",
                ),
            ]
        
        # Cinematic overlay
        output.cinematic_overlays = [
            CinematicOverlay(
                overlay_type="vintage" if emotional_direction in ["warm", "nostalgic"] else "neutral",
                intensity=0.2,
            ),
        ]
        
        # Rationale
        output.overall_rationale = f"Custom effects for {project_type} project with {emotional_direction} emotional direction"
        
        return output
    
    def _generate_shot_transitions(self, shot_selection: Any, output: EffectsDirectorOutput) -> List[TransitionRecommendation]:
        """Generate shot-specific transition recommendations."""
        recommendations = []
        
        shots = getattr(shot_selection, 'shots', []) if shot_selection else []
        
        for i, shot in enumerate(shots):
            shot_id = getattr(shot, 'scene_id', f'shot_{i}')
            
            # Determine transition from this shot to the next
            if i < len(shots) - 1:
                next_shot_id = getattr(shots[i + 1], 'scene_id', f'shot_{i + 1}')
                rec = TransitionRecommendation(
                    from_shot_id=shot_id,
                    to_shot_id=next_shot_id,
                    transition_type="cross_dissolve",
                    duration=1.0,
                    priority="recommended",
                    description=f"Transition from {shot_id} to {next_shot_id}",
                    confidence=0.8,
                )
                recommendations.append(rec)
        
        return recommendations


# Example usage
if __name__ == "__main__":
    import asyncio
    
    async def test():
        from creative_intelligence_coordinator import CreativeIntelligenceCoordinator
        
        director = EffectsDirector(enable_model_analysis=False)
        
        coordinator = CreativeIntelligenceCoordinator(enable_model_analysis=False)
        brief_text = 'Create a cinematic travel film showing my journey through the mountains. Start mysteriously, slowly build the energy, use beautiful transitions, atmospheric effects, emotional music, cinematic colour grading and a powerful ending.'
        video_path = r'C:\davinci ai\_VideoProductionStudio\_StudioEngine\AI_Director\sprint9_output\clip_0.mp4'
        output = await coordinator.process(brief_text, video_path, 30.0)
        
        # Extract components for effects analysis
        brief = output.creative_brief
        story_intel = output.story_intelligence
        shot_sel = output.shot_selection
        visual_analysis = output.visual_analysis
        
        # Analyze effects
        effects_output = director.analyze_effects(brief, story_intel, shot_sel, visual_analysis)
        
        print("=== Effects Director Output ===")
        print("Transitions:")
        if effects_output.transitions:
            for t in effects_output.transitions:
                print(f"  {t.transition_type} ({t.duration}s): {t.description} (priority: {t.priority})")
        else:
            print("  None")
        
        print()
        print("Motion graphics:")
        if effects_output.motion_graphics:
            for mg in effects_output.motion_graphics:
                print(f"  {mg.element_type}: {mg.content} ({mg.animation_style}, {mg.duration}s)")
        else:
            print("  None")
        
        print()
        print("Light leaks:")
        if effects_output.light_leaks:
            for ll in effects_output.light_leaks:
                print(f"  Intensity: {ll.intensity}, Color: {ll.color}, Position: {ll.position}")
        else:
            print("  None")
        
        print()
        print("Lens flares:")
        if effects_output.lens_flares:
            for lf in effects_output.lens_flares:
                print(f"  Intensity: {lf.intensity}, Type: {lf.type}, Position: {lf.position}")
        else:
            print("  None")
        
        print()
        print("Motion blur settings:")
        print(f"  Shutter angle: {effects_output.motion_blur.shutter_angle}°")
        print(f"  Blur length: {effects_output.motion_blur.blur_length}")
        print(f"  Direction: {effects_output.motion_blur.direction}")
        print(f"  Quality: {effects_output.motion_blur.quality}")
        
        print()
        print("Parallax settings:")
        print(f"  Depth factor: {effects_output.parallax.depth_factor}")
        print(f"  Horiz speed: {effects_output.parallax.horizontal_speed}")
        print(f"  Vert speed: {effects_output.parallax.vertical_speed}")
        
        print()
        print("Tracking settings:")
        print(f"  Type: {effects_output.tracking.track_type}")
        print(f"  Smoothness: {effects_output.tracking.smoothness}")
        
        print()
        print("Stabilization settings:")
        print(f"  Stabilize: {effects_output.stabilization.stabilize}")
        print(f"  Smooth level: {effects_output.stabilization.smooth_level}")
        print(f"  Crop factor: {effects_output.stabilization.crop_factor}")
        
        print()
        print("Atmospheric effects:")
        print(f"  Fog: {effects_output.atmospheric.fog}")
        print(f"  Haze: {effects_output.atmospheric.haze}")
        print(f"  Dust: {effects_output.atmospheric.dust}")
        print(f"  Particles: {effects_output.atmospheric.particles}")
        print(f"  Snow: {effects_output.atmospheric.snow}")
        print(f"  Rain: {effects_output.atmospheric.rain}")
        print(f"  Mist: {effects_output.atmospheric.mist}")
        
        print()
        print("Title animations:")
        if effects_output.title_animations:
            for ta in effects_output.title_animations:
                print(f"  '{ta.text}' at {ta.position}, {ta.animation} ({ta.duration}s)")
        else:
            print("  None")
        
        print()
        print("Cinematic overlays:")
        if effects_output.cinematic_overlays:
            for co in effects_output.cinematic_overlays:
                print(f"  Type: {co.overlay_type}, Intensity: {co.intensity}, Opacity: {co.opacity}")
        else:
            print("  None")
        
        print()
        print("Overall rationale:")
        print(f"  {effects_output.overall_rationale}")
        print(f"Model analysis available: {effects_output.model_analysis_available}")

    asyncio.run(test())