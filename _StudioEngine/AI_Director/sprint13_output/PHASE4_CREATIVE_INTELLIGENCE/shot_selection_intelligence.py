#!/usr/bin/env python3
"""Shot Selection Intelligence for FRAME Studio AI Director.

Ranks footage by story relevance (0.0-1.0), composition score, and technical quality.
Classifies recommendations by priority: MANDATORY/RECOMMENDED/OPTIONAL/EXPERIMENTAL.
"""

from __future__ import annotations

from dataclasses import dataclass, field
from enum import Enum
from typing import Any, Dict, List, Optional

import sys
sys.path.insert(0, r'C:\davinci ai\_VideoProductionStudio\_StudioEngine\AI_Director')
sys.path.insert(0, r'C:\davinci ai\_VideoProductionStudio\_StudioEngine\AI_Director\sprint13_output/PHASE4_CREATIVE_INTELLIGENCE')


# region Shot Quality Enum

class ShotQuality(Enum):
    """Quality classification for shots."""
    EXCELLENT = "excellent"
    GOOD = "good"
    FAIR = "fair"
    POOR = "poor"


# endregion


# region Shot Info Dataclass

@dataclass
class ShotInfo:
    """Information about a single shot."""
    scene_id: str = ""
    timestamp: float = 0.0
    duration: float = 0.0
    shot_type: str = ""
    quality: ShotQuality = ShotQuality.FAIR
    story_relevance: float = 0.0
    composition_score: float = 0.0
    technical_score: float = 0.0
    description: str = ""
    narrative_value: str = ""


# endregion


# region Shot Priority Enum

class ShotPriority(Enum):
    """Priority classification for shot recommendations."""
    MANDATORY = "mandatory"
    RECOMMENDED = "recommended"
    OPTIONAL = "optional"
    EXPERIMENTAL = "experimental"


# endregion


# region Shot Selection Recommendation Dataclass

@dataclass
class ShotSelectionRecommendation:
    """A recommendation for a particular shot."""
    shot_id: str
    priority: ShotPriority
    story_relevance: float = 0.0
    composition_score: float = 0.0
    technical_score: float = 0.0
    description: str = ""
    narrative_value: str = ""


# endregion


# region Shot Selection Dataclass

@dataclass
class ShotSelection:
    """Result of intelligent shot selection analysis."""
    shots: List[ShotInfo] = field(default_factory=list)
    recommendations: List[ShotSelectionRecommendation] = field(default_factory=list)
    total_shots_analyzed: int = 0
    mandatory_count: int = 0
    recommended_count: int = 0

# endregion


# region Shot Selection Engine

class ShotSelectionEngine:
    """Engine for intelligent shot selection with story relevance ranking."""

    def __init__(self,
                 project_type: str = "travel_film",
                 brief: dict = None,
                 narrative_roles: dict = None):
        """Initialize the shot selection engine.

        Args:
            project_type: Type of project (travel_film, documentary, etc.)
            brief: Creative brief dict from Creative Brief Interpreter
            narrative_roles: Dict mapping scene IDs to story roles
        """
        self.project_type = project_type
        self.brief = brief or {}
        self.narrative_roles = narrative_roles or {}
        self.shots: List[ShotInfo] = []
        self.recommendations: List[ShotSelectionRecommendation] = []

    def _calculate_story_relevance(self, index: int, total: int, narrative_role: str = "") -> float:
        """Calculate story relevance score for a shot.

        Args:
            index: Index of the shot in the sequence
            total: Total number of shots
            narrative_role: Narrative role of the scene (mandatory, key, secondary, etc.)

        Returns:
            Story relevance score (0.0 to 1.0)
        """
        # Higher relevance for mandatory story roles
        if narrative_role in ('mandatory', 'key', 'primary'):
            return 0.9
        elif narrative_role in ('secondary', 'important'):
            return 0.7

        # Base relevance decreases for later shots in the sequence
        # but increases for climactic moments
        progress = (index + 1) / total if total > 0 else 0.5

        # Climactic shots (near the end) have higher relevance
        if progress > 0.7:
            return 0.8
        elif progress > 0.4:
            return 0.6
        else:
            return 0.5

    def _calculate_composition_score(self, shot_type: str) -> float:
        """Calculate composition score for a shot.

        Args:
            shot_type: The type of shot (e.g., 'establishing', 'closeup')

        Returns:
            Composition score (0.0 to 1.0)
        """
        # Base composition scores by shot type
        composition_base = {
            "establishing": 0.8,
            "medium": 0.7,
            "closeup": 0.75,
            "wide": 0.6,
            "overthe_shoulder": 0.65,
        }

        return composition_base.get(shot_type, 0.5)

    async def analyze_shots(self,
                           visual_analyses: List[Dict[str, Any]],
                           source_duration: float) -> ShotSelection:
        """Analyze and rank shots from visual analyses.

        Args:
            visual_analyses: List of dicts from VisualAnalysisEngine (or NOT_ANALYZED results)
            source_duration: Total duration of the source video in seconds

        Returns:
            ShotSelection with ranked shots and recommendations.
        """
        self.shots = []
        self.recommendations = []

        num_segments = len(visual_analyses)
        if num_segments == 0:
            return ShotSelection(
                shots=[],
                total_shots_analyzed=0,
                mandatory_count=0,
                recommended_count=0,
            )

        # Divide the source video into segments corresponding to visual analyses
        segment_duration = source_duration / num_segments if num_segments > 0 else 0

        for i, analysis in enumerate(visual_analyses):
            # Get timestamp for this segment (center of segment)
            ts = (i + 0.5) * segment_duration if segment_duration > 0 else float(i)

            # Extract shot and quality information from dict
            shot_type = analysis.get("shot_type", "") or ""
            quality_str = analysis.get("quality", "fair") or "fair"
            description = analysis.get("description", "") or ""
            visual_mood = analysis.get("visual_mood", "") or ""
            story_roles = analysis.get("story_roles", []) or []

            # Convert quality string to enum
            try:
                quality = ShotQuality[quality_str]
            except KeyError:
                quality = ShotQuality.FAIR

            # Calculate story relevance based on narrative roles and progress
            narrative_role = self.narrative_roles.get(analysis.get('scene_id', f'shot_{i}', ''), '') if self.narrative_roles else ''
            story_relevance = self._calculate_story_relevance(i, num_segments, narrative_role)

            # Calculate composition score based on shot type
            composition_score = self._calculate_composition_score(shot_type)

            # Calculate technical score from analysis if available
            technical_score = analysis.get("technical_score", 0.5) or 0.5
            technical_score = min(1.0, max(0.0, technical_score))

            # Create ShotInfo object
            shot_info = ShotInfo(
                scene_id=analysis.get("scene_id", f"shot_{i}"),
                timestamp=ts,
                duration=segment_duration if segment_duration > 0 else 10.0,
                shot_type=shot_type,
                quality=quality,
                story_relevance=story_relevance,
                composition_score=composition_score,
                technical_score=technical_score,
                description=description,
                narrative_value=analysis.get("narrative_value", ""),
            )

            self.shots.append(shot_info)

            # Determine priority based on story relevance and quality
            if story_relevance >= 0.8 and quality in [ShotQuality.EXCELLENT, ShotQuality.GOOD]:
                priority = ShotPriority.MANDATORY
            elif story_relevance >= 0.6 or quality in [ShotQuality.GOOD, ShotQuality.FAIR]:
                priority = ShotPriority.RECOMMENDED
            elif story_relevance >= 0.4:
                priority = ShotPriority.OPTIONAL
            else:
                priority = ShotPriority.EXPERIMENTAL

            # Add recommendation
            rec = ShotSelectionRecommendation(
                shot_id=shot_info.scene_id,
                priority=priority,
                story_relevance=story_relevance,
                composition_score=composition_score,
                technical_score=technical_score,
                description=description,
                narrative_value=shot_info.narrative_value,
            )
            self.recommendations.append(rec)

        # Count priorities
        mandatory = sum(1 for r in self.recommendations if r.priority == ShotPriority.MANDATORY)
        recommended = sum(1 for r in self.recommendations if r.priority == ShotPriority.RECOMMENDED)

        return ShotSelection(
            shots=self.shots,
            recommendations=self.recommendations,
            total_shots_analyzed=num_segments,
            mandatory_count=mandatory,
            recommended_count=recommended,
        )

    async def analyze_shots_from_brief(self, source_duration: float = 30.0) -> ShotSelection:
        """Analyze shots based on project type with default visual analysis.

        Args:
            source_duration: Total duration of the source video in seconds

        Returns:
            ShotSelection with ranked shots and recommendations.
        """
        # Create default visual analyses based on project type
        visual_analyses = [
            {
                "scene_id": f"scene_{i:03d}",
                "shot_type": "medium",
                "quality": "good" if i < 3 else "fair",
                "description": f"Shot {i+1} from project",
                "visual_mood": "neutral",
                "story_roles": {},
                "technical_score": 0.7,
            }
            for i in range(min(5, int(source_duration / 10)))
        ]

        return await self.analyze_shots(visual_analyses, source_duration)


# endregion


# Example usage
if __name__ == "__main__":
    import asyncio

    async def test():
        engine = ShotSelectionEngine(project_type="travel_film")

        # Test with dict-based visual analyses
        visual_analyses = [
            {
                "scene_id": "scene_001",
                "shot_type": "establishing",
                "quality": "good",
                "description": "Opening establishing shot",
                "visual_mood": "awe-inspiring",
                "story_roles": {},
                "technical_score": 0.8,
            },
            {
                "scene_id": "scene_002",
                "shot_type": "closeup",
                "quality": "excellent",
                "description": "Close-up of subject",
                "visual_mood": "intimate",
                "story_roles": {},
                "technical_score": 0.9,
            },
            {
                "scene_id": "scene_003",
                "shot_type": "wide",
                "quality": "fair",
                "description": "Wide landscape view",
                "visual_mood": "peaceful",
                "story_roles": {},
                "technical_score": 0.6,
            },
        ]

        source_duration = 30.0

        shot_selection = await engine.analyze_shots(visual_analyses, source_duration)

        print("=== Shot Selection Results ===")
        print(f"Total shots analyzed: {shot_selection.total_shots_analyzed}")
        print(f"Mandatory: {shot_selection.mandatory_count}")
        print(f"Recommended: {shot_selection.recommended_count}")
        print()

        for shot in shot_selection.shots:
            print(f"Shot {shot.scene_id}:")
            print(f"  Type: {shot.shot_type}")
            print(f"  Quality: {shot.quality.value}")
            print(f"  Story relevance: {shot.story_relevance:.2f}")
            print(f"  Composition: {shot.composition_score:.2f}")
            print(f"  Technical: {shot.technical_score:.2f}")

        print()
        for rec in shot_selection.recommendations:
            print(f"Recommendation: {rec.shot_id} -> {rec.priority.value} "
                  f"(relevance: {rec.story_relevance:.2f}, composition: {rec.composition_score:.2f})")

    asyncio.run(test())