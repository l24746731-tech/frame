#!/usr/bin/env python3
"""Visual Style Director for FRAME Studio AI Director.

Provides detailed visual style recommendations including colour palette,
contrast, saturation, film grain, glow, vignette, typography, graphics,
and visual consistency across shots.
"""

from __future__ import annotations

from dataclasses import dataclass, field
from enum import Enum
from typing import Any, Dict, List, Optional

import sys
sys.path.insert(0, r'C:\davinci ai\_VideoProductionStudio\_StudioEngine\AI_Director')
sys.path.insert(0, r'C:\davinci ai\_VideoProductionStudio\_StudioEngine\AI_Director\sprint13_output/PHASE4_CREATIVE_INTELLIGENCE')

from cinematic_direction_engine import CinematicDirection, CinematicDecision, DecisionType
from creative_brief_interpreter import CreativeBrief
from story_intelligence_engine import NarrativeArc, NarrativeStructure


class StyleCategory(Enum):
    """Categories of visual style decisions."""
    COLOUR_PALETTE = "colour_palette"
    CONTRAST = "contrast"
    SATURATION = "saturation"
    FILM_GRAIN = "film_grain"
    GLOW = "glow"
    VIGNETTE = "vignette"
    TYPOGRAPHY = "typography"
    GRAPHICS = "graphics"
    VISUAL_CONSISTENCY = "visual_consistency"
    SHOT_GRADING = "shot_grading"


@dataclass
class ColourPalette:
    """A defined colour palette for a project."""
    primary: str
    secondary: str
    accent: str
    background: str
    foreground: str
    mood_alignment: str = ""
    description: str = ""


@dataclass
class ContrastSettings:
    """Contrast configuration for visual style."""
    overall: float = 1.0  # -1.0 to 1.0 scale
    highlights: float = 1.0
    shadows: float = 1.0
    blacks: float = 1.0
    whites: float = 1.0
    local_contrast: float = 1.0


@dataclass
class SaturationSettings:
    """Saturation configuration for visual style."""
    overall: float = 1.0  # -1.0 to 1.0 scale
    shadows: float = 1.0
    midtones: float = 1.0
    highlights: float = 1.0
    vibrancy: float = 1.0


@dataclass
class FilmGrainSettings:
    """Film grain configuration."""
    intensity: float = 0.0  # 0.0 to 1.0
    size: float = 0.5  # 0.0 to 1.0 (smaller = finer grain)
    speed: float = 1.0  # Animation speed factor
    color_tint: str = "none"  # "none", "sepia", "monochrome"


@dataclass
class GlowSettings:
    """Glow/glow configuration."""
    intensity: float = 0.0  # 0.0 to 1.0
    radius: float = 1.0  # Blur radius
    color: str = "white"
    highlights_only: bool = True


@dataclass
class VignetteSettings:
    """Vignette configuration."""
    intensity: float = 0.0  # 0.0 to 1.0
    feather: float = 1.0  # 0.0 to 1.0 (smaller = softer edge)
    roundness: float = 1.0  # 0.0 to 1.0 (1.0 = perfectly round)
    color: str = "black"


@dataclass
class TypographySettings:
    """Typography configuration for titles and graphics."""
    font_family: str = "serif"
    font_size: int = 48
    font_color: str = "white"
    font_style: str = "normal"  # "normal", "italic", "bold"
    alignment: str = "center"  # "left", "center", "right"
    margin: float = 20.0


@dataclass
class GraphicsSettings:
    """Graphics and overlay configuration."""
    lower_third: bool = True
    end_credits: bool = True
    transition_graphics: bool = True
    logo_placeholder: bool = True


@dataclass
class VisualStyleRecommendation:
    """A complete visual style recommendation for a shot or scene."""
    shot_id: str
    category: StyleCategory
    title: str
    description: str
    priority: str = "recommended"  # "mandatory", "recommended", "optional", "experimental"
    confidence: float = 0.8
    settings: Any = field(default_factory=dict)


@dataclass
class VisualStyleDirectorOutput:
    """Complete output from the Visual Style Director."""
    colour_palette: Optional[ColourPalette] = None
    contrast: Optional[ContrastSettings] = None
    saturation: Optional[SaturationSettings] = None
    film_grain: Optional[FilmGrainSettings] = None
    glow: Optional[GlowSettings] = None
    vignette: Optional[VignetteSettings] = None
    typography: Optional[TypographySettings] = None
    graphics: Optional[GraphicsSettings] = None
    shot_recommendations: List[VisualStyleRecommendation] = field(default_factory=list)
    overall_rationale: str = ""
    model_analysis_available: bool = False


class VisualStyleDirector:
    """Director responsible for visual style recommendations."""
    
    # Style presets per project type
    STYLE_PRESETS: Dict[str, Dict[str, Any]] = {
        "travel_film": {
            "colour_palette": ColourPalette(
                primary="#FFC107",  # golden yellow
                secondary="#007A33",  # forest green
                accent="#1572B6",  # sky blue
                background="#FFFFFF",
                foreground="#212121",
                mood_alignment="warm, adventurous, nostalgic"
            ),
            "contrast": ContrastSettings(overall=0.8, highlights=1.2, shadows=0.8, blacks=1.0, whites=1.0, local_contrast=1.1),
            "saturation": SaturationSettings(overall=1.1, shadows=1.0, midtones=1.2, highlights=1.0, vibrancy=1.1),
            "film_grain": FilmGrainSettings(intensity=0.3, size=0.6, speed=1.0, color_tint="none"),
            "glow": GlowSettings(intensity=0.2, radius=1.5, color="white", highlights_only=True),
            "vignette": VignetteSettings(intensity=0.3, feather=0.8, roundness=0.95, color="black"),
            "typography": TypographySettings(font_family="serif", font_size=44, font_color="#FFC107", alignment="center", margin=25),
            "graphics": GraphicsSettings(lower_third=True, end_credits=True, transition_graphics=True, logo_placeholder=True),
        },
        "documentary": {
            "colour_palette": ColourPalette(
                primary="#6B8E23",  # olive
                secondary="#2E8B57",  # sea green
                accent="#4682B4",  # steel blue
                background="#FFFFFF",
                foreground="#1A1A1A",
                mood_alignment="natural, truthful, grounded"
            ),
            "contrast": ContrastSettings(overall=1.0, highlights=1.0, shadows=1.0, blacks=1.0, whites=1.0, local_contrast=1.0),
            "saturation": SaturationSettings(overall=0.9, shadows=0.9, midtones=0.95, highlights=0.9, vibrancy=0.9),
            "film_grain": FilmGrainSettings(intensity=0.2, size=0.7, speed=0.8, color_tint="sepia"),
            "glow": GlowSettings(intensity=0.1, radius=1.0, color="white", highlights_only=False),
            "vignette": VignetteSettings(intensity=0.1, feather=0.9, roundness=1.0, color="black"),
            "typography": TypographySettings(font_family="sans", font_size=36, font_color="#1A1A1A", alignment="left", margin=15),
            "graphics": GraphicsSettings(lower_third=False, end_credits=False, transition_graphics=False, logo_placeholder=False),
        },
        "cinematic_travel": {
            "colour_palette": ColourPalette(
                primary="#FF6B6B",  # coral
                secondary="#4ECDC4",  # teal
                accent="#45B7D1",  # light blue
                background="#F8F9FA",
                foreground="#212529",
                mood_alignment="cinematic, journey, reflective"
            ),
            "contrast": ContrastSettings(overall=0.9, highlights=1.1, shadows=0.9, blacks=1.0, whites=1.05, local_contrast=1.0),
            "saturation": SaturationSettings(overall=1.0, shadows=1.0, midtones=1.0, highlights=1.0, vibrancy=1.0),
            "film_grain": FilmGrainSettings(intensity=0.4, size=0.5, speed=1.2, color_tint="none"),
            "glow": GlowSettings(intensity=0.3, radius=2.0, color="orange", highlights_only=True),
            "vignette": VignetteSettings(intensity=0.4, feather=0.7, roundness=0.9, color="black"),
            "typography": TypographySettings(font_family="display", font_size=48, font_color="#FF6B6B", alignment="center", margin=30),
            "graphics": GraphicsSettings(lower_third=True, end_credits=True, transition_graphics=True, logo_placeholder=True),
        }
    }
    
    def __init__(self, enable_model_analysis: bool = False):
        self.enable_model_analysis = enable_model_analysis
    
    def analyze_visual_style(self, 
                           brief: CreativeBrief, 
                           story_intel: Any,
                           shot_selection: Any,
                           visual_analysis: Any) -> VisualStyleDirectorOutput:
        """Analyze and generate visual style recommendations.
        
        Args:
            brief: The creative brief
            story_intel: Story intelligence from the coordinator
            shot_selection: Shot selection results
            visual_analysis: Visual analysis results
            
        Returns:
            VisualStyleDirectorOutput with all style recommendations
        """
        # Determine project type
        project_type = getattr(brief, 'project_type', 'travel_film') if brief else 'travel_film'
        
        # Initialize output
        output = VisualStyleDirectorOutput(
            model_analysis_available=self.enable_model_analysis or (visual_analysis is not None and visual_analysis.model_analysis_available if visual_analysis else False)
        )
        
        # Apply style preset or generate custom style
        if project_type in self.STYLE_PRESETS:
            preset = self.STYLE_PRESETS[project_type]
            output.colour_palette = preset["colour_palette"]
            output.contrast = preset["contrast"]
            output.saturation = preset["saturation"]
            output.film_grain = preset["film_grain"]
            output.glow = preset["glow"]
            output.vignette = preset["vignette"]
            output.typography = preset["typography"]
            output.graphics = preset["graphics"]
        else:
            # Generate custom style based on brief and story
            output = self._generate_custom_style(brief, story_intel, project_type, output)
        
        # Generate shot-specific grading recommendations
        output.shot_recommendations = self._generate_shot_grading_recommendations(
            shot_selection, output, visual_analysis
        )
        
        # Set overall rationale
        output.overall_rationale = self._generate_rationale(output, project_type)
        
        return output
    
    def _generate_custom_style(self, brief: CreativeBrief, story_intel: Any, 
                               project_type: str, output: VisualStyleDirectorOutput) -> VisualStyleDirectorOutput:
        """Generate custom visual style based on brief and story intelligence."""
        # Extract emotional direction
        emotional_direction = getattr(brief, 'emotional_direction', None) or "neutral"
        
        # Start with neutral settings
        output.colour_palette = ColourPalette(
            primary="#6C6357",  # neutral earth
            secondary="#8B7355",
            accent="#C9A965",
            background="#F5F0E8",
            foreground="#2C2C2C",
            mood_alignment=emotional_direction
        )
        
        # Adjust based on narrative arc
        if story_intel and hasattr(story_intel, 'narrative_structure'):
            arc_type = story_intel.narrative_structure.arc_type or "linear"
            if arc_type == "hero_journey":
                output.colour_palette.primary = "#FF6B6B"  # warm accent
                output.colour_palette.mood_alignment = "heroic journey, transformation"
            elif arc_type == "three_act":
                output.colour_palette.primary = "#4ECDC4"  # cool/clean
                output.colour_palette.mood_alignment = "structured narrative"
            elif arc_type == "linear":
                output.colour_palette.primary = "#1572B6"  # straightforward blue
                output.colour_palette.mood_alignment = "direct, consistent"
        
        # Contrast: travel films often want warm, vibrant looks
        output.contrast = ContrastSettings(overall=0.85, highlights=1.1, shadows=0.9, blacks=1.0, whites=1.05, local_contrast=1.05)
        
        # Saturation: slightly enhanced for engagement
        output.saturation = SaturationSettings(overall=1.05, shadows=1.0, midtones=1.1, highlights=1.0, vibrancy=1.05)
        
        # Light film grain for cinematic feel
        output.film_grain = FilmGrainSettings(intensity=0.2, size=0.5, speed=1.0, color_tint="none")
        
        # Subtle glow for emotional moments
        output.glow = GlowSettings(intensity=0.15, radius=1.5, color="white", highlights_only=True)
        
        # Light vignette for focus
        output.vignette = VignetteSettings(intensity=0.2, feather=0.9, roundness=0.98, color="black")
        
        # Readable typography
        output.typography = TypographySettings(font_family="serif", font_size=42, font_color="#2C2C2C", alignment="center", margin=20)
        
        # Standard graphics
        output.graphics = GraphicsSettings(lower_third=True, end_credits=True, transition_graphics=True, logo_placeholder=True)
        
        return output
    
    def _generate_shot_grading_recommendations(self, shot_selection: Any, 
                                               output: VisualStyleDirectorOutput,
                                               visual_analysis: Any) -> List[VisualStyleRecommendation]:
        """Generate shot-specific grading recommendations."""
        recommendations = []
        
        shots = getattr(shot_selection, 'shots', []) if shot_selection else []
        
        for shot in shots:
            rec = VisualStyleRecommendation(
                shot_id=getattr(shot, 'scene_id', f'shot_{id(shot)}'),
                category=StyleCategory.SHOT_GRADING,
                title=f"Grade shot {shot.scene_id}",
                description=self._get_shot_grading_description(shot, output),
                priority=self._determine_shot_priority(shot, output),
                confidence=0.85,
                settings=self._get_shot_settings(shot, output)
            )
            recommendations.append(rec)
        
        return recommendations
    
    def _get_shot_grading_description(self, shot: Any, output: VisualStyleDirectorOutput) -> str:
        """Get grading description for a specific shot."""
        scene_id = getattr(shot, 'scene_id', 'unknown')
        quality = getattr(shot, 'quality', 'fair')
        story_relevance = getattr(shot, 'story_relevance', 0.5)
        
        base = f"Apply visual style to scene {scene_id} "
        base += f"(quality: {quality}, story relevance: {story_relevance:.0%}). "
        
        # Add style-specific notes
        if output.colour_palette:
            base += f"Use {output.colour_palette.primary} as primary grade. "
        if output.contrast:
            base += f"Contrast: {output.contrast.overall:.0%} overall. "
        if output.saturation:
            base += f"Saturation: {output.saturation.overall:.0%} overall. "
        if output.film_grain and output.film_grain.intensity > 0:
            base += f"Film grain intensity {output.film_grain.intensity:.0%}. "
        if output.glow and output.glow.intensity > 0:
            base += f"Glow effect {output.glow.intensity:.0%}. "
        if output.vignette and output.vignette.intensity > 0:
            base += f"Vignette {output.vignette.intensity:.0%} intensity. "
        
        return base
    
    def _determine_shot_priority(self, shot: Any, output: VisualStyleDirectorOutput) -> str:
        """Determine priority for a shot's grading."""
        quality = getattr(shot, 'quality', 'fair')
        story_relevance = getattr(shot, 'story_relevance', 0.5)
        
        # Mandatory for high-relevance shots
        if story_relevance > 0.8:
            return "mandatory"
        # Recommended for good quality shots
        if quality in ['good', 'excellent'] and story_relevance > 0.5:
            return "recommended"
        # Optional for lower priority
        return "optional"
    
    def _get_shot_settings(self, shot: Any, output: VisualStyleDirectorOutput) -> Dict[str, Any]:
        """Get settings dict for a specific shot."""
        settings = {
            "colour_palette": {
                "primary": output.colour_palette.primary if output.colour_palette else "",
                "secondary": output.colour_palette.secondary if output.colour_palette else "",
                "accent": output.colour_palette.accent if output.colour_palette else "",
            } if output.colour_palette else {},
            "contrast": {
                "overall": output.contrast.overall if output.contrast else 1.0,
                "highlights": output.contrast.highlights if output.contrast else 1.0,
                "shadows": output.contrast.shadows if output.contrast else 1.0,
            } if output.contrast else {},
            "saturation": {
                "overall": output.saturation.overall if output.saturation else 1.0,
                "shadows": output.saturation.shadows if output.saturation else 1.0,
                "midtones": output.saturation.midtones if output.saturation else 1.0,
            } if output.saturation else {},
        }
        
        # Add optional settings if enabled
        if output.film_grain and output.film_grain.intensity > 0:
            settings["film_grain"] = {
                "intensity": output.film_grain.intensity,
                "size": output.film_grain.size,
                "speed": output.film_grain.speed,
                "color_tint": output.film_grain.color_tint,
            }
        
        if output.glow and output.glow.intensity > 0:
            settings["glow"] = {
                "intensity": output.glow.intensity,
                "radius": output.glow.radius,
                "color": output.glow.color,
                "highlights_only": output.glow.highlights_only,
            }
        
        if output.vignette and output.vignette.intensity > 0:
            settings["vignette"] = {
                "intensity": output.vignette.intensity,
                "feather": output.vignette.feather,
                "roundness": output.vignette.roundness,
                "color": output.vignette.color,
            }
        
        return settings
    
    def _generate_rationale(self, output: VisualStyleDirectorOutput, project_type: str) -> str:
        """Generate overall rationale for the visual style recommendations."""
        parts = [f"Visual style for {project_type} project:"]
        
        if output.colour_palette:
            parts.append(f"Color palette: {output.colour_palette.mood_alignment}")
        if output.contrast:
            parts.append(f"Contrast settings: {output.contrast.overall:.0%} overall")
        if output.saturation:
            parts.append(f"Saturation: {output.saturation.overall:.0%} overall")
        if output.film_grain and output.film_grain.intensity > 0:
            parts.append(f"Film grain: {output.film_grain.intensity:.0%} intensity")
        if output.glow and output.glow.intensity > 0:
            parts.append(f"Glow effect: {output.glow.intensity:.0%} intensity")
        if output.vignette and output.vignette.intensity > 0:
            parts.append(f"Vignette: {output.vignette.intensity:.0%} intensity")
        
        return " | ".join(parts)


# Example usage
if __name__ == "__main__":
    import asyncio
    
    async def test():
        from creative_intelligence_coordinator import CreativeIntelligenceCoordinator
        from director_integration import integrate_with_production_director
        
        director = VisualStyleDirector(enable_model_analysis=False)
        
        coordinator = CreativeIntelligenceCoordinator(enable_model_analysis=False)
        brief_text = 'Create a cinematic travel film showing my journey through the mountains. Start mysteriously, slowly build the energy, use beautiful transitions, atmospheric effects, emotional music, cinematic colour grading and a powerful ending.'
        video_path = r'C:\davinci ai\_VideoProductionStudio\_StudioEngine\AI_Director\sprint9_output\clip_0.mp4'
        output = await coordinator.process(brief_text, video_path, 30.0)
        
        # Extract components for style analysis
        brief = output.creative_brief
        story_intel = output.story_intelligence
        shot_sel = output.shot_selection
        visual_analysis = output.visual_analysis
        
        # Analyze visual style
        style_output = director.analyze_visual_style(brief, story_intel, shot_sel, visual_analysis)
        
        print("=== Visual Style Director Output ===")
        print("Colour palette:")
        if style_output.colour_palette:
            print(f"  Primary: {style_output.colour_palette.primary}")
            print(f"  Secondary: {style_output.colour_palette.secondary}")
            print(f"  Accent: {style_output.colour_palette.accent}")
            print(f"  Mood: {style_output.colour_palette.mood_alignment}")
        else:
            print("  None")
        
        print()
        print("Contrast settings:")
        if style_output.contrast:
            print(f"  Overall: {style_output.contrast.overall}")
            print(f"  Highlights: {style_output.contrast.highlights}")
            print(f"  Shadows: {style_output.contrast.shadows}")
        else:
            print("  None")
        
        print()
        print("Saturation settings:")
        if style_output.saturation:
            print(f"  Overall: {style_output.saturation.overall}")
        else:
            print("  None")
        
        print()
        print("Film grain:")
        if style_output.film_grain:
            print(f"  Intensity: {style_output.film_grain.intensity}")
            print(f"  Size: {style_output.film_grain.size}")
        else:
            print("  None")
        
        print()
        print("Glow:")
        if style_output.glow:
            print(f"  Intensity: {style_output.glow.intensity}")
            print(f"  Radius: {style_output.glow.radius}")
        else:
            print("  None")
        
        print()
        print("Vignette:")
        if style_output.vignette:
            print(f"  Intensity: {style_output.vignette.intensity}")
            print(f"  Feather: {style_output.vignette.feather}")
        else:
            print("  None")
        
        print()
        print("Typography:")
        if style_output.typography:
            print(f"  Font: {style_output.typography.font_family}, size {style_output.typography.font_size}")
            print(f"  Color: {style_output.typography.font_color}")
        else:
            print("  None")
        
        print()
        print("Graphics:")
        if style_output.graphics:
            print(f"  Lower third: {style_output.graphics.lower_third}")
            print(f"  End credits: {style_output.graphics.end_credits}")
        else:
            print("  None")
        
        print()
        print("Shot recommendations:")
        if style_output.shot_recommendations:
            for rec in style_output.shot_recommendations[:3]:  # Show first 3
                print(f"  {rec.shot_id}: {rec.title} (priority: {rec.priority})")
        else:
            print("  None")
        
        print()
        print("Overall rationale:")
        print(f"  {style_output.overall_rationale}")
    
    asyncio.run(test())