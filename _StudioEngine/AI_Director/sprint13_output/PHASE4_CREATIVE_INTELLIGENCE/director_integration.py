#!/usr/bin/env python3
"""Director Integration Layer for FRAME Studio AI Director.

Connects the Creative Intelligence Engine output with the UnifiedProductionDirector.

This layer provides well-defined interfaces for the UnifiedProductionDirector to
retrieve creative decisions, briefs, asset information, and evaluation results.
"""

from __future__ import annotations

from dataclasses import dataclass, field
from enum import Enum
from typing import Any, Dict, List, Optional

import sys
sys.path.insert(0, r'C:\davinci ai\_VideoProductionStudio\_StudioEngine\AI_Director')
sys.path.insert(0, r'C:\davinci ai\_VideoProductionStudio\_StudioEngine\AI_Director\sprint13_output/PHASE4_CREATIVE_INTELLIGENCE')

from creative_brief_interpreter import CreativeBrief, interpret_creative_brief
from creative_intelligence_coordinator import CreativeIntelligenceCoordinator
from cinematic_direction_engine import CinematicDirectionEngine, CinematicDirection
from creative_quality_evaluator import CreativeEvaluation, EvaluationCategory
from shot_selection_intelligence import ShotSelection, ShotInfo, ShotQuality
from story_intelligence_engine import StoryIntelligence, NarrativeArc, NarrativeStructure
from visual_understanding_engine import VisualAnalysis

# Type aliases for integration
CreativePlanData = Dict[str, Any]
EvaluationData = Dict[str, Any]


class IntegrationStatus(Enum):
    """Status of the integration between Creative Intelligence and Unified Production Director."""
    NOT_INTEGRATED = "not_integrated"
    PARTIALLY_INTEGRATED = "partially_integrated"
    FULLY_INTEGRATED = "fully_integrated"
    ERROR = "error"


@dataclass
class IntegrationResult:
    """Result of integrating creative intelligence with production director."""
    status: IntegrationStatus
    """Current integration status."""
    brief: Optional[CreativeBrief] = None
    """The creative brief, if available."""
    direction: Optional[CinematicDirection] = None
    """The cinematic direction set, if available."""
    story_intelligence: Optional[StoryIntelligence] = None
    """The story intelligence, if available."""
    shot_selection: Optional[ShotSelection] = None
    """The shot selection, if available."""
    visual_analysis: Optional[VisualAnalysis] = None
    """The visual analysis, if available."""
    creative_evaluation: Optional[CreativeEvaluation] = None
    """The creative quality evaluation, if available."""
    errors: List[str] = field(default_factory=list)
    """List of integration errors."""
    warnings: List[str] = field(default_factory=list)
    """List of integration warnings."""

    @property
    def is_valid(self) -> bool:
        """Check if the integration result has all required data."""
        return (
            self.status != IntegrationStatus.ERROR
            and self.brief is not None
            and self.direction is not None
        )


@dataclass
class DirectorInputData:
    """Data container for feeding creative intelligence output into UnifiedProductionDirector."""
    brief: Optional[CreativeBrief] = None
    """Creative brief extracted from user input."""
    project_type: Optional[str] = None
    """Project type from the brief."""
    subject: Optional[str] = None
    """Subject from the brief."""
    story_core: Optional[str] = None
    """Core story from the brief."""
    visual_style: Optional[str] = None
    """Visual style from the brief."""
    emotional_direction: Optional[str] = None
    """Emotional direction from the brief."""
    narrative_arc: Optional[NarrativeArc] = None
    """Narrative arc from story intelligence."""
    shot_selection: Optional[ShotSelection] = None
    """Shot selection results."""
    model_analysis_available: bool = False
    """Whether model-based analysis was performed."""
    overall_rationale: str = ""
    """Overall creative rationale."""
    evaluation: Optional[CreativeEvaluation] = None
    """Creative quality evaluation."""
    integration_status: IntegrationStatus = IntegrationStatus.NOT_INTEGRATED
    """Current integration status."""
    direction: Optional[CinematicDirection] = None
    """The cinematic direction set."""


def extract_brief_from_ci(output: Any) -> Optional[CreativeBrief]:
    """Extract CreativeBrief from Creative Intelligence Engine output.

    Args:
        output: The creative intelligence coordinator output.

    Returns:
        CreativeBrief if extractable, None otherwise.
    """
    from creative_brief_interpreter import CreativeBrief

    if output is None:
        return None

    # The CreativeIntelligenceOutput has a creative_brief attribute
    if hasattr(output, 'creative_brief'):
        return output.creative_brief
    elif hasattr(output, 'brief'):
        return output.brief
    elif hasattr(output, 'brief_text'):
        # Re-interpret the brief text
        return interpret_creative_brief(output.brief_text)
    elif hasattr(output, 'to_dict'):
        d = output.to_dict()
        brief_dict = d.get('brief', {})
        if brief_dict:
            # Reconstruct CreativeBrief from dict
            brief = CreativeBrief()
            brief.project_type = brief_dict.get('project_type')
            brief.subject = brief_dict.get('subject')
            brief.story_core = brief_dict.get('story_core')
            brief.visual_style = brief_dict.get('visual_style')
            brief.emotional_direction = brief_dict.get('emotional_direction')
            brief.target_duration = brief_dict.get('target_duration')
            brief.aspect_ratio = brief_dict.get('aspect_ratio')
            brief.pacing = brief_dict.get('pacing')
            brief.music_requirements = brief_dict.get('music_requirements')
            brief.effects = brief_dict.get('effects')
            brief.transitions = brief_dict.get('transitions')
            brief.titles = brief_dict.get('titles')
            return brief

    return None


def extract_direction_from_ci(output: Any) -> Optional[CinematicDirection]:
    """Extract CinematicDirection from Creative Intelligence Engine output.

    Args:
        output: The creative intelligence coordinator output.

    Returns:
        CinematicDirection if extractable, None otherwise.
    """
    from cinematic_direction_engine import CinematicDirection

    if output is None:
        return None

    # The coordinator output doesn't have direction directly - build it from components
    # We'll handle this in build_director_input_from_coordinator
    return None


def extract_story_intelligence_from_ci(output: Any) -> Optional[StoryIntelligence]:
    """Extract StoryIntelligence from Creative Intelligence Engine output.

    Args:
        output: The creative intelligence coordinator output.

    Returns:
        StoryIntelligence if extractable, None otherwise.
    """
    from story_intelligence_engine import StoryIntelligence

    if output is None:
        return None

    if hasattr(output, 'story_intelligence'):
        return output.story_intelligence
    elif hasattr(output, 'story'):
        return output.story
    elif hasattr(output, 'to_dict'):
        d = output.to_dict()
        arc = d.get('narrative_arc', 'linear')
        brief_alignment = d.get('brief_alignment', 0.0)

        si = StoryIntelligence(
            narrative_structure=NarrativeStructure(arc_type=arc, act_breaks=[0.3, 0.6, 1.0]),
            brief_alignment=brief_alignment,
        )

        ns_data = d.get('narrative_structure', {})
        if ns_data:
            from story_intelligence_engine import NarrativeStructure
            act_breaks = ns_data.get('act_breaks', [0.3, 0.6, 1.0])
            si.narrative_structure = NarrativeStructure(arc_type=arc, act_breaks=act_breaks)

        return si

    return None


def extract_shot_selection_from_ci(output: Any) -> Optional[ShotSelection]:
    """Extract ShotSelection from Creative Intelligence Engine output.

    Args:
        output: The creative intelligence coordinator output.

    Returns:
        ShotSelection if extractable, None otherwise.
    """
    from shot_selection_intelligence import ShotSelection

    if output is None:
        return None

    if hasattr(output, 'shot_selection'):
        return output.shot_selection
    elif hasattr(output, 'shots'):
        shots = getattr(output, 'shots', [])
        if shots:
            total = getattr(output, 'total_shots_analyzed', len(shots))
            mandatory = getattr(output, 'mandatory_count', 0)
            recommended = getattr(output, 'recommended_count', 0)

            shot_infos = []
            for s in shots:
                if isinstance(s, ShotInfo):
                    shot_infos.append(s)
                elif isinstance(s, dict):
                    shot_infos.append(ShotInfo(
                        scene_id=s.get('scene_id', ''),
                        timestamp=s.get('timestamp', 0.0),
                        duration=s.get('duration', 0.0),
                        shot_type=s.get('shot_type', ''),
                        quality=ShotQuality(s.get('quality', 'fair')) if s.get('quality') else ShotQuality.FAIR,
                        story_relevance=s.get('story_relevance', 0.0),
                        composition_score=s.get('composition_score', 0.0),
                        technical_score=s.get('technical_score', 0.0),
                        description=s.get('description', ''),
                        narrative_value=s.get('narrative_value', ''),
                    ))

            return ShotSelection(
                shots=shot_infos,
                recommendations=getattr(output, 'recommendations', []),
                total_shots_analyzed=total,
                mandatory_count=mandatory,
                recommended_count=recommended,
            )

    return None


def extract_visual_analysis_from_ci(output: Any) -> Optional[VisualAnalysis]:
    """Extract VisualAnalysis from Creative Intelligence Engine output.

    Args:
        output: The creative intelligence coordinator output.

    Returns:
        VisualAnalysis if extractable, None otherwise.
    """
    from visual_understanding_engine import VisualAnalysis

    if output is None:
        return None

    if hasattr(output, 'visual_analysis'):
        return output.visual_analysis
    elif hasattr(output, 'visual_analysis_result'):
        return output.visual_analysis_result
    elif hasattr(output, 'to_dict'):
        d = output.to_dict()
        description = d.get('description', '')
        shot_type = d.get('shot_type', '')
        mood = d.get('mood', [])
        dominant_colours = d.get('dominant_colours', [])
        confidence = d.get('confidence', 0.8)

        mood_str = ', '.join(mood) if isinstance(mood, list) else (mood or '')

        return VisualAnalysis(
            description=description or 'NOT_ANALYZED',
            shot_type=shot_type,
            lighting=d.get('lighting', 'unknown'),
            mood=mood_str,
            dominant_colours=dominant_colours,
            model_analysis_available=d.get('model_analysis_available', False),
            confidence=confidence,
        )

    return None


def extract_evaluation_from_ci(output: Any) -> Optional[CreativeEvaluation]:
    """Extract CreativeEvaluation from Creative Intelligence Engine output.

    Args:
        output: The creative intelligence coordinator output.

    Returns:
        CreativeEvaluation if extractable, None otherwise.
    """
    from creative_quality_evaluator import CreativeEvaluation

    if output is None:
        return None

    if hasattr(output, 'creative_evaluation'):
        return output.creative_evaluation
    elif hasattr(output, 'evaluation'):
        return output.evaluation
    elif hasattr(output, 'to_dict'):
        d = output.to_dict()
        eval_data = d.get('creative_evaluation', {}) or d.get('evaluation', {})

        if eval_data:
            eval = CreativeEvaluation.from_dict(eval_data)
            return eval

    return None


def _build_cinematic_direction_from_components(brief: CreativeBrief,
                                               story_intel: StoryIntelligence,
                                               shot_sel: ShotSelection,
                                               visual_analysis: VisualAnalysis) -> CinematicDirection:
    """Build a CinematicDirection from available coordinator components.

    Args:
        brief: The creative brief
        story_intel: The story intelligence
        shot_sel: The shot selection
        visual_analysis: The visual analysis

    Returns:
        CinematicDirection built from available components
    """
    from cinematic_direction_engine import CinematicDecision, DecisionType

    # Extract arc type from story intelligence
    arc = story_intel.narrative_structure.arc_type if story_intel and story_intel.narrative_structure else "linear"
    from story_intelligence_engine import NarrativeArc
    arc_enum = NarrativeArc(arc) if arc else NarrativeArc.LINEAR

    # Create engine with brief
    engine = CinematicDirectionEngine(
        narrative_arc=arc_enum,
        brief=brief,
    )

    # Set model analysis availability based on visual analysis
    if visual_analysis:
        engine.model_analysis_available = visual_analysis.model_analysis_available

    # Generate story intelligence for direction generation
    from story_intelligence_engine import StoryIntelligence as SI
    story_intel_for_gen = SI(
        narrative_structure=type('obj', (object,), {'arc_type': arc})(),
        brief_alignment=0.33,
    ) if story_intel else None

    # Generate shot selection data
    if shot_sel and shot_sel.shots:
        shot_selection_data = shot_sel
    else:
        from shot_selection_intelligence import ShotSelection
        shot_selection_data = ShotSelection(shots=[], recommendations=[], total_shots_analyzed=0, mandatory_count=0, recommended_count=0)

    # Generate the direction
    direction = engine.generate_directions(shot_selection_data, story_intel_for_gen or type('obj', (object,), {'brief_alignment': 0.33})())

    return direction


def build_director_input_from_coordinator(coordinator_output: Any) -> DirectorInputData:
    """Build DirectorInputData from Creative Intelligence Coordinator output.

    This is the main integration function that pulls all the relevant data
    from the Creative Intelligence Coordinator and packages it for use by
    the UnifiedProductionDirector.

    Args:
        coordinator_output: Output from CreativeIntelligenceCoordinator.

    Returns:
        DirectorInputData with all extracted information.
    """
    from creative_intelligence_coordinator import CreativeIntelligenceCoordinator

    brief = extract_brief_from_ci(coordinator_output)
    story_intel = coordinator_output.story_intelligence if hasattr(coordinator_output, 'story_intelligence') else None
    shot_sel = coordinator_output.shot_selection if hasattr(coordinator_output, 'shot_selection') else None
    visual_analysis = coordinator_output.visual_analysis if hasattr(coordinator_output, 'visual_analysis') else None
    evaluation = extract_evaluation_from_ci(coordinator_output)

    # Determine model analysis availability
    model_available = False
    if visual_analysis:
        model_available = visual_analysis.model_analysis_available
    elif coordinator_output and hasattr(coordinator_output, 'model_analysis_available'):
        model_available = coordinator_output.model_analysis_available

    # Extract narrative arc from story intelligence
    if story_intel and story_intel.narrative_structure:
        arc_type = story_intel.narrative_structure.arc_type
        from story_intelligence_engine import NarrativeArc
        narrative_arc = NarrativeArc(arc_type) if arc_type else NarrativeArc.LINEAR
    else:
        narrative_arc = NarrativeArc.LINEAR

    # Build cinematic direction from available components
    direction = _build_cinematic_direction_from_components(brief, story_intel, shot_sel, visual_analysis)

    data = DirectorInputData(
        brief=brief,
        project_type=getattr(brief, 'project_type', None) if brief else None,
        subject=getattr(brief, 'subject', None) if brief else None,
        story_core=getattr(brief, 'story_core', None) if brief else None,
        visual_style=getattr(brief, 'visual_style', None) if brief else None,
        emotional_direction=getattr(brief, 'emotional_direction', None) if brief else None,
        narrative_arc=narrative_arc,
        shot_selection=shot_sel,
        model_analysis_available=model_available,
        overall_rationale=direction.overall_rationale if direction else '',
        evaluation=evaluation,
        integration_status=IntegrationStatus.PARTIALLY_INTEGRATED,
        direction=direction,
    )

    return data


def validate_integration(data: DirectorInputData) -> List[str]:
    """Validate that the DirectorInputData has all required fields for integration.

    Args:
        data: The DirectorInputData to validate.

    Returns:
        List of validation errors (empty if valid).
    """
    errors = []

    if not data.brief:
        errors.append("Missing creative brief")

    if not data.direction:
        errors.append("Missing cinematic direction")

    if data.narrative_arc is None:
        errors.append("Missing narrative arc")

    if data.shot_selection is None:
        errors.append("Missing shot selection")

    if data.model_analysis_available is None:
        errors.append("Missing model analysis availability flag")

    if data.evaluation is None:
        errors.append("No creative quality evaluation available")

    return errors


def integrate_with_production_director(coordinator_output: Any) -> IntegrationResult:
    """Integrate Creative Intelligence Engine output with UnifiedProductionDirector.

    This function orchestrates the extraction of all creative intelligence data
    and packages it in a format compatible with the UnifiedProductionDirector.

    Args:
        coordinator_output: Output from CreativeIntelligenceCoordinator.

    Returns:
        IntegrationResult with status and extracted data.
    """
    from creative_intelligence_coordinator import CreativeIntelligenceCoordinator

    result = IntegrationResult(status=IntegrationStatus.ERROR)

    data = build_director_input_from_coordinator(coordinator_output)

    if data.integration_status == IntegrationStatus.ERROR:
        result.status = IntegrationStatus.ERROR
        result.errors = data.errors if hasattr(data, 'errors') else []
        return result

    # Extract individual components
    result.brief = data.brief
    result.direction = data.direction
    result.story_intelligence = data.narrative_arc
    result.shot_selection = data.shot_selection
    result.visual_analysis = extract_visual_analysis_from_ci(coordinator_output) or _create_default_visual_analysis(data.brief)
    result.creative_evaluation = data.evaluation

    # Set errors from validation
    validation_errors = validate_integration(data)
    result.errors = validation_errors

    # Set status based on what we have
    if data.brief and data.direction:
        if data.evaluation:
            result.status = IntegrationStatus.FULLY_INTEGRATED
        else:
            result.status = IntegrationStatus.PARTIALLY_INTEGRATED
            result.warnings = ["No creative quality evaluation available"]
    elif data.brief and not data.direction:
        result.status = IntegrationStatus.NOT_INTEGRATED
        result.errors.append("No cinematic direction available from Creative Intelligence Engine")
    else:
        result.status = IntegrationStatus.ERROR
        result.errors.append("Missing required creative intelligence data")

    return result


def _create_default_visual_analysis(brief: Optional[CreativeBrief]) -> VisualAnalysis:
    """Create a default VisualAnalysis when none is available.

    Args:
        brief: The creative brief, used to infer default values.

    Returns:
        A default VisualAnalysis instance.
    """
    from visual_understanding_engine import VisualAnalysis

    project_type = getattr(brief, 'project_type', 'travel_film') if brief else 'travel_film'

    default_descriptions = {
        'travel_film': 'Journey through landscapes with natural lighting',
        'documentary': 'Documentary footage with available light',
        'cinematic_travel': 'Cinematic travel footage',
    }

    description = default_descriptions.get(project_type, 'Footage analysis pending')

    return VisualAnalysis(
        description=description,
        model_analysis_available=False,
    )


# Test workflow
if __name__ == "__main__":
    import asyncio

    async def test_integration():
        coordinator = CreativeIntelligenceCoordinator(enable_model_analysis=False)

        brief_text = (
            "Create a cinematic travel film showing my journey through the mountains. "
            "Start mysteriously, slowly build the energy, use beautiful transitions, "
            "atmospheric effects, emotional music, cinematic colour grading and a powerful ending."
        )

        video_path = r"C:\davinci ai\_VideoProductionStudio\_StudioEngine\AI_Director\sprint9_output\clip_0.mp4"

        output = await coordinator.process(brief_text, video_path, 30.0)

        result = integrate_with_production_director(output)

        print("=== Integration Result ===")
        print("Status: " + result.status.value)
        print("Brief project_type: " + (result.brief.project_type if result.brief else 'N/A'))
        print("Narrative arc: " + (result.story_intelligence.value if result.story_intelligence else 'N/A'))
        print("Shot selections: " + str(len(result.shot_selection.shots)) if result.shot_selection else 'N/A')
        print("Model analysis available: " + str(result.visual_analysis.model_analysis_available) if result.visual_analysis else 'N/A')
        print("Evaluation overall score: " + format(result.creative_evaluation.overall_score, ".2f") if result.creative_evaluation else 'N/A')
        print("Errors: " + str(result.errors) if result.errors else 'None')
        print("Warnings: " + str(result.warnings) if result.warnings else 'None')

        # Validate integration
        from types import SimpleNamespace
        validation_errors = validate_integration(data=SimpleNamespace(
            brief=result.brief, direction=result.direction,
            narrative_arc=result.story_intelligence, shot_selection=result.shot_selection,
            model_analysis_available=result.visual_analysis.model_analysis_available,
            evaluation=result.creative_evaluation))
        print("Validation errors: " + str(validation_errors) if validation_errors else 'None')

    asyncio.run(test_integration())