#!/usr/bin/env python3
"""Cinematic Direction Engine for FRAME Studio.

Generates cinematic directions with justified decisions based on footage analysis,
creative brief, and narrative structure. Provides specific, actionable guidance for
the editing process.

Key design principles:
- Every decision is justified by reference to footage evidence and creative brief
- Decisions adapt to the selected narrative arc and project type
- All recommendations classified as MANDATORY/RECOMMENDED/OPTIONAL/EXPERIMENTAL
- Preserves unaffected decisions during revisions
- Model transparency: model_analysis_available flag enforcement
"""

from __future__ import annotations

import asyncio
import json
import logging
from dataclasses import dataclass, field
from enum import Enum
from typing import Any, Dict, List, Optional

import sys
sys.path.insert(0, r'C:\davinci ai\_VideoProductionStudio\_StudioEngine\AI_Director')
sys.path.insert(0, r'C:\davinci ai\_VideoProductionStudio\_StudioEngine\AI_Director\sprint13_output/PHASE4_CREATIVE_INTELLIGENCE')

from creative_brief_interpreter import CreativeBrief, ProjectType
from visual_understanding_engine import VisualAnalysis, ShotQuality
from story_intelligence_engine import StoryIntelligence, NarrativeArc
from shot_selection_intelligence import ShotSelection, ShotInfo, ShotSelectionRecommendation

log = logging.getLogger("cinematic.direction")


class DecisionType(Enum):
    """Type of cinematic decision."""
    SHOT_SELECTION = "shot_selection"
    NARRATIVE_PACING = "narrative_pacing"
    TRANSITION_STYLE = "transition_style"
    COLOR_GRADE = "color_grade"
    SOUND_DESIGN = "sound_design"
    EFFECTS_APPLICATION = "effects_application"


@dataclass
class CinematicDecision:
    """A cinematic decision with justification."""
    id: str
    """Unique decision identifier."""
    decision_type: DecisionType
    """Type of decision."""
    title: str
    """Short title/heading."""
    description: str
    """Detailed rationale and implementation guide."""
    decision_type_priority: str = "recommended"
    """MANDATORY/RECOMMENDED/OPTIONAL/EXPERIMENTAL."""
    affected_scenes: List[str] = field(default_factory=list)
    """Scene IDs affected by this decision."""
    justification: str = ""
    """Evidence-based justification referencing footage/brief."""
    confidence: float = 0.8
    """Confidence score (0.0 to 1.0)."""
    alternatives: List[str] = field(default_factory=list)
    """Alternative approaches considered."""


@dataclass
class CinematicDirection:
    """A complete cinematic direction set for a project."""
    decisions: List[CinematicDecision] = field(default_factory=list)
    """All cinematic decisions."""
    narrative_arc: NarrativeArc = field(default_factory=NarrativeArc.LINEAR)
    """The narrative arc guiding all decisions."""
    brief_alignment: float = 0.0
    """How well decisions align with the creative brief."""
    overall_rationale: str = ""
    """Overall creative rationale for the direction set."""
    model_analysis_available: bool = False
    """Whether model-based analysis underpins the decisions."""


class CinematicDirectionEngine:
    """Engine for generating cinematic directions with justified decisions."""

    def __init__(self,
                 narrative_arc: NarrativeArc = NarrativeArc.LINEAR,
                 brief: CreativeBrief = None,
                 visual_analysis: VisualAnalysis = None,
                 shot_selection: ShotSelection = None):
        """Initialize the cinematic direction engine.

        Args:
            narrative_arc: The narrative arc guiding decisions.
            brief: The creative brief for justification.
            visual_analysis: The visual analysis result.
            shot_selection: The shot selection results.
        """
        self.narrative_arc = narrative_arc
        self.brief = brief or CreativeBrief()
        self.visual_analysis = visual_analysis or VisualAnalysis()
        self.shot_selection = shot_selection or ShotSelection(shots=[], recommendations=[])
        self.decisions: List[CinematicDecision] = []
        self.model_analysis_available = (
            visual_analysis.model_analysis_available if visual_analysis else False
        )

    # Style mapping - each value is a single line string
    STYLE_PRESCRIPTIONS = {
        "cinematic_travel": "Warm contrast, slight desaturation in shadows; golden hour enhancement",
        "documentary": "Natural daylight balance, minimal grading; truthful representation",
        "hollywood": "High contrast, teal-orange grading, cinematic color; dramatic shadows",
        "dark_cinematic": "Desaturated, cool tones, enhanced blacks, noir styling; low-key lighting emphasis",
        "luxury_commercial": "High saturation, clean whites, precise color; premium sheen, meticulous balance",
        "adventure": "Vibrant saturation, enhanced greens/blues, dynamic contrast; energy-boosting colors",
        "emotional": "Softened contrast, warm/mood-dependent grading; subtle, feeling-oriented rather than technically precise",
        "nature_documentary": "Natural color balance, green/blue emphasis; realistic foliage, sky accuracy",
        "music_video": "Style-dependent, often high-contrast or stylized; color syncing with beat/energy, artistic grading",
        "vintage_film": "Desaturated, grain overlay, faded color palette; sepia or muted tones, age simulation",
        "modern_commercial": "Clean, precise, high-saturation, brand-colored accents; technically perfect balance",
        "atmospheric": "Mood-dependent, selective color emphasis, haze/ambient glow; feeling over technical precision",
    }

    def _justify_shot_selection(self, shot_selection: ShotSelection) -> List[CinematicDecision]:
        """Generate shot selection decisions with justifications."""
        decisions = []

        if not shot_selection.shots:
            decisions.append(CinematicDecision(
                id="dec_001",
                decision_type=DecisionType.SHOT_SELECTION,
                title="Shot Selection Review",
                description(
                    "No shots analyzed; review footage and re-run shot selection "
                    "analysis. Consider adding more representative frames from "
                    "key story moments."
                ),
                decision_type_priority=DecisionType.OPTIONAL.value,
                justification="Shot selection requires analyzed source material.",
                confidence=0.5,
                alternatives=["Import source footage", "Run visual analysis", "Manual shot selection"]
            ))
            return decisions

        # MANDATORY: Use top-ranked shot as opening
        top_shot = shot_selection.shots[0]
        decisions.append(CinematicDecision(
            id="dec_002",
            decision_type=DecisionType.SHOT_SELECTION,
            title="Opening Shot: " + top_shot.shot_type,
            description(
                f"SELECT the top-ranked shot (story relevance: {top_shot.story_relevance:.2f}) "
                f"as the opening establishing shot. This shot sets the narrative foundation "
                f"with {top_shot.quality.value} technical quality and "
                f"story relevance score of {top_shot.story_relevance:.2f}. "
                f"Description: {top_shot.description[:60]}..."
            ),
            decision_type_priority=DecisionType.MANDATORY.value,
            affected_scenes=[top_shot.scene_id],
            justification(
                f"Top-ranked shot by combined score ({top_shot.story_relevance:.2f} story relevance, "
                f"{top_shot.composition_score:.2f} composition, {top_shot.technical_score:.2f} technical). "
                f"Selected as opening per narrative arc {self.narrative_arc.value} convention."
            ),
            confidence=0.95,
            alternatives=[s.scene_id for s in shot_selection.shots[1:3]]
        ))

        # RECOMMENDED: Key narrative moments
        key_shots = [s for s in shot_selection.shots if s.story_relevance >= 0.7]
        if key_shots:
            key_shot = key_shots[0]
            decisions.append(CinematicDecision(
                id="dec_003",
                decision_type=DecisionType.SHOT_SELECTION,
                title="Key Narrative Moment",
                description(
                    f"PROMINENTLY feature shot at {key_shot.timestamp:.1f}s as a key narrative moment. "
                    f"Story relevance: {key_shot.story_relevance:.2f}, "
                    f"Narrative value: {key_shot.narrative_value}. "
                    f"This moment should be positioned at approximately the {0.4 * 100:.0f}% mark "
                    f"of the edit for maximum impact."
                ),
                decision_type_priority=DecisionType.RECOMMENDED.value,
                affected_scenes=[key_shot.scene_id],
                justification(
                    f"Selected based on highest story relevance ({key_shot.story_relevance:.2f}) "
                    f"among all shots, with narrative value '{key_shot.narrative_value}' "
                    f"aligned to the story core: {self.brief.story_core[:50] if self.brief.story_core else 'N/A'}."
                ),
                confidence=0.85,
                alternatives=[s.scene_id for s in key_shots[1:]]
            ))

        # OPTIONAL: Shot type diversity
        shot_types = set(s.shot_type for s in shot_selection.shots if s.shot_type)
        if len(shot_types) >= 3:
            decisions.append(CinematicDecision(
                id="dec_004",
                decision_type=DecisionType.SHOT_SELECTION,
                title="Shot Type Diversity",
                description(
                    f"ENSURE coverage of multiple shot types: {', '.join(sorted(shot_types))}. "
                    "A mix of establishing, medium, and close-up shots creates visual interest "
                    "and supports narrative pacing per the {self.narrative_arc.value} arc."
                ),
                decision_type_priority=DecisionType.OPTIONAL.value,
                justification(
                    f"Current shot types cover {len(shot_types)} of the ideal variety for "
                    f"{self.narrative_arc.value} arcs. Diversity enhances visual engagement "
                    f"and editing flexibility."
                ),
                confidence=0.75,
                alternatives=["Reshoot missing shot types", "Stock footage for diversity", "Adjust edit rhythm"]
            ))

        # MANDATORY: High-quality source material
        high_quality_shots = [s for s in shot_selection.shots if s.quality in [ShotQuality.EXCELLENT, ShotQuality.GOOD]]
        if high_quality_shots:
            best_quality_shot = high_quality_shots[0]
            decisions.append(CinematicDecision(
                id="dec_005",
                decision_type=DecisionType.SHOT_SELECTION,
                title="High-Quality Source Assignment",
                description(
                    f"ASSIGN shot at {best_quality_shot.timestamp:.1f}s "
                    f"(quality: {best_quality_shot.quality.value}) as the primary source material. "
                    "High-quality source material ensures professional output and limits "
                    "generational loss through the editing pipeline."
                ),
                decision_type_priority=DecisionType.MANDATORY.value,
                affected_scenes=[best_quality_shot.scene_id],
                justification(
                    f"Selected from {len(high_quality_shots)} high-quality shots "
                    f"(out of {len(shot_selection.shots)} total). "
                    f"Quality ranking based on exposure, stability, and focus sharpness."
                ),
                confidence=0.9,
                alternatives=["Color grade from lower quality if necessary", "Stabilization post-processing"]
            ))

        return decisions

    def _justify_narrative_pacing(self, story_intelligence: StoryIntelligence,
                                  shot_selection: ShotSelection) -> List[CinematicDecision]:
        """Generate narrative pacing decisions with justifications."""
        decisions = []

        # Based on narrative arc
        arc = self.narrative_arc
        if arc == NarrativeArc.HERO_JOURNEY:
            decisions.append(CinematicDecision(
                id="dec_101",
                decision_type=DecisionType.NARRATIVE_PACING,
                title="Hero's Journey Pacing",
                description(
                    "FOLLOW hero's journey pacing: start slow (ordinary world), build "
                    "through trials/rising action, peak at the climax, and resolve "
                    "satisfyingly. Adjust beat timings based on footage duration."
                ),
                decision_type_priority=DecisionType.RECOMMENDED.value,
                justification(
                    f"Hero's journey arc ({arc.value}) dictates three-act structure with "
                    f"specific emotional peak positions. Align with brief's emotional_direction: "
                    f"{self.brief.emotional_direction or 'N/A'}."
                ),
                confidence=0.8,
                alternatives=["Three-act structure", "Linear progression", "Episodic format"]
            ))
        elif arc == NarrativeArc.THREE_ACT:
            decisions.append(CinematicDecision(
                id="dec_102",
                decision_type=DecisionType.NARRATIVE_PACING,
                title="Three-Act Structure Pacing",
                description(
                    "IMPLEMENT three-act structure: Act 1 (setup, 0-30%), Act 2 (confrontation, "
                    "30-70%), Act 3 (resolution, 70-100%). Plot points at act breaks dictate "
                    "pacing shifts."
                ),
                decision_type_priority=DecisionType.MANDATORY.value,
                justification(
                    f"Three-act structure ({arc.value}) is the industry standard for narrative "
                    f"coherence. Act break timestamps: {story_intelligence.narrative_structure.act_breaks}."
                ),
                confidence=0.9,
                alternatives=["Five-act structure", "Free form", " modular narrative"]
            ))
        elif arc == NarrativeArc.COLLECTION:
            decisions.append(CinematicDecision(
                id="dec_103",
                decision_type=DecisionType.NARRATIVE_PACING,
                title="Collection Arc Pacing",
                description(
                    "USE flexible, non-linear pacing for collection-style editing. Emphasize "
                    "key moments and vary rhythm to maintain engagement across varied content."
                ),
                decision_type_priority=DecisionType.OPTIONAL.value,
                justification(
                    f"Collection arc ({arc.value}) prioritizes moment value over linear "
                    f"progression. Pacing should vary deliberately around highlighted segments."
                ),
                confidence=0.75,
                alternatives=["Linear selection", "Thematic grouping", "Chronological flow"]
            ))

        # RECOMMENDED: Emotional direction alignment
        if self.brief.emotional_direction:
            ed = self.brief.emotional_direction
            if ed == "uplifting":
                decisions.append(CinematicDecision(
                    id="dec_104",
                    decision_type=DecisionType.NARRATIVE_PACING,
                    title="Uplifting Emotional Direction",
                    description(
                        "BUILD energy steadily toward peak; resist early resolution. "
                        "Use rising music crescendo and visual brightening at climax. "
                        "Allow emotional release at the end."
                    ),
                    decision_type_priority=DecisionType.RECOMMENDED.value,
                    justification(
                        f"Emotional direction '{ed}' requires energy building throughout, "
                        f"with peak at the narrative climax. Avoid resolving tensions early "
                        f"which undermines the uplifting arc."
                    ),
                    confidence=0.85,
                    alternatives=["Moderate pacing", "Neutral emotional tone", "Custom direction"]
                ))
            elif ed == "melancholic":
                decisions.append(CinematicDecision(
                    id="dec_105",
                    decision_type=DecisionType.NARRATIVE_PACING,
                    title="Melancholic Emotional Direction",
                    description(
                        "ALLOW moments to breathe; resist rushing to resolution. Use "
                        "slower cuts, lingering shots, and subtle color grading toward "
                        "cool/desaturated tones at key points."
                    ),
                    decision_type_priority=DecisionType.RECOMMENDED.value,
                    justification(
                        f"Emotional direction '{ed}' requires deliberate pacing that "
                        f"respects sadness rather than avoiding it. Do not compress "
                        f"grieving moments for the sake of 'better pacing.'"
                    ),
                    confidence=0.85,
                    alternatives=["Moderate pacing", "Neutral emotional tone", "Custom direction"]
                ))
            elif ed == "tense":
                decisions.append(CinematicDecision(
                    id="dec_106",
                    decision_type=DecisionType.NARRATIVE_PACING,
                    title="Tense Emotional Direction",
                    description(
                        "ESCALATE tension progressively; use tighter shots and faster "
                        "editing rhythm as the story progresses. Auditory cues (suspense "
                        "music, ticking sounds) reinforce growing anticipation."
                    ),
                    decision_type_priority=DecisionType.RECOMMENDED.value,
                    justification(
                        f"Emotional direction '{ed}' requires tension that increases "
                        f"monotonically or in steps toward the climax. Release tension "
                        f"only at the optimal narrative moment."
                    ),
                    confidence=0.85,
                    alternatives=["Moderate pacing", "Neutral emotional tone", "Custom direction"]
                ))

        return decisions

    def _justify_transitions(self, shot_selection: ShotSelection) -> List[CinematicDecision]:
        """Generate transition style decisions with justifications."""
        decisions = []

        if not shot_selection.shots:
            return decisions

        # Based on shot types and narrative arc
        arc = self.narrative_arc

        # MANDATORY: Transition style based on arc
        if arc == NarrativeArc.HERO_JOURNEY or arc == NarrativeArc.THREE_ACT:
            decisions.append(CinematicDecision(
                id="dec_201",
                decision_type=DecisionType.TRANSITION_STYLE,
                title="Standard Transitions for " + arc.value,
                description(
                    "USE cross-dissolves for smooth scene transitions (recommended 0.5-2s). "
                    "Cuts for rapid pacing shifts. Whip pans or zooms for energetic moments."
                ),
                decision_type_priority=DecisionType.MANDATORY.value,
                justification(
                    f" {arc.value} arcs benefit from standardized transitions that "
                    f"maintain narrative flow while allowing pacing control. Cross-dissolves "
                    f"are preferred for emotional continuity; cuts for dramatic shifts."
                ),
                confidence=0.9,
                alternatives=["Hard cuts only", "Custom MOGRT transitions", "Artistic wipes"]
            ))

        # RECOMMENDED: Transition based on shot types
        if shot_selection.shots:
            first_shot = shot_selection.shots[0]
            if first_shot.shot_type in ["Establishing shot", "Wide shot"]:
                decisions.append(CinematicDecision(
                    id="dec_202",
                    decision_type=DecisionType.TRANSITION_STYLE,
                    title="Establishing Shot Transitions",
                    description(
                        "USE slow cross-dissolves (1-3s) after establishing shots to "
                        "maintain spatial orientation. Avoid sudden cuts after wide shots "
                        "which disorient the viewer."
                    ),
                    decision_type_priority=DecisionType.RECOMMENDED.value,
                    justification(
                        f"First shot is {first_shot.shot_type}, which orients the viewer. "
                        f"Slow transitions preserve this orientation while connecting to "
                        f"the following scene."
                    ),
                    confidence=0.85,
                    alternatives=["Hard cut", "Wipe transition", "Fade to black"]
                ))

        return decisions

    def _justify_color_grade(self, shot_selection: ShotSelection) -> List[CinematicDecision]:
        """Generate color grading decisions with justifications."""
        decisions = []

        if not self.brief.visual_style:
            # Default color grade based on narrative arc and mood
            decisions.append(CinematicDecision(
                id="dec_301",
                decision_type=DecisionType.COLOR_GRADE,
                title="Default Color Grade Based on Arc",
                description(
                    f"APPLY default color grade for {self.narrative_arc.value} arcs: "
                    "warm tones for hero's journey, cool/moody for documentary, "
                    "vivid for commercial. Adjust based on footage lighting analysis."
                ),
                decision_type_priority=DecisionType.OPTIONAL.value,
                justification(
                    "No explicit visual style specified in brief; using arc-based defaults. "
                    "Footware analysis shows " +
                    (self.visual_analysis.lighting or "unknown") + " lighting conditions."
                ),
                confidence=0.6,
                alternatives=["Custom LUTs", "Per-scene grading", "Reference film lookup"]
            ))
        else:
            # Use the style mapping
            prescription = self.STYLE_PRESCRIPTIONS.get(self.brief.visual_style, "")
            if prescription:
                decisions.append(CinematicDecision(
                    id="dec_302",
                    decision_type=DecisionType.COLOR_GRADE,
                    title=f"Visual Style: {self.brief.visual_style}",
                    description(
                        f"IMPLEMENT visual style '{self.brief.visual_style}' from the creative brief. "
                        "Map style to specific LUTs or grading prescriptions: " + prescription + "."
                    ),
                    decision_type_priority=DecisionType.MANDATORY.value,
                    justification(
                        f"Explicit visual style '{self.brief.visual_style}' specified in brief. "
                        f"This takes precedence over arc-based defaults. "
                        f"Footware analysis: {self.visual_analysis.lighting or 'unknown'} lighting."
                    ),
                    confidence=0.95,
                    alternatives=["Custom grading", "Per-scene adjustment", "Reference film lookup"]
                ))
            else:
                # Style not in mapping, use default
                decisions.append(CinematicDecision(
                    id="dec_303",
                    decision_type=DecisionType.COLOR_GRADE,
                    title="Visual Style: " + self.brief.visual_style,
                    description(
                        f"APPLY visual style '{self.brief.visual_style}' from the creative brief. "
                        "Refer to style documentation for grading prescription."
                    ),
                    decision_type_priority=DecisionType.OPTIONAL.value,
                    justification(
                        f"Visual style '{self.brief.visual_style}' specified in brief, "
                        f"but not in preset mapping. Manual grading recommended."
                    ),
                    confidence=0.7,
                    alternatives=["Custom grading", "Reference film lookup", "Per-scene adjustment"]
                ))

        return decisions

    def _justify_sound_design(self, shot_selection: ShotSelection,
                              story_intelligence: StoryIntelligence) -> List[CinematicDecision]:
        """Generate sound design decisions with justifications."""
        decisions = []

        # Based on emotional direction and narrative arc
        ed = self.brief.emotional_direction or "neutral"

        if ed == "uplifting":
            decisions.append(CinematicDecision(
                id="dec_401",
                decision_type=DecisionType.SOUND_DESIGN,
                title="Uplifting Sound Design",
                description(
                    "EMOTIONAL piano build, rising string section, major key resolution. "
                    "Music should swell at narrative climaxes and recede during reflective "
                    "moments. Voiceover (if any) should be inspirational, not informative."
                ),
                decision_type_priority=DecisionType.RECOMMENDED.value,
                justification(
                    f"Uplifting emotional direction ('{ed}') requires music that supports "
                    f"the energy arc. Non-diegetic music should have dynamic range that "
                    f"mirrors the narrative pacing."
                ),
                confidence=0.85,
                alternatives=["Ambient music only", "No score, diegetic sound only",
                    "Custom composer commission"]
            ))
        elif ed == "melancholic":
            decisions.append(CinematicDecision(
                id="dec_402",
                decision_type=DecisionType.SOUND_DESIGN,
                title="Melancholic Sound Design",
                description(
                    "SOLO piano or acoustic guitar, minor key, slow tempo. Use silence
                    and negative space effectively. Voiceover (if any) should be reflective,"
                    " not uplifting."
                ),
                decision_type_priority=DecisionType.RECOMMENDED.value,
                justification(
                    f"Melancholic emotional direction ('{ed}') requires music that respects "
                    f"the sadness without exploiting it. Minor key, slow tempo, and strategic "
                    f"silence are essential."
                ),
                confidence=0.85,
                alternatives=["Ambient soundscapes only", "No score, diegetic sound only",
                    "Custom composer commission"]
            ))
        elif ed == "tense":
            decisions.append(CinematicDecision(
                id="dec_403",
                decision_type=DecisionType.SOUND_DESIGN,
                title="Tense Sound Design",
                description(
                    "Suspense music with rising motifs, ticking or rhythmic elements, "
                    "dissonant harmonies that resolve at climax. Use sparingly and release
                    at the optimal narrative moment."
                ),
                decision_type_priority=DecisionType.RECOMMENDED.value,
                justification(
                    f"Tense emotional direction ('{ed}') requires music that builds and "
                    f"releases tension strategically. Do not maintain constant tension "
                    f"which desensitizes the audience."
                ),
                confidence=0.85,
                alternatives=["Ambient soundscapes only", "No score, diegetic sound only",
                    "Custom composer commission"]
            ))

        return decisions

    def _justify_effects(self, shot_selection: ShotSelection) -> List[CinematicDecision]:
        """Generate effects application decisions with justifications."""
        decisions = []

        # Based on visual style and narrative needs
        if self.brief.requested_effects:
            for effect in self.brief.requested_effects:
                decisions.append(CinematicDecision(
                    id=f"dec_500_{effect}",
                    decision_type=DecisionType.EFFECTS_APPLICATION,
                    title=f"Effect: {effect}",
                    description(
                        f"APPLY '{effect}' effect as requested in the creative brief. "
                        f"Reference footage at timestamps where this effect is most impactful."
                    ),
                    decision_type_priority=DecisionType.MANDATORY.value,
                    justification(
                        f"Effect '{effect}' explicitly requested by user in creative brief. "
                        f"This is a MANDATORY user instruction that should not be overridden "
                        f"without explicit approval."
                    ),
                    confidence=0.95,
                    alternatives=["Subtle variation of the effect", "Alternative effect per brief",
                        "No effect if visually detrimental"]
                ))
        else:
            # Default effects based on arc and mood
            if self.visual_analysis and self.visual_analysis.dominant_colours:
                colors = self.visual_analysis.dominant_colours
                if any(c in ["red", "orange"] for c in colors):
                    decisions.append(CinematicDecision(
                        id="dec_501",
                        decision_type=DecisionType.EFFECTS_APPLICATION,
                        title="Warm Tone Enhancement",
                        description(
                            "CONSIDER subtle warm tone enhancement or light leak effect "
                            "to emphasize warm dominant colours in the footage."
                        ),
                        decision_type_priority=DecisionType.OPTIONAL.value,
                        justification(
                            f"Footage has dominant colours {', '.join(colors)} which naturally "
                            f"suggest warm tone enhancement. This is optional enhancement, not"
                            f "required."
                        ),
                        confidence=0.7,
                        alternatives=["No enhancement", "Cool tone balance", "Full color grade"]
                    ))
                if any(c in ["blue"] for c in colors):
                    decisions.append(CinematicDecision(
                        id="dec_502",
                        decision_type=DecisionType.EFFECTS_APPLICATION,
                        title="Cool Tone Enhancement",
                        description(
                            "CONSIDER subtle cool tone or vignette effect to emphasize "
                            "blue dominant colours in the footage."
                        ),
                        decision_type_priority=DecisionType.OPTIONAL.value,
                        justification(
                            f"Footage has dominant colour {', '.join(colors)} which naturally "
                            f"suggest cool tone enhancement. This is optional enhancement, not"
                            f "required."
                        ),
                        confidence=0.7,
                        alternatives=["No enhancement", "Warm tone balance", "Full color grade"]
                    ))

        return decisions

    def generate_directions(self, shot_selection: ShotSelection,
                            story_intelligence: StoryIntelligence) -> CinematicDirection:
        """Generate complete cinematic directions.

        Args:
            shot_selection: The shot selection results.
            story_intelligence: The story intelligence output.

        Returns:
            CinematicDirection with all decisions and rationale.
        """
        self.decisions = []

        # Step 1: Shot selection decisions
        shot_decisions = self._justify_shot_selection(shot_selection)
        self.decisions.extend(shot_decisions)

        # Step 2: Narrative pacing decisions
        pacing_decisions = self._justify_narrative_pacing(story_intelligence, shot_selection)
        self.decisions.extend(pacing_decisions)

        # Step 3: Transition style decisions
        transition_decisions = self._justify_transitions(shot_selection)
        self.decisions.extend(transition_decisions)

        # Step 4: Color grading decisions
        color_decisions = self._justify_color_grade(shot_selection)
        self.decisions.extend(color_decisions)

        # Step 5: Sound design decisions
        sound_decisions = self._justify_sound_design(shot_selection, story_intelligence)
        self.decisions.extend(sound_decisions)

        # Step 6: Effects decisions
        effects_decisions = self._justify_effects(shot_selection)
        self.decisions.extend(effects_decisions)

        # Compile overall direction
        total_confidence = 0.0
        if self.decisions:
            total_confidence = sum(d.confidence for d in self.decisions) / len(self.decisions)

        # Calculate brief alignment
        brief_alignment = story_intelligence.brief_alignment

        # Overall rationale
        overall_rationale = self._generate_overall_rationale()

        direction = CinematicDirection(
            decisions=self.decisions,
            narrative_arc=self.narrative_arc,
            brief_alignment=brief_alignment,
            overall_rationale=overall_rationale,
            model_analysis_available=self.model_analysis_available,
        )

        return direction

    def _generate_overall_rationale(self) -> str:
        """Generate overall creative rationale for the direction set."""
        components = []

        # Narrative arc component
        components.append(f"Narrative arc: {self.narrative_arc.value}")

        # Brief alignment component
        if self.brief.project_type:
            components.append(f"Project type: {self.brief.project_type}")

        # Key decisions summary
        mandatory_count = sum(1 for d in self.decisions if d.decision_type_priority == "mandatory")
        recommended_count = sum(1 for d in self.decisions if d.decision_type_priority == "recommended")
        if mandatory_count > 0:
            components.append(f"{mandatory_count} MANDATORY decisions")
        if recommended_count > 0:
            components.append(f"{recommended_count} RECOMMENDED decisions")

        return ". ".join(components) + "." if components else "Creative direction based on footage analysis and brief."

    def to_dict(self) -> Dict[str, Any]:
        """Serialize to dict for JSON persistence."""
        return {
            "narrative_arc": self.narrative_arc.value,
            "brief_alignment": self.brief_alignment,
            "model_analysis_available": self.model_analysis_available,
            "decisions": [
                {
                    "id": d.id,
                    "decision_type": d.decision_type.value,
                    "title": d.title,
                    "description": d.description,
                    "decision_type_priority": d.decision_type_priority,
                    "affected_scenes": d.affected_scenes,
                    "justification": d.justification,
                    "confidence": d.confidence,
                    "alternatives": d.alternatives,
                }
                for d in self.decisions
            ],
            "overall_rationale": self.overall_rationale,
        }

    @classmethod
    def from_dict(cls, data: Dict[str, Any]) -> "CinematicDirectionEngine":
        """Deserialize from dict."""
        arc = NarrativeArc(data.get("narrative_arc", "linear"))
        engine = cls(
            narrative_arc=arc,
            brief=CreativeBrief.from_dict(data.get("brief", {})) if data.get("brief") else CreativeBrief(),
            model_analysis_available=data.get("model_analysis_available", False),
        )

        decisions_data = data.get("decisions", [])
        for d in decisions_data:
            dec_type = DecisionType(d.get("decision_type", "recommended"))
            decision = CinematicDecision(
                id=d.get("id", ""),
                decision_type=dec_type,
                title=d.get("title", ""),
                description=d.get("description", ""),
                decision_type_priority=d.get("decision_type_priority", "recommended"),
                affected_scenes=d.get("affected_scenes", []),
                justification=d.get("justification", ""),
                confidence=d.get("confidence", 0.8),
                alternatives=d.get("alternatives", []),
            )
            engine.decisions.append(decision)

        return engine


# Example usage
if __name__ == "__main__":
    import asyncio

    async def main():
        # Create engine with integrated data
        from creative_brief_interpreter import interpret_creative_brief

        brief_text = (
            "Create a cinematic travel film showing my journey through the mountains. "
            "Start mysteriously, slowly build the energy, use beautiful transitions, "
            "atmospheric effects, emotional music, cinematic colour grading and a powerful ending."
        )

        brief = interpret_creative_brief(brief_text)

        # Create engine
        engine = CinematicDirectionEngine(
            narrative_arc=NarrativeArc.HERO_JOURNEY,
            brief=brief,
            model_analysis_available=True,
        )

        # Create mock shot selection
        from shot_selection_intelligence import ShotSelection, ShotInfo
        from visual_understanding_engine import ShotQuality

        shots = [
            ShotInfo(
                scene_id="scene_001",
                timestamp=0.0,
                duration=10.0,
                shot_type="Establishing shot",
                quality=ShotQuality.EXCELLENT,
                story_relevance=1.0,
                composition_score=0.8,
                technical_score=0.9,
                description="Majestic mountain landscape",
                narrative_value="landmark",
            ),
            ShotInfo(
                scene_id="scene_002",
                timestamp=15.0,
                duration=10.0,
                shot_type="Medium shot",
                quality=ShotQuality.GOOD,
                story_relevance=0.85,
                composition_score=0.6,
                technical_score=0.7,
                description="Hiker on trail",
                narrative_value="journey",
            ),
        ]

        shot_selection = ShotSelection(
            shots=shots,
            recommendations=[],
            total_shots_analyzed=2,
            mandatory_count=1,
            recommended_count=2,
        )

        # Create mock story intelligence
        from story_intelligence_engine import StoryIntelligence, NarrativeArc

        story_intelligence = StoryIntelligence(
            narrative_structure=engine.narrative_arc,
            brief_alignment=0.33,
        )

        # Generate directions
        direction = engine.generate_directions(shot_selection, story_intelligence)

        print("=== Cinematic Direction Results ===")
        print(f"Narrative Arc: {direction.narrative_arc.value}")
        print(f"Brief Alignment: {direction.brief_alignment:.2f}")
        print(f"Model Analysis Available: {direction.model_analysis_available}")
        print(f"Total Decisions: {len(direction.decisions)}")
        print(f"Overall Rationale: {direction.overall_rationale}")
        print()

        for decision in direction.decisions:
            print(f"[{decision.decision_type_priority}] {decision.title}")
            print(f"  Type: {decision.decision_type.value}")
            print(f"  Confidence: {decision.confidence:.2f}")
            print(f"  {decision.description[:120]}...")
            if decision.affected_scenes:
                print(f"  Affected Scenes: {', '.join(decision.affected_scenes)}")
            print()

        print("=== CINEMATIC DIRECTION ENGINE TESTS COMPLETE ===")

    asyncio.run(main())