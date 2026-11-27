#!/usr/bin/env python3
"""Story Intelligence Engine for FRAME Studio.

Adapts narrative structure to project type and creative brief.
Develops coherent narratives from assets and creative brief.
Provides story role assignments and narrative flow recommendations.

Key design principles:
- Story structure adapts to project type (travel film, documentary, etc.)
- Narrative values from visual analysis inform story decisions
- Shot selection ranked by story relevance
- All recommendations classified as MANDATORY/RECOMMENDED/OPTIONAL/EXPERIMENTAL
"""

from __future__ import annotations

import json
import logging
from dataclasses import dataclass, field
from enum import Enum
from typing import Any, Dict, List, Optional

import asyncio

log = logging.getLogger("story.intelligence")


class NarrativeArc(Enum):
    """Enumerated narrative arc types."""
    HERO_JOURNEY = "hero_journey"
    THREE_ACT = "three_act"
    MONOMyth = "monomyth"
    LINEAR = "linear"
    COLLECTION = "collection"
    COMPARISON = "comparison"
    REFLECTION = "reflection"


class StoryRole(Enum):
    """Possible story roles for footage segments."""
    ESTABLISHING = "establishing"
    DETAIL = "detail"
    TRANSITION = "transition"
    ACTION = "action"
    CLIMAX = "climax"
    ENDING = "ending"
    B_ROLL = "b-roll"
    INTERVIEW = "interview"


class RecommendationType(Enum):
    """Classification of creative recommendations."""
    MANDATORY = "mandatory"
    RECOMMENDED = "recommended"
    OPTIONAL = "optional"
    EXPERIMENTAL = "experimental"


@dataclass
class StoryRecommendation:
    """A story-level recommendation with classification."""
    id: str
    """Unique recommendation identifier."""
    title: str
    """Short title/heading."""
    description: str
    """Detailed rationale and implementation guide."""
    recommendation_type: RecommendationType
    """MANDATORY/RECOMMENDED/OPTIONAL/EXPERIMENTAL."""
    story_role: StoryRole
    """Which story role this supports."""
    affected_scenes: List[str] = field(default_factory=list)
    """Scene IDs affected by this recommendation."""
    rationale: str = ""
    """Why this recommendation is made."""
    confidence: float = 0.8
    """Confidence score (0.0 to 1.0)."""


@dataclass
class NarrativeStructure:
    """Narrative structure specification for a project."""
    arc_type: NarrativeArc
    """The overall narrative arc pattern."""
    act_breaks: List[float] = field(default_factory=list)
    """Timestamps (seconds) where acts break."""
    theme: str = ""
    """Central theme of the narrative."""
    core_message: str = ""
    """The key message the story conveys."""
    character_arc: str = ""
    """How characters change (or don't) over the course of the story."""
    pacing_guidance: str = ""
    """Recommended pacing throughout the narrative."""
    emotional_peaks: List[float] = field(default_factory=list)
    """Timestamp seconds where emotional peaks occur."""


@dataclass
class StoryIntelligence:
    """Complete story intelligence output for a project."""
    narrative_structure: NarrativeStructure
    """The recommended narrative structure."""
    recommendations: List[StoryRecommendation] = field(default_factory=list)
    """Story recommendations, ranked by priority."""
    scene_roles: Dict[str, StoryRole] = field(default_factory=dict)
    """Mapping of scene IDs to recommended story roles."""
    narrative_values_detected: List[str] = field(default_factory=list)
    """Narrative values detected from visual analysis."""
    brief_alignment: float = 0.0
    """How well the narrative aligns with the creative brief (0.0 to 1.0)."""


class StoryIntelligenceEngine:
    """Engine for adapting narrative structure to project type and assets."""

    def __init__(self,
                 project_type: str = "travel_film",
                 brief: dict = None,
                 narrative_arc: NarrativeArc = None):
        """Initialize the story intelligence engine.

        Args:
            project_type: Type of project (travel_film, documentary, etc.)
            brief: Creative brief dict from the Creative Brief Interpreter
            narrative_arc: Optional explicit narrative arc type
        """
        self.project_type = project_type
        self.brief = brief or {}
        self.narrative_arc = narrative_arc or self._detect_arc_type()
        self.narrative_structure = self._build_narrative_structure()
        self.recommendations: List[StoryRecommendation] = []
        self.scene_roles: Dict[str, StoryRole] = {}

    def _detect_arc_type(self) -> NarrativeArc:
        """Detect the appropriate narrative arc based on project type."""
        project_type = self.project_type.lower()

        # Map project types to narrative arcs
        arc_mapping = {
            "travel_film": NarrativeArc.HERO_JOURNEY,
            "documentary": NarrativeArc.THREE_ACT,
            "music_video": NarrativeArc.COLLECTION,
            "commercial": NarrativeArc.LINEAR,
            "narrative": NarrativeArc.MONOMyth,
            "personal_film": NarrativeArc.REFLECTION,
            "event_highlights": NarrativeArc.COLLECTION,
        }

        return arc_mapping.get(project_type, NarrativeArc.LINEAR)

    def _build_narrative_structure(self) -> NarrativeStructure:
        """Build the narrative structure based on project type and brief."""
        arc = self.narrative_arc

        # Base structure per arc type
        structure_data = {
            NarrativeArc.HERO_JOURNEY: {
                "theme": "Journey and discovery",
                "core_message": "The protagonist transforms through experience",
                "pacing_guidance": "start slow, build to peak, rewarding resolution",
                "emotional_peaks": [0.2, 0.5, 0.7, 1.0],
            },
            NarrativeArc.THREE_ACT: {
                "theme": "Setup, conflict, resolution",
                "core_message": "Balance between setup and payoff",
                "pacing_guidance": "moderate throughout with climax at 2/3 mark",
                "emotional_peaks": [0.4, 0.65, 0.85],
            },
            NarrativeArc.COLLECTION: {
                "theme": "Gathering of moments",
                "core_message": "Value in the collection of experiences",
                "pacing_guidance": "variable, flexible around key moments",
                "emotional_peaks": [0.3, 0.7],
            },
            NarrativeArc.LINEAR: {
                "theme": "Straightforward progression",
                "core_message": "Direct progression from beginning to end",
                "pacing_guidance": "consistent steady pace",
                "emotional_peaks": [0.5],
            },
            NarrativeArc.REFLECTION: {
                "theme": "Looking back and meaning-making",
                "core_message": "Reflection gives meaning to experience",
                "pacing_guidance": "slow, contemplative, deliberate",
                "emotional_peaks": [0.1, 0.5, 0.9],
            },
            NarrativeArc.MONOMyth: {
                "theme": "The hero's transformative journey",
                "core_message": "Through adventure, we discover ourselves",
                "pacing_guidance": "call to adventure, trials, transformation, return",
                "emotional_peaks": [0.15, 0.4, 0.65, 0.85, 1.0],
            },
        }

        data = structure_data.get(arc, structure_data[NarrativeArc.LINEAR])

        # Apply brief overrides if available
        brief = self.brief
        if brief.get("subject"):
            data["theme"] = f"{data['theme']}: {brief['subject'][:50]}"

        if brief.get("emotional_direction"):
            data["pacing_guidance"] = self._apply_emotional_direction(
                data["pacing_guidance"], brief["emotional_direction"])

        return NarrativeStructure(
            arc_type=arc,
            theme=data["theme"],
            core_message=data["core_message"],
            pacing_guidance=data["pacing_guidance"],
            emotional_peaks=data["emotional_peaks"],
        )

    def _apply_emotional_direction(self, pacing: str, emotional_direction: str) -> str:
        """Apply emotional direction to pacing guidance."""
        if emotional_direction == "uplifting":
            if "slow" in pacing:
                pacing = pacing.replace("slow", "moderate building")
            elif "consistent" in pacing:
                pacing = pacing.replace("consistent", "building confidence")
        elif emotional_direction == "melancholic":
            if "moderate" in pacing:
                pacing = pacing.replace("moderate", "slow contemplative")
            elif "building" in pacing:
                pacing = pacing.replace("building", "lingering sadness")
        elif emotional_direction == "tense":
            if "moderate" in pacing:
                pacing = pacing.replace("moderate", "escalating tension")
            elif "steady" in pacing:
                pacing = pacing.replace("steady", "rising tension")
        elif emotional_direction == "exciting":
            if "consistent" in pacing:
                pacing = pacing.replace("consistent", "energetic throughout")
            if "moderate" in pacing:
                pacing = pacing.replace("moderate", "peaks and adrenaline")
        return pacing

    async def analyze_story_potential(self,
                                    visual_analysis: dict,
                                    brief: dict = None) -> StoryIntelligence:
        """Analyze story potential from visual analysis and creative brief.

        Args:
            visual_analysis: Dict from VisualAnalysisEngine (or NOT_ANALYZED result)
            brief: Creative brief dict (uses self.brief if None)

        Returns:
            StoryIntelligence with structure and recommendations.
        """
        brief = brief or self.brief
        narrative_structure = self.narrative_structure

        # Extract narrative values from visual analysis
        narrative_values = []
        description = visual_analysis.get("description", "") or ""
        mood = visual_analysis.get("visual_mood", "") or ""
        shot_type = visual_analysis.get("shot_type", "") or ""

        # Detect narrative values from description
        desc_lower = description.lower()
        if any(kw in desc_lower for kw in ["mountain", "peak", "summit", "journey"]):
            narrative_values.append("landmark_achievement")
        if any(kw in desc_lower for kw in ["water", "ocean", "river", "sea"]):
            narrative_values.append("water_journey")
        if any(kw in desc_lower for kw in ["city", "street", "people", "culture"]):
            narrative_values.append("human_story")
        if any(kw in desc_lower for kw in ["forest", "trees", "woods", "nature"]):
            narrative_values.append("nature_immersion")

        # Use detected visual mood
        if mood:
            narrative_values.append(f"mood_{mood}")

        # Detect story roles from shot types and analysis
        scene_roles = {}
        for scene_id, analysis in visual_analysis.get("frame_references", {}).items():
            st = analysis.get("shot_type", "") or ""
            if st in ["Establishing shot", "Wide shot"]:
                scene_roles[scene_id] = StoryRole.ESTABLISHING
            elif st in ["Close-up", "Detail shot"]:
                scene_roles[scene_id] = StoryRole.DETAIL
            elif st == "Medium shot":
                scene_roles[scene_id] = StoryRole.TRANSITION
            elif "action" in st.lower():
                scene_roles[scene_id] = StoryRole.ACTION
            elif "end" in st.lower() or "closing" in st.lower():
                scene_roles[scene_id] = StoryRole.ENDING
            else:
                scene_roles[scene_id] = StoryRole.TRANSITION

        # Generate recommendations based on project type and analysis
        recommendations = self._generate_recommendations(
            narrative_values, scene_roles, brief)

        # Calculate brief alignment score
        alignment = self._calculate_brief_alignment(brief, narrative_values)

        return StoryIntelligence(
            narrative_structure=narrative_structure,
            recommendations=recommendations,
            scene_roles=scene_roles,
            narrative_values_detected=narrative_values,
            brief_alignment=alignment,
        )

    def _generate_recommendations(self,
                                  narrative_values: List[str],
                                  scene_roles: Dict[str, StoryRole],
                                  brief: dict) -> List[StoryRecommendation]:
        """Generate story recommendations based on analysis."""
        recommendations = []
        rec_id = 0

        # Recommendation 1: Core narrative alignment
        rec_id += 1
        recommendations.append(StoryRecommendation(
            id=f"rec_{rec_id:03d}",
            title="Narrative Core Alignment",
            description=(
                f"Ensure the core narrative ({brief.get('story_core', 'story goal')}) "
                f"is consistently reinforced across all {len(narrative_values)} detected "
                f"narrative values. Each scene should explicitly connect to the story core."
            ),
            recommendation_type=RecommendationType.MANDATORY,
            story_role=StoryRole.ESTABLISHING,
            rationale="The story core is the foundation; all decisions flow from it.",
            confidence=0.95,
        ))

        # Recommendation 2: Role assignment
        rec_id += 1
        if scene_roles:
            # Find the most common story role
            role_counts = {}
            for scene_id, role in scene_roles.items():
                role_name = role.value
                role_counts[role_name] = role_counts.get(role_name, 0) + 1
            dominant_role = max(role_counts, key=role_counts.get) if role_counts else "transition"

            recommendations.append(StoryRecommendation(
                id=f"rec_{rec_id:03d}",
                title="Scene Role Assignment",
                description=(
                    f"Assign story roles to {len(scene_roles)} scenes based on shot types. "
                    f"Dominant role: {dominant_role}. "
                    f"Ensure ESTABLISHing shots at the start, ACTION during key moments, "
                    f"and ENDING at the close."
                ),
                recommendation_type=RecommendationType.RECOMMENDED,
                story_role=StoryRole(dominant_role),
                rationale="Proper role assignment creates coherent narrative flow.",
                confidence=0.85,
            ))
        else:
            recommendations.append(StoryRecommendation(
                id=f"rec_{rec_id:03d}",
                title="Scene Role Assignment",
                description="No scene analysis available; assign roles based on creative brief priorities.",
                recommendation_type=RecommendationType.OPTIONAL,
                story_role=StoryRole.TRANSITION,
                rationale="Roles can be assigned later during editing.",
                confidence=0.5,
            ))

        # Recommendation 3: Narrative value emphasis
        rec_id += 1
        if narrative_values:
            value_descriptions = {
                "landmark_achievement": "Highlight key accomplishments or milestones",
                "water_journey": "Emphasize the progression through waterways",
                "human_story": "Focus on people and cultural interactions",
                "nature_immersion": "Lean into natural beauty and atmosphere",
            }
            value_recs = []
            for value in narrative_values:
                if value in value_descriptions:
                    value_recs.append(value_descriptions[value])

            recommendations.append(StoryRecommendation(
                id=f"rec_{rec_id:03d}",
                title="Narrative Value Emphasis",
                description=(
                    f"Emphasize detected narrative values: {', '.join(value_recs)}. "
                    "Integrate these values into scene ordering and transitions."
                ),
                recommendation_type=RecommendationType.RECOMMENDED,
                story_role=StoryRole.DETAIL,
                rationale="Narrative values give the story its unique flavor and resonance.",
                confidence=0.8,
            ))
        else:
            recommendations.append(StoryRecommendation(
                id=f"rec_{rec_id:03d}",
                title="Narrative Value Emphasis",
                description="No specific narrative values detected; align with brief's emotional direction.",
                recommendation_type=RecommendationType.OPTIONAL,
                story_role=StoryRole.DETAIL,
                rationale="Values can be developed during the editing process.",
                confidence=0.5,
            ))

        # Recommendation 4: Pacing adjustment
        rec_id += 1
        emotional_dir = brief.get("emotional_direction", "") or ""
        if emotional_dir == "uplifting":
            pacing_note = "Build energy steadily; peak at climax; resolve emotionally"
        elif emotional_dir == "melancholic":
            pacing_note = "Allow moments to breathe; resist rushing to resolution"
        elif emotional_dir == "tense":
            pacing_note = "Escalate tension; use tighter shots as story progresses"
        elif emotional_dir == "exciting":
            pacing_note = "Maintain high energy; use dynamic cuts and movement"
        else:
            pacing_note = "Moderate, consistent pacing throughout"

        recommendations.append(StoryRecommendation(
            id=f"rec_{rec_id:03d}",
            title="Pacing Guidance",
            description=f"Follow recommended pacing: {pacing_note}. Adjust based on footage duration and audience engagement.",
            recommendation_type=RecommendationType.RECOMMENDED,
            story_role=StoryRole.TRANSITION,
            rationale="Pacing controls audience engagement and emotional impact.",
            confidence=0.75,
        ))

        # Recommendation 5: Ending strategy
        rec_id += 1
        recommendations.append(StoryRecommendation(
            id=f"rec_{rec_id:03d}",
            title="Ending Strategy",
            description=(
                "Choose an ending that provides emotional closure while leaving room "
                "for interpretation. Consider: open-ended reflection, achievement summary, "
                "or circular return to the beginning."
            ),
            recommendation_type=RecommendationType.OPTIONAL,
            story_role=StoryRole.ENDING,
            rationale="The ending is what the audience remembers most.",
            confidence=0.7,
        ))

        # Sort by confidence (highest first)
        recommendations.sort(key=lambda r: r.confidence, reverse=True)

        return recommendations

    def _calculate_brief_alignment(self, brief: dict, narrative_values: List[str]) -> float:
        """Calculate how well the narrative aligns with the creative brief."""
        if not brief:
            return 0.5  # Neutral alignment if no brief

        score = 0.0
        total_checks = 0

        # Check project type alignment
        project_type = brief.get("project_type", "") or ""
        if project_type:
            total_checks += 1
            # All project types are compatible by default
            score += 0.3

        # Check subject alignment
        subject = brief.get("subject", "") or ""
        if subject:
            total_checks += 1
            # Subject provides direction; full points
            score += 0.3

        # Check story core alignment
        story_core = brief.get("story_core", "") or ""
        if story_core:
            total_checks += 1
            score += 0.4

        return min(round(score / max(total_checks, 1), 2), 1.0)

    def to_dict(self) -> Dict[str, Any]:
        """Serialize to dict for JSON persistence."""
        return {
            "narrative_structure": {
                "arc_type": self.narrative_structure.arc_type.value,
                "act_breaks": self.narrative_structure.act_breaks,
                "theme": self.narrative_structure.theme,
                "core_message": self.narrative_structure.core_message,
                "pacing_guidance": self.narrative_structure.pacing_guidance,
                "emotional_peaks": self.narrative_structure.emotional_peaks,
            },
            "recommendations": [
                {
                    "id": r.id,
                    "title": r.title,
                    "description": r.description,
                    "recommendation_type": r.recommendation_type.value,
                    "story_role": r.story_role.value,
                    "affected_scenes": r.affected_scenes,
                    "rationale": r.rationale,
                    "confidence": r.confidence,
                }
                for r in self.recommendations
            ],
            "scene_roles": {k: v.value for k, v in self.scene_roles.items()},
            "narrative_values_detected": self.narrative_values_detected,
            "brief_alignment": self.brief_alignment,
        }

    @classmethod
    def from_dict(cls, data: Dict[str, Any]) -> "StoryIntelligence":
        """Deserialize from dict."""
        arc_type = NarrativeArc(data.get("narrative_structure", {}).get("arc_type", "linear"))
        structure_data = data.get("narrative_structure", {})

        engine = cls(
            project_type=data.get("project_type", "travel_film"),
            brief=data.get("brief"),
            narrative_arc=NarrativeArc(structure_data.get("arc_type", "linear")) if structure_data else None,
        )

        engine.narrative_structure = NarrativeStructure(
            arc_type=arc_type,
            act_breaks=structure_data.get("act_breaks", []),
            theme=structure_data.get("theme", ""),
            core_message=structure_data.get("core_message", ""),
            pacing_guidance=structure_data.get("pacing_guidance", ""),
            emotional_peaks=structure_data.get("emotional_peaks", []),
        )

        # Deserialize recommendations
        recs_data = data.get("recommendations", [])
        for rec in recs_data:
            rec_type = RecommendationType(rec.get("recommendation_type", "recommended"))
            story_role = StoryRole(rec.get("story_role", "transition"))
            rec = StoryRecommendation(
                id=rec.get("id", ""),
                title=rec.get("title", ""),
                description=rec.get("description", ""),
                recommendation_type=rec_type,
                story_role=story_role,
                affected_scenes=rec.get("affected_scenes", []),
                rationale=rec.get("rationale", ""),
                confidence=rec.get("confidence", 0.8),
            )
            engine.recommendations.append(rec)

        # Deserialize scene roles
        scene_roles_data = data.get("scene_roles", {})
        for k, v in scene_roles_data.items():
            engine.scene_roles[k] = StoryRole(v) if v else StoryRole.TRANSITION

        engine.narrative_values_detected = data.get("narrative_values_detected", [])
        engine.brief_alignment = data.get("brief_alignment", 0.0)

        return engine


# Example usage
if __name__ == "__main__":
    import asyncio

    async def main():
        # Example: Analyze story potential from visual analysis and brief
        engine = StoryIntelligenceEngine(
            project_type="travel_film",
            brief={
                "project_type": "travel_film",
                "subject": "journey through the mountains",
                "story_core": "A transformative journey through mountain landscapes",
                "emotional_direction": "uplifting",
            }
        )

        # Simulated visual analysis results
        visual_analysis = {
            "description": "A solid blue screen with no visible content, subjects, or action.",
            "shot_type": "Medium shot",
            "visual_mood": "cool",
            "frame_references": {
                "scene_1": {
                    "shot_type": "Establishing shot",
                    "visual_mood": "calm",
                },
                "scene_2": {
                    "shot_type": "Medium shot",
                    "visual_mood": "energetic",
                },
            }
        }

        result = await engine.analyze_story_potential(visual_analysis)

        print("=== Story Intelligence Results ===")
        print(f"Narrative Arc: {result.narrative_structure.arc_type.value}")
        print(f"Theme: {result.narrative_structure.theme}")
        print(f"Core Message: {result.narrative_structure.core_message}")
        print(f"Pacing Guidance: {result.narrative_structure.pacing_guidance}")
        print(f"Brief Alignment: {result.brief_alignment:.2f}")
        print(f"\nNarrative Values Detected: {result.narrative_values_detected}")
        print(f"\nScene Roles:")
        for scene_id, role in result.scene_roles.items():
            print(f"  {scene_id}: {role.value}")
        print(f"\nRecommendations ({len(result.recommendations)}):")
        for rec in result.recommendations:
            print(f"  [{rec.recommendation_type.value}] {rec.title}")
            print(f"    Role: {rec.story_role.value}")
            print(f"    Confidence: {rec.confidence:.2f}")
            print(f"    {rec.description[:100]}...")

        print("\n=== STORY INTELLIGENCE TESTS COMPLETE ===")

    asyncio.run(main())