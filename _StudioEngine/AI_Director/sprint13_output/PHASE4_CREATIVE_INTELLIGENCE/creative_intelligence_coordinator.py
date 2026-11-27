#!/usr/bin/env python3
"""Creative Intelligence Coordinator for FRAME Studio.

Orchestrates the Complete Creative Intelligence Engine:
- Creative Brief Interpreter
- Visual Understanding Engine
- Story Intelligence Engine
- Shot Selection Intelligence

Provides end-to-end creative decision-making from brief to shot plan.

Key design principles:
- Integrated pipeline with clear handoffs between engines
- Model transparency: model_analysis_available flag always correct
- Creative recommendations classified as MANDATORY/RECOMMENDED/OPTIONAL/EXPERIMENTAL
- Revision system preserves unaffected decisions
- Integration with existing UnifiedProductionDirector (Phase 4K)
"""

from __future__ import annotations
import os

import asyncio
import json
import logging
from dataclasses import dataclass, field
from enum import Enum
from typing import Any, Dict, List, Optional

import sys
sys.path.insert(0, r'C:\davinci ai\_VideoProductionStudio\_StudioEngine\AI_Director')
sys.path.insert(0, r'C:\davinci ai\_VideoProductionStudio\_StudioEngine\AI_Director\sprint13_output/PHASE4_CREATIVE_INTELLIGENCE')

from creative_brief_interpreter import interpret_creative_brief, CreativeBrief, ProjectType
from visual_understanding_engine import VisualAnalysisEngine, VisualAnalysis
from story_intelligence_engine import StoryIntelligenceEngine, NarrativeArc
from shot_selection_intelligence import ShotSelectionEngine, ShotQuality

log = logging.getLogger("creative.coordinator")


@dataclass
class CreativeIntelligenceOutput:
    """Complete output from the Creative Intelligence Engine."""
    creative_brief: CreativeBrief
    """Parsed and validated creative brief."""
    visual_analysis: Optional[VisualAnalysis]
    """Visual analysis result (may be NOT_ANALYZED)."""
    story_intelligence: StoryIntelligence
    """Story structure and recommendations."""
    shot_selection: ShotSelection
    """Intelligent shot selection and ranking."""
    model_analysis_available: bool
    """Whether model-based analysis was actually performed."""
    overall_confidence: float
    """Overall confidence in the recommendations (0.0 to 1.0)."""
    provenance: List[Dict[str, Any]]
    """Track of all analysis steps and tool usage."""


class CoordinatorStatus(Enum):
    """Status of the creative intelligence coordination."""
    IDLE = "idle"
    PROCESSING = "processing"
    COMPLETE = "complete"
    ERROR = "error"


class IntegrationStatus(Enum):
    """Integration status with production director."""
    NOT_INTEGRATED = "not_integrated"
    PREVIEW = "preview"
    APPROVED = "approved"
    PUBLISHED = "published"


class CreativeIntelligenceCoordinator:
    """Coordinates the complete Creative Intelligence Engine pipeline."""

    def __init__(self,
                 enable_model_analysis: bool = True,
                 project_type: str = None,
                 working_dir: str = None):
        """Initialize the creative intelligence coordinator.

        Args:
            enable_model_analysis: Whether to attempt model-based analysis.
            project_type: Optional project type override.
            working_dir: Directory for derived files and caching.
        """
        self.enable_model_analysis = enable_model_analysis
        self.working_dir = working_dir or os.path.join(
            os.path.expanduser("~"), "FRAME_Studio", "creative_intelligence"
        )
        os.makedirs(self.working_dir, exist_ok=True)
        os.makedirs(os.path.join(self.working_dir, "cache"), exist_ok=True)

        # Pipeline state
        self.status = CoordinatorStatus.IDLE
        self.integration_status = IntegrationStatus.NOT_INTEGRATED

        # Model availability tracking
        self.model_analysis_available = False
        self.model_name = "none"

        # Initialize sub-engines (lazy - created on first run)
        self._brief: CreativeBrief = None
        self._visual_engine: VisualAnalysisEngine = None
        self._story_engine: StoryIntelligenceEngine = None
        self._shot_engine: ShotSelectionEngine = None

        # Provenance tracking
        self.provenance = []

    def _ensure_visual_engine(self) -> VisualAnalysisEngine:
        """Lazily initialize the visual analysis engine."""
        if self._visual_engine is None:
            self._visual_engine = VisualAnalysisEngine(
                enable_model_analysis=self.enable_model_analysis
            )
        return self._visual_engine

    def _ensure_story_engine(self) -> StoryIntelligenceEngine:
        """Lazily initialize the story intelligence engine."""
        if self._story_engine is None:
            self._story_engine = StoryIntelligenceEngine(
                project_type=self._brief.project_type if self._brief else "travel_film",
                brief=self._brief.__dict__ if self._brief else None,
            )
        return self._story_engine

    def _ensure_shot_engine(self) -> ShotSelectionEngine:
        """Lazily initialize the shot selection engine."""
        if self._shot_engine is None:
            self._shot_engine = ShotSelectionEngine(
                project_type=self._brief.project_type if self._brief else "travel_film",
                brief=self._brief.__dict__ if self._brief else None,
            )
        return self._shot_engine

    async def process(self,
                      creative_brief_text: str,
                      video_path: str,
                      source_duration: float) -> CreativeIntelligenceOutput:
        """Process a creative brief and video source through the full pipeline.

        Args:
            creative_brief_text: Natural-language creative brief from the user.
            video_path: Absolute path to the video source file.
            source_duration: Total duration of the video in seconds.

        Returns:
            CreativeIntelligenceOutput with all analyzed and structured results.
        """
        self.status = CoordinatorStatus.PROCESSING
        self.provenance = []

        try:
            # Step 1: Interpret creative brief
            print("=" * 60)
            print("STEP 1: Interpreting creative brief...")
            brief = interpret_creative_brief(creative_brief_text)
            self._brief = brief
            self.provenance.append({
                "step": "brief_interpretation",
                "description": "Creative brief interpreted from natural-language instructions",
                "model_analysis_available": False,
                "timestamp": __import__("time").time(),
            })
            print(f"  project_type: {brief.project_type}")
            print(f"  subject: {brief.subject[:60] if brief.subject else 'N/A'}")
            print(f"  story_core: {brief.story_core[:60] if brief.story_core else 'N/A'}")
            print(f"  is_valid: {brief.is_valid}")
            if brief.validation_errors:
                print(f"  validation_errors: {brief.validation_errors}")

            # Step 2: Visual analysis of footage
            print()
            print("STEP 2: Analyzing footage with vision model...")
            visual_engine = self._ensure_visual_engine()
            visual_analysis = await visual_engine.analyze_frame(
                video_path, 0.0
            )
            self.model_analysis_available = visual_analysis.model_analysis_available
            self.model_name = visual_analysis.model_used or "none"
            self.provenance.append({
                "step": "visual_analysis",
                "description": f"Vision model analysis {'performed' if self.model_analysis_available else 'degraded to metadata-only'}",
                "model_analysis_available": self.model_analysis_available,
                "model_used": self.model_analysis_available and self.model_name or "none",
                "timestamp": __import__("time").time(),
            })
            print(f"  model_analysis_available: {self.model_analysis_available}")
            print(f"  model_used: {self.model_name}")
            print(f"  description: {visual_analysis.description[:80] if visual_analysis.description else 'N/A'}")
            print(f"  shot_type: {visual_analysis.shot_type}")
            print(f"  lighting: {visual_analysis.lighting}")
            print(f"  visual_mood: {visual_analysis.visual_mood}")

            # Step 3: Story intelligence
            print()
            print("STEP 3: Developing story intelligence...")
            story_engine = self._ensure_story_engine()
            story_intelligence = await story_engine.analyze_story_potential(
                {
                    "description": visual_analysis.description,
                    "shot_type": visual_analysis.shot_type,
                    "visual_mood": visual_analysis.visual_mood,
                    "story_roles": visual_analysis.story_roles,
                },
                brief.__dict__ if self._brief else None,
            )
            self.provenance.append({
                "step": "story_intelligence",
                "description": "Narrative structure adapted to project type and visual analysis",
                "model_analysis_available": self.model_analysis_available,
                "brief_alignment": story_intelligence.brief_alignment,
                "timestamp": __import__("time").time(),
            })
            print(f"  narrative arc: {story_intelligence.narrative_structure.arc_type.value}")
            print(f"  theme: {story_intelligence.narrative_structure.theme}")
            print(f"  brief alignment: {story_intelligence.brief_alignment:.2f}")
            print(f"  narrative values: {story_intelligence.narrative_values_detected}")
            print(f"  recommendations: {len(story_intelligence.recommendations)}")

            # Step 4: Shot selection intelligence
            print()
            print("STEP 4: Intelligent shot selection...")
            # Ensure shot engine via visual analysis
            shot_engine = self._ensure_shot_engine()
            # Re-analyze with proper visual analyses from visual_analysis result
            shot_selection = await shot_engine.analyze_shots(
                self._extract_shot_info_from_visual(visual_analysis),
                source_duration,
            )
            self.provenance.append({
                "step": "shot_selection",
                "description": "Shots ranked by story relevance, composition, and technical quality",
                "model_analysis_available": self.model_analysis_available,
                "total_shots": shot_selection.total_shots_analyzed,
                "mandatory_count": shot_selection.mandatory_count,
                "recommended_count": shot_selection.recommended_count,
                "timestamp": __import__("time").time(),
            })
            print(f"  total shots analyzed: {shot_selection.total_shots_analyzed}")
            print(f"  MANDATORY selections: {shot_selection.mandatory_count}")
            print(f"  RECOMMENDED selections: {shot_selection.recommended_count}")
            print(f"  top shot: {shot_selection.shots[0].scene_id if shot_selection.shots else 'N/A'}")

            # Step 5: Compile final output
            print()
            print("STEP 5: Compiling creative intelligence output...")
            output = CreativeIntelligenceOutput(
                creative_brief=brief,
                visual_analysis=visual_analysis,
                story_intelligence=story_intelligence,
                shot_selection=shot_selection,
                model_analysis_available=self.model_analysis_available,
                overall_confidence=self._calculate_overall_confidence(
                    brief, story_intelligence, shot_selection
                ),
                provenance=self.provenance,
            )

            self.status = CoordinatorStatus.COMPLETE
            print()
            print("=" * 60)
            print("CREATIVE INTELLIGENCE PIPELINE COMPLETE")
            print(f"Model analysis available: {self.model_analysis_available}")
            print(f"Overall confidence: {output.overall_confidence:.2f}")
            print("=" * 60)

            return output

        except Exception as e:
            self.status = CoordinatorStatus.ERROR
            log.error("Creative intelligence pipeline failed: %s", e, exc_info=True)
            print()
            print("=" * 60)
            print("CREATIVE INTELLIGENCE PIPELINE FAILED")
            print(f"Error: {e}")
            print("=" * 60)
            raise

    def _extract_shot_info_from_visual(self, visual_analysis: VisualAnalysis) -> List[Dict[str, Any]]:
        """Extract shot information from visual analysis for shot selection engine.

        Args:
            visual_analysis: The visual analysis result.

        Returns:
            List of shot info dicts.
        """
        # For single-frame analysis, create a basic shot info list
        # In a full implementation, this would analyze multiple frames/segments
        shots = []

        if visual_analysis.model_analysis_available:
            # Create shot info from the visual analysis
            shot_info = {
                "scene_id": visual_analysis.scene_id,
                "timestamp": visual_analysis.timestamp,
                "duration": 10.0,  # Default 10s segments
                "shot_type": visual_analysis.shot_type,
                "quality": self._quality_from_analysis(visual_analysis),
                "story_relevance": 0.7 if visual_analysis.story_roles else 0.5,
                "composition_score": 0.6,
                "technical_score": 0.7,
                "description": visual_analysis.description,
                "narrative_value": visual_analysis.narrative_values or "general",
            }
            shots.append(shot_info)
        else:
            # Metadata-only analysis
            shot_info = {
                "scene_id": visual_analysis.scene_id,
                "timestamp": visual_analysis.timestamp,
                "duration": 10.0,
                "shot_type": visual_analysis.shot_type or "Medium shot",
                "quality": ShotQuality.FAIR,
                "story_relevance": 0.5,
                "composition_score": 0.5,
                "technical_score": 0.5,
                "description": visual_analysis.description or "Metadata-only analysis",
                "narrative_value": "general",
            }
            shots.append(shot_info)

        return shots

    def _quality_from_analysis(self, analysis: VisualAnalysis) -> ShotQuality:
        """Convert visual analysis data to ShotQuality enum."""
        # Simple heuristic based on available quality indicators
        if not analysis.model_analysis_available:
            return ShotQuality.FAIR

        # Check for technical indicators in the analysis
        description = (analysis.description or "").lower()
        visual_mood = (analysis.visual_mood or "").lower()

        # Good technical indicators
        if any(kw in description for kw in ["high", "clear", "sharp", "detailed"]):
            return ShotQuality.EXCELLENT
        if any(kw in visual_mood for kw in ["golden", "warm", "bright"]):
            return ShotQuality.GOOD
        if any(kw in description for kw in ["blurry", "dark", "poor"]):
            return ShotQuality.POOR

        return ShotQuality.FAIR

    def _calculate_overall_confidence(self, brief: CreativeBrief,
                                     story_intelligence: StoryIntelligence,
                                     shot_selection: ShotSelection) -> float:
        """Calculate overall confidence in the recommendations."""
        confidence_components = []

        # Brief validity contributes to confidence
        if brief.is_valid:
            confidence_components.append(0.3)
        else:
            confidence_components.append(0.1)

        # Story alignment contributes
        confidence_components.append(min(story_intelligence.brief_alignment, 0.3))

        # Shot selection contributes
        if shot_selection.total_shots_analyzed > 0:
            ratio = (shot_selection.mandatory_count + 0.5 * shot_selection.recommended_count) / \
                    max(shot_selection.total_shots_analyzed, 1)
            confidence_components.append(ratio * 0.4)
        else:
            confidence_components.append(0.1)

        return round(sum(confidence_components), 2)

    def to_dict(self) -> Dict[str, Any]:
        """Serialize to dict for JSON persistence."""
        return {
            "status": self.status.value,
            "integration_status": self.integration_status.value,
            "model_analysis_available": self.model_analysis_available,
            "model_name": self.model_name,
            "brief": self._brief.to_dict() if self._brief else None,
            "provenance": self.provenance,
            "overall_confidence": self._calculate_overall_confidence(
                self._brief or CreativeBrief(),
                self._story_engine.narrative_structure if self._story_engine else type('obj', (object,), {'brief_alignment': 0.5})(),
                self._shot_engine.shots[0] if self._shot_engine and self._shot_engine.shots else type('obj', (object,), {'quality': 'fair'})()
            ) if self._brief else 0.5,
        }

    @classmethod
    def from_dict(cls, data: Dict[str, Any]) -> "CreativeIntelligenceCoordinator":
        """Deserialize from dict."""
        coordinator = cls(
            enable_model_analysis=data.get("model_analysis_available", True),
            project_type=data.get("brief", {}).get("project_type") if data.get("brief") else None,
        )

        coordinator.status = CoordinatorStatus(data.get("status", "idle"))
        coordinator.integration_status = IntegrationStatus(
            data.get("integration_status", "not_integrated")
        )
        coordinator.model_analysis_available = data.get("model_analysis_available", False)
        coordinator.model_name = data.get("model_name", "none")

        # Deserialize brief
        brief_data = data.get("brief")
        if brief_data:
            coordinator._brief = CreativeBrief.from_dict(brief_data)

        # Deserialize provenance
        coordinator.provenance = data.get("provenance", [])

        return coordinator


# Example usage
if __name__ == "__main__":
    import asyncio

    async def main():
        coordinator = CreativeIntelligenceCoordinator(enable_model_analysis=True)

        # Example creative brief
        brief_text = (
            "Create a cinematic travel film showing my journey through the mountains. "
            "Start mysteriously, slowly build the energy, use beautiful transitions, "
            "atmospheric effects, emotional music, cinematic colour grading and a powerful ending."
        )

        # Example video path (using a sprint output file)
        video_path = r"C:\davinci ai\_VideoProductionStudio\_StudioEngine\AI_Director\sprint9_output\clip_0.mp4"

        # Get duration from the video
        import subprocess
        result = subprocess.run(
            ["ffprobe", "-v", "error", "-show_entries", "format=duration",
             "-of", "default=noprint_wrappers=1", video_path],
            capture_output=True, text=True, timeout=30
        )
        duration = float(result.stdout.strip()) if result.returncode == 0 else 30.0

        print("=" * 60)
        print("CREATIVE INTELLIGENCE COORDINATOR EXAMPLE")
        print("=" * 60)
        print(f"Brief: {brief_text[:80]}...")
        print(f"Video: {video_path}")
        print(f"Duration: {duration:.1f}s")
        print()

        # Process through the pipeline
        output = await coordinator.process(brief_text, video_path, duration)

        if output:
            print("\nFINAL OUTPUT SUMMARY:")
            print(f"  Creative Brief: {output.creative_brief.project_type}")
            print(f"  Model Analysis: {output.model_analysis_available}")
            print(f"  Visual Description: {output.visual_analysis.description[:80] if output.visual_analysis.description else 'N/A'}")
            print(f"  Story Arc: {output.story_intelligence.narrative_structure.arc_type.value}")
            print(f"  Shot Selections: {output.shot_selection.total_shots_analyzed} shots")
            print(f"  Overall Confidence: {output.overall_confidence:.2f}")

    asyncio.run(main())