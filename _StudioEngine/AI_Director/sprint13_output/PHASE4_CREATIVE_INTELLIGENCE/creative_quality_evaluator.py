#!/usr/bin/env python3
"""Creative Quality Evaluator for FRAME Studio AI Director.

Evaluates the creative output against multiple metrics, separating objective
measurements from subjective AI evaluations. Provides evidence and explanations
for each evaluation score.
"""

from __future__ import annotations

from dataclasses import dataclass, field
from enum import Enum
from typing import Any, Dict, List, Optional


class EvaluationCategory(Enum):
    """Categories of creative quality evaluation."""
    BRIEF_ALIGNMENT = "brief_alignment"
    NARRATIVE_COHERENCE = "narrative_coherence"
    FOOTAGE_SUITABILITY = "footage_suitability"
    SHOT_DIVERSITY = "shot_diversity"
    CINEMATIC_CONSISTENCY = "cinematic_consistency"
    VISUAL_DIRECTION = "visual_direction"
    EFFECTS_RELEVANCE = "effects_relevance"
    SOUND_DIRECTION = "sound_direction"
    EMOTIONAL_PROGRESSION = "emotional_progression"


class EvaluationScore:
    """A quality evaluation score with evidence and classification."""
    def __init__(self,
                 category: EvaluationCategory,
                 score: float,
                 max_score: float = 1.0,
                 evidence: Optional[List[str]] = None,
                 subjective: bool = False,
                 explanation: str = ""):
        self.category = category
        self.score = score  # Normalized 0.0 to 1.0
        self.max_score = max_score
        self.evidence = evidence or []
        self.subjective = subjective
        self.explanation = explanation

    @property
    def percentage(self) -> str:
        return format(self.score / self.max_score * 100, ".1f") + "%" if self.max_score > 0 else "N/A"

    def to_dict(self) -> Dict[str, Any]:
        return {
            "category": self.category.value,
            "score": self.score,
            "max_score": self.max_score,
            "percentage": self.percentage,
            "evidence": self.evidence,
            "subjective": self.subjective,
            "explanation": self.explanation,
        }


@dataclass
class CreativeEvaluation:
    """Complete creative quality evaluation result."""
    evaluation_id: str
    """Unique evaluation identifier."""
    brief: Optional[Any] = None
    """The creative brief used as reference."""
    direction: Optional[Any] = None
    """The cinematic direction set evaluated."""
    scores: Dict[EvaluationCategory, EvaluationScore] = field(default_factory=dict)
    """Individual category scores."""
    overall_score: float = 0.0
    """Weighted overall quality score."""
    overall_percentage: str = ""
    """Overall quality percentage string."""
    recommendations: List[str] = field(default_factory=list)
    """Improvement recommendations."""
    completed_at: str = field(default_factory=lambda: __import__('datetime').datetime.now().isoformat())
    """When the evaluation was completed."""

    def compute_percentage(self) -> str:
        if self.overall_score >= 0:
            return format(self.overall_score * 100, ".1f") + "%"
        return "N/A"

    def compute_overall(self) -> float:
        """Compute weighted overall quality score from category scores."""
        if not self.scores:
            return 0.0

        weights = {
            EvaluationCategory.BRIEF_ALIGNMENT: 0.20,
            EvaluationCategory.NARRATIVE_COHERENCE: 0.20,
            EvaluationCategory.FOOTAGE_SUITABILITY: 0.15,
            EvaluationCategory.SHOT_DIVERSITY: 0.10,
            EvaluationCategory.CINEMATIC_CONSISTENCY: 0.15,
            EvaluationCategory.VISUAL_DIRECTION: 0.10,
            EvaluationCategory.EFFECTS_RELEVANCE: 0.05,
            EvaluationCategory.SOUND_DIRECTION: 0.05,
            EvaluationCategory.EMOTIONAL_PROGRESSION: 0.05,
        }

        total = 0.0
        total_weight = 0.0
        for cat, weight in weights.items():
            if cat in self.scores:
                score = self.scores[cat].score
                total += score * weight
                total_weight += weight

        return total / total_weight if total_weight > 0 else 0.0

    def to_dict(self) -> Dict[str, Any]:
        return {
            "evaluation_id": self.evaluation_id,
            "brief_id": getattr(self.brief, 'brief_id', '') if self.brief else '',
            "direction_decisions": len(getattr(self.direction, 'decisions', [])) if self.direction else 0,
            "overall_score": self.overall_score,
            "overall_percentage": format(self.overall_score / max(1, len(self.scores)) * 100, ".1f") + "%" if self.scores else "N/A",
            "scores": {cat: score.to_dict() for cat, score in self.scores.items()},
            "recommendations": self.recommendations,
            "completed_at": self.completed_at,
        }

    @classmethod
    def from_dict(cls, data: Dict[str, Any]) -> "CreativeEvaluation":
        eval = cls(
            evaluation_id=data.get("evaluation_id", ""),
        )
        eval.brief = data.get("brief")
        eval.direction = data.get("direction")

        scores_data = data.get("scores", {})
        for cat_str, score_data in scores_data.items():
            cat = EvaluationCategory(cat_str)
            score = EvaluationScore(
                category=cat,
                score=score_data.get("score", 0.0),
                max_score=score_data.get("max_score", 1.0),
                evidence=score_data.get("evidence", []),
                subjective=score_data.get("subjective", False),
                explanation=score_data.get("explanation", ""),
            )
            eval.scores[cat] = score

        eval.overall_score = data.get("overall_score", 0.0)
        eval.recommendations = data.get("recommendations", [])
        eval.completed_at = data.get("completed_at", eval.completed_at)

        return eval


def evaluate_brief_alignment(brief: Any, direction: Any) -> EvaluationScore:
    """Evaluate how well the cinematic directions align with the creative brief.

    Separates objective field presence from subjective content alignment.
    """
    if brief is None:
        return EvaluationScore(
            category=EvaluationCategory.BRIEF_ALIGNMENT,
            score=0.0,
            evidence=["No creative brief provided for alignment evaluation"],
            subjective=False,
            explanation="Cannot evaluate alignment without a creative brief."
        )

    # Objective: check mandatory fields presence
    mandatory_present = all([
        getattr(brief, 'project_type', None) is not None,
        getattr(brief, 'subject', None) is not None,
        getattr(brief, 'story_core', None) is not None,
    ])

    # Subjective: evaluate content alignment
    alignment_factors = []

    # Project type alignment
    project_type = getattr(brief, 'project_type', '')
    decisions = getattr(direction, 'decisions', []) if direction else []

    if project_type == "travel_film":
        # Check for travel-film-appropriate decisions
        travel_indicators = [
            any("travel" in str(d.title).lower() or "journey" in str(d.title).lower() for d in decisions),
            any(d.decision_type_priority == "MANDATORY" for d in decisions),  # Opening shot is mandatory
        ]
        alignment_factors.extend(travel_indicators)
    elif project_type == "documentary":
        alignment_factors.append(
            any("documentary" in str(d.title).lower() or "natural" in str(d.title).lower() for d in decisions)
        )
    elif project_type == "music_video":
        alignment_factors.append(
            any("music" in str(d.title).lower() or "beat" in str(d.title).lower() for d in decisions)
        )

    # Emotional direction alignment
    emotional_direction = getattr(brief, 'emotional_direction', None)
    if emotional_direction and direction:
        ed_alignment = any(
            emotional_direction.lower() in str(d.title).lower() or emotional_direction.lower() in str(d.justification).lower()
            for d in decisions
        )
        alignment_factors.append(ed_alignment)

    # Visual style alignment
    visual_style = getattr(brief, 'visual_style', None)
    if visual_style and direction:
        style_alignment = any(
            visual_style.lower() in str(d.title).lower() or visual_style.lower() in str(d.justification).lower()
            for d in decisions
        )
        alignment_factors.append(style_alignment)

    # Count satisfied factors
    satisfied = sum(1 for f in alignment_factors if f)
    total = len(alignment_factors) if alignment_factors else 1  # Avoid div by zero

    # Objective base score + subjective boost
    objective_score = 1.0 if mandatory_present else 0.0
    subjective_score = min(satisfied / total, 1.0) if total > 0 else 0.0

    # Combined: 60% objective, 40% subjective
    final_score = objective_score * 0.6 + subjective_score * 0.4

    # Build evidence
    evidence = []
    if mandatory_present:
        evidence.append("Mandatory brief fields (project_type, subject, story_core) present")
    else:
        missing = []
        if not getattr(brief, 'project_type', None):
            missing.append("project_type")
        if not getattr(brief, 'subject', None):
            missing.append("subject")
        if not getattr(brief, 'story_core', None):
            missing.append("story_core")
        evidence.append("Missing mandatory fields: " + ", ".join(missing))

    for i, f in enumerate(alignment_factors):
        if f:
            evidence.append(f"Alignment factor {i+1} satisfied")
        else:
            evidence.append(f"Alignment factor {i+1} not satisfied")

    explanation = ("Objective check of mandatory brief field presence (" + str(int(objective_score * 100)) + "%) "
                   "combined with subjective content alignment analysis (" + str(int(subjective_score * 100)) + "%)")

    return EvaluationScore(
        category=EvaluationCategory.BRIEF_ALIGNMENT,
        score=final_score,
        evidence=evidence,
        subjective=(subjective_score > 0),
        explanation=explanation
    )


def evaluate_narrative_coherence(direction: Any, story_intelligence: Any) -> EvaluationScore:
    """Evaluate narrative coherence of the cinematic directions."""
    decisions = getattr(direction, 'decisions', []) if direction else []
    arc = getattr(story_intelligence, 'narrative_structure', None) if story_intelligence else None

    if not decisions:
        return EvaluationScore(
            category=EvaluationCategory.NARRATIVE_COHERENCE,
            score=0.0,
            evidence=["No cinematic decisions to evaluate"],
            subjective=False,
            explanation="No decisions were generated for narrative coherence evaluation."
        )

    # Check that decision priorities are consistent with the narrative arc
    arc = getattr(story_intelligence, 'narrative_structure', None) if story_intelligence else None
    arc_type = arc.value if arc else "unknown"

    consistency_factors = []

    # Hero's journey should have rising action structure
    if arc_type == "hero_journey":
        # Check for pacing decisions that support hero's journey
        pacing_decisions = [d for d in decisions if d.decision_type.value == "narrative_pacing"]
        if pacing_decisions:
            consistency_factors.append(True)
        else:
            consistency_factors.append(False)

    # Check for mandatory opening shot (establishes narrative foundation)
    shot_decisions = [d for d in decisions if d.decision_type.value == "shot_selection"]
    if shot_decisions:
        has_opening = any(d.decision_type_priority == "MANDATORY" for d in shot_decisions)
        consistency_factors.append(has_opening)
    else:
        consistency_factors.append(False)

    # Check that we have a reasonable number of decisions
    has_sufficient_decisions = len(decisions) >= 3
    consistency_factors.append(has_sufficient_decisions)

    satisfied = sum(1 for f in consistency_factors if f)
    total = len(consistency_factors)

    score = satisfied / total if total > 0 else 0.0

    evidence = []
    if consistency_factors.count(True) > 0:
        evidence.append("Narrative coherence factors assessed against " + arc_type + " arc")
    for i, f in enumerate(consistency_factors):
        if f:
            evidence.append("Consistency factor " + str(i+1) + " satisfied")
        else:
            evidence.append("Consistency factor " + str(i+1) + " not satisfied")

    explanation = "Narrative coherence evaluated against " + arc_type + " story structure with " + \
                  str(satisfied) + "/" + str(total) + " consistency factors satisfied"

    return EvaluationScore(
        category=EvaluationCategory.NARRATIVE_COHERENCE,
        score=score,
        evidence=evidence,
        subjective=(satisfied < total),  # Subjective if not all factors pass
        explanation=explanation
    )


def evaluate_footage_suitability(direction: Any, visual_analysis: Any) -> EvaluationScore:
    """Evaluate how suitable the source footage is for the creative direction."""
    decisions = getattr(direction, 'decisions', []) if direction else []
    visual = getattr(visual_analysis, 'description', '') if visual_analysis else ''

    if not decisions:
        return EvaluationScore(
            category=EvaluationCategory.FOOTAGE_SUITABILITY,
            score=0.0,
            evidence=["No cinematic decisions to evaluate"],
            subjective=False,
            explanation="No decisions were generated for footage suitability evaluation."
        )

    suitability_factors = []

    # Check if high-quality source was identified
    high_quality_decisions = [d for d in decisions if "High-Quality" in d.title]
    if high_quality_decisions:
        suitability_factors.append(True)
    else:
        suitability_factors.append(False)

    # Check if footage was analyzed
    if visual and visual != 'NOT_ANALYZED' and visual != '':
        suitability_factors.append(True)
    else:
        suitability_factors.append(False)

    # Check shot quality references in decisions
    quality_references = any(
        "quality" in str(d.description).lower() or "source" in str(d.justification).lower()
        for d in decisions
    )
    suitability_factors.append(quality_references)

    satisfied = sum(1 for f in suitability_factors if f)
    total = len(suitability_factors)

    score = satisfied / total if total > 0 else 0.0

    evidence = []
    if suitability_factors.count(True) > 0:
        evidence.append("Footage suitability evaluated against " + str(len(decisions)) + " decisions")
    for i, f in enumerate(suitability_factors):
        if f:
            evidence.append("Suitability factor " + str(i+1) + " satisfied")
        else:
            evidence.append("Suitability factor " + str(i+1) + " not satisfied")

    explanation = "Footage suitability evaluated: " + str(satisfied) + "/" + str(total) + " factors satisfied"

    return EvaluationScore(
        category=EvaluationCategory.FOOTAGE_SUITABILITY,
        score=score,
        evidence=evidence,
        subjective=(satisfied < total),
        explanation=explanation
    )


def evaluate_shot_diversity(direction: Any) -> EvaluationScore:
    """Evaluate shot diversity across the cinematic direction set."""
    decisions = getattr(direction, 'decisions', []) if direction else []

    if not decisions:
        return EvaluationScore(
            category=EvaluationCategory.SHOT_DIVERSITY,
            score=0.0,
            evidence=["No cinematic decisions to evaluate"],
            subjective=False,
            explanation="No decisions were generated for shot diversity evaluation."
        )

    # Collect shot types from shot_selection decisions
    shot_decisions = [d for d in decisions if d.decision_type.value == "shot_selection"]

    diversity_factors = []

    if shot_decisions:
        # Check if there are decisions about shot type diversity
        diversity_decisions = [d for d in shot_decisions if "Diversity" in d.title]
        if diversity_decisions:
            diversity_factors.append(True)
        else:
            # Check if multiple shot types are implied by the decisions
            shot_types = set()
            for d in shot_decisions:
                if "Opening Shot:" in d.title:
                    shot_type = d.title.replace("Opening Shot: ", "")
                    shot_types.add(shot_type)

            if len(shot_types) >= 1:
                diversity_factors.append(True)
            else:
                diversity_factors.append(False)
    else:
        diversity_factors.append(False)

    # Check for recommended key narrative moments (different shot types)
    narrative_decisions = [d for d in decisions if d.decision_type.value == "shot_selection"]
    if narrative_decisions:
        has_key_shots = any("Key Narrative Moment" in d.title for d in narrative_decisions)
        diversity_factors.append(has_key_shots)
    else:
        diversity_factors.append(False)

    satisfied = sum(1 for f in diversity_factors if f)
    total = len(diversity_factors)

    score = satisfied / total if total > 0 else 0.0

    evidence = []
    if diversity_factors.count(True) > 0:
        evidence.append("Shot diversity assessed across " + str(len(decisions)) + " decisions")
    for i, f in enumerate(diversity_factors):
        if f:
            evidence.append("Diversity factor " + str(i+1) + " satisfied")
        else:
            evidence.append("Diversity factor " + str(i+1) + " not satisfied")

    explanation = "Shot diversity evaluated: " + str(satisfied) + "/" + str(total) + " factors satisfied"

    return EvaluationScore(
        category=EvaluationCategory.SHOT_DIVERSITY,
        score=score,
        evidence=evidence,
        subjective=(satisfied < total),
        explanation=explanation
    )


def evaluate_cinematic_consistency(direction: Any) -> EvaluationScore:
    """Evaluate cinematic consistency of the direction set."""
    decisions = getattr(direction, 'decisions', []) if direction else []

    if not decisions:
        return EvaluationScore(
            category=EvaluationCategory.CINEMATIC_CONSISTENCY,
            score=0.0,
            evidence=["No cinematic decisions to evaluate"],
            subjective=False,
            explanation="No decisions were generated for cinematic consistency evaluation."
        )

    consistency_factors = []

    # Check that all decisions have justifications
    decisions_with_justification = [d for d in decisions if d.justification]
    has_justifications = len(decisions_with_justification) == len(decisions)
    consistency_factors.append(has_justifications)

    # Check priority distribution (mix of mandatory, recommended, optional)
    priority_counts = {}
    for d in decisions:
        priority = d.decision_type_priority
        priority_counts[priority] = priority_counts.get(priority, 0) + 1

    has_mandatory = priority_counts.get("MANDATORY", 0) > 0
    has_recommended = priority_counts.get("RECOMMENDED", 0) > 0
    consistency_factors.append(has_mandatory)
    consistency_factors.append(has_recommended)

    # Check that decisions reference the narrative arc
    # Simplified: check if any decision justifications reference story arcs
    arc_mentioned = any(
        "hero_journey" in str(d.justification).lower() or "three-act" in str(d.justification).lower()
        for d in decisions
        if d.justification
    )
    # Actually let's just check justifications for arc references
    arc_mentioned = any(
        "hero_journey" in str(d.justification).lower() or "three-act" in str(d.justification).lower()
        for d in decisions
        if d.justification
    )
    consistency_factors.append(arc_mentioned)

    satisfied = sum(1 for f in consistency_factors if f)
    total = len(consistency_factors)

    score = satisfied / total if total > 0 else 0.0

    evidence = []
    if consistency_factors.count(True) > 0:
        evidence.append("Cinematic consistency evaluated across " + str(len(decisions)) + " decisions")
    for i, f in enumerate(consistency_factors):
        if f:
            evidence.append("Consistency factor " + str(i+1) + " satisfied")
        else:
            evidence.append("Consistency factor " + str(i+1) + " not satisfied")

    explanation = "Cinematic consistency evaluated: " + str(satisfied) + "/" + str(total) + " factors satisfied"

    return EvaluationScore(
        category=EvaluationCategory.CINEMATIC_CONSISTENCY,
        score=score,
        evidence=evidence,
        subjective=(satisfied < total),
        explanation=explanation
    )


def evaluate_visual_direction(direction: Any, brief: Any) -> EvaluationScore:
    """Evaluate visual direction quality."""
    decisions = getattr(direction, 'decisions', []) if direction else []
    visual_style = getattr(brief, 'visual_style', None) if brief else None

    if not decisions:
        return EvaluationScore(
            category=EvaluationCategory.VISUAL_DIRECTION,
            score=0.0,
            evidence=["No cinematic decisions to evaluate"],
            subjective=False,
            explanation="No decisions were generated for visual direction evaluation."
        )

    visual_factors = []

    # Check for color grade decisions
    color_decisions = [d for d in decisions if d.decision_type.value == "color_grade"]
    if color_decisions:
        visual_factors.append(True)
    else:
        visual_factors.append(False)

    # Check if visual style from brief is respected
    if visual_style and decisions:
        style_respected = any(
            visual_style.lower() in str(d.title).lower() or visual_style.lower() in str(d.justification).lower()
            for d in decisions
        )
        visual_factors.append(style_respected)
    else:
        visual_factors.append(False)  # No style to evaluate = neutral

    # Check for style prescriptions usage
    style_prescription_refs = any(
        "prescription" in str(d.justification).lower() or "LUT" in str(d.title).upper()
        for d in decisions
        if d.justification
    )
    visual_factors.append(style_prescription_refs)

    satisfied = sum(1 for f in visual_factors if f)
    total = len(visual_factors)

    score = satisfied / total if total > 0 else 0.0

    evidence = []
    if visual_factors.count(True) > 0:
        evidence.append("Visual direction evaluated across " + str(len(decisions)) + " decisions")
    for i, f in enumerate(visual_factors):
        if f:
            evidence.append("Visual factor " + str(i+1) + " satisfied")
        else:
            evidence.append("Visual factor " + str(i+1) + " not satisfied")

    explanation = "Visual direction evaluated: " + str(satisfied) + "/" + str(total) + " factors satisfied"

    return EvaluationScore(
        category=EvaluationCategory.VISUAL_DIRECTION,
        score=score,
        evidence=evidence,
        subjective=(satisfied < total),
        explanation=explanation
    )


def evaluate_effects_relevance(direction: Any, brief: Any) -> EvaluationScore:
    """Evaluate relevance of effects recommendations."""
    decisions = getattr(direction, 'decisions', []) if direction else []

    if not decisions:
        return EvaluationScore(
            category=EvaluationCategory.EFFECTS_RELEVANCE,
            score=0.0,
            evidence=["No cinematic decisions to evaluate"],
            subjective=False,
            explanation="No decisions were generated for effects relevance evaluation."
        )

    effects_decisions = [d for d in decisions if d.decision_type.value == "effects_application"]

    relevance_factors = []

    if effects_decisions:
        # Check if effects are classified by priority
        prioritized_effects = [d for d in effects_decisions if d.decision_type_priority in ("MANDATORY", "RECOMMENDED")]
        if prioritized_effects:
            relevance_factors.append(True)
        else:
            relevance_factors.append(False)

        # Check if user-requested effects are present
        requested_effects = getattr(brief, 'requested_effects', None) if brief else None
        if requested_effects:
            has_requested = any(
                any(req in str(d.title).lower() for req in requested_effects)
                for d in effects_decisions
            )
            relevance_factors.append(has_requested)
        else:
            # No specific requests, check for default effects
            relevance_factors.append(len(effects_decisions) > 0)
    else:
        relevance_factors.append(False)

    satisfied = sum(1 for f in relevance_factors if f)
    total = len(relevance_factors)

    score = satisfied / total if total > 0 else 0.0

    evidence = []
    if relevance_factors.count(True) > 0:
        evidence.append("Effects relevance evaluated across " + str(len(effects_decisions)) + " effects decisions")
    for i, f in enumerate(relevance_factors):
        if f:
            evidence.append("Relevance factor " + str(i+1) + " satisfied")
        else:
            evidence.append("Relevance factor " + str(i+1) + " not satisfied")

    explanation = "Effects relevance evaluated: " + str(satisfied) + "/" + str(total) + " factors satisfied"

    return EvaluationScore(
        category=EvaluationCategory.EFFECTS_RELEVANCE,
        score=score,
        evidence=evidence,
        subjective=(satisfied < total),
        explanation=explanation
    )


def evaluate_sound_direction(direction: Any, brief: Any) -> EvaluationScore:
    """Evaluate sound design quality."""
    decisions = getattr(direction, 'decisions', []) if direction else []

    if not decisions:
        return EvaluationScore(
            category=EvaluationCategory.SOUND_DIRECTION,
            score=0.0,
            evidence=["No cinematic decisions to evaluate"],
            subjective=False,
            explanation="No decisions were generated for sound direction evaluation."
        )

    sound_decisions = [d for d in decisions if d.decision_type.value == "sound_design"]

    sound_factors = []

    if sound_decisions:
        # Check if emotional direction is considered
        ed_decisions = [d for d in sound_decisions if "Emotional" in d.title or "Uplifting" in d.title or "Melancholic" in d.title or "Tense" in d.title]
        if ed_decisions:
            sound_factors.append(True)
        else:
            sound_factors.append(False)

        # Check if emotional_direction from brief is referenced
        emotional_direction = getattr(brief, 'emotional_direction', None) if brief else None
        if emotional_direction and sound_decisions:
            ed_referenced = any(
                emotional_direction.lower() in str(d.title).lower() or emotional_direction.lower() in str(d.justification).lower()
                for d in sound_decisions
            )
            sound_factors.append(ed_referenced)
        else:
            sound_factors.append(False)

        # Check for audio transition references
        transition_refs = any(
            "transition" in str(d.justification).lower() or "fade" in str(d.justification).lower()
            for d in sound_decisions
            if d.justification
        )
        sound_factors.append(transition_refs)
    else:
        sound_factors.append(False)

    satisfied = sum(1 for f in sound_factors if f)
    total = len(sound_factors)

    score = satisfied / total if total > 0 else 0.0

    evidence = []
    if sound_factors.count(True) > 0:
        evidence.append("Sound direction evaluated across " + str(len(sound_decisions)) + " sound decisions")
    for i, f in enumerate(sound_factors):
        if f:
            evidence.append("Sound factor " + str(i+1) + " satisfied")
        else:
            evidence.append("Sound factor " + str(i+1) + " not satisfied")

    explanation = "Sound direction evaluated: " + str(satisfied) + "/" + str(total) + " factors satisfied"

    return EvaluationScore(
        category=EvaluationCategory.SOUND_DIRECTION,
        score=score,
        evidence=evidence,
        subjective=(satisfied < total),
        explanation=explanation
    )


def evaluate_emotional_progression(direction: Any, story_intelligence: Any) -> EvaluationScore:
    """Evaluate emotional progression across the cinematic direction set."""
    decisions = getattr(direction, 'decisions', []) if direction else []
    arc = getattr(story_intelligence, 'narrative_structure', None) if story_intelligence else None

    if not decisions:
        return EvaluationScore(
            category=EvaluationCategory.EMOTIONAL_PROGRESSION,
            score=0.0,
            evidence=["No cinematic decisions to evaluate"],
            subjective=False,
            explanation="No decisions were generated for emotional progression evaluation."
        )

    progression_factors = []

    # Check for narrative pacing decisions (affects emotional pacing)
    pacing_decisions = [d for d in decisions if d.decision_type.value == "narrative_pacing"]
    if pacing_decisions:
        progression_factors.append(True)
    else:
        progression_factors.append(False)

    # Check for emotional direction alignment
    emotional_direction = False
    if pacing_decisions:
        # Check if any pacing decision references emotional content
        for d in pacing_decisions:
            if any(word in str(d.justification).lower() for word in ["uplifting", "melancholic", "tense", "energy", "sadness"]):
                emotional_direction = True
                break

    # If we have emotional direction decisions from sound design
    sound_decisions = [d for d in decisions if d.decision_type.value == "sound_design"]
    has_sound_emotional = any(
        "Uplifting" in d.title or "Melancholic" in d.title or "Tense" in d.title
        for d in sound_decisions
    )

    # Overall: check if there's some emotional guidance in the decisions
    has_any_emotional_guidance = any(
        "energy" in str(d.justification).lower() or "progress" in str(d.justification).lower() or "climax" in str(d.justification).lower()
        for d in decisions
        if d.justification
    )

    progression_factors.append(emotional_direction or has_any_emotional_guidance or has_sound_emotional)

    satisfied = sum(1 for f in progression_factors if f)
    total = len(progression_factors)

    score = satisfied / total if total > 0 else 0.0

    evidence = []
    if progression_factors.count(True) > 0:
        evidence.append("Emotional progression evaluated across " + str(len(decisions)) + " decisions")
    for i, f in enumerate(progression_factors):
        if f:
            evidence.append("Progression factor " + str(i+1) + " satisfied")
        else:
            evidence.append("Progression factor " + str(i+1) + " not satisfied")

    explanation = "Emotional progression evaluated: " + str(satisfied) + "/" + str(total) + " factors satisfied"

    return EvaluationScore(
        category=EvaluationCategory.EMOTIONAL_PROGRESSION,
        score=score,
        evidence=evidence,
        subjective=(satisfied < total),
        explanation=explanation
    )


def run_full_evaluation(
    brief: Any,
    direction: Any,
    story_intelligence: Any,
    visual_analysis: Any
) -> CreativeEvaluation:
    """Run the complete creative quality evaluation pipeline."""
    evaluation_id = "eval_" + __import__('uuid').uuid4().hex[:8]

    eval_obj = CreativeEvaluation(
        evaluation_id=evaluation_id,
        brief=brief,
        direction=direction,
    )

    # Run all evaluation categories
    eval_obj.scores[EvaluationCategory.BRIEF_ALIGNMENT] = evaluate_brief_alignment(brief, direction)
    eval_obj.scores[EvaluationCategory.NARRATIVE_COHERENCE] = evaluate_narrative_coherence(direction, story_intelligence)
    eval_obj.scores[EvaluationCategory.FOOTAGE_SUITABILITY] = evaluate_footage_suitability(direction, visual_analysis)
    eval_obj.scores[EvaluationCategory.SHOT_DIVERSITY] = evaluate_shot_diversity(direction)
    eval_obj.scores[EvaluationCategory.CINEMATIC_CONSISTENCY] = evaluate_cinematic_consistency(direction)
    eval_obj.scores[EvaluationCategory.VISUAL_DIRECTION] = evaluate_visual_direction(direction, brief)
    eval_obj.scores[EvaluationCategory.EFFECTS_RELEVANCE] = evaluate_effects_relevance(direction, brief)
    eval_obj.scores[EvaluationCategory.SOUND_DIRECTION] = evaluate_sound_direction(direction, brief)
    eval_obj.scores[EvaluationCategory.EMOTIONAL_PROGRESSION] = evaluate_emotional_progression(direction, story_intelligence)

    # Compute overall score
    eval_obj.overall_score = eval_obj.compute_overall()

    # Generate recommendations based on evaluation results
    eval_obj.recommendations = _generate_recommendations(eval_obj)

    return eval_obj


def _generate_recommendations(eval: CreativeEvaluation) -> List[str]:
    """Generate improvement recommendations based on evaluation results."""
    recommendations = []

    for cat, score in eval.scores.items():
        if score.score < 0.5:
            if cat == EvaluationCategory.BRIEF_ALIGNMENT:
                recommendations.append("Review creative brief for missing mandatory fields and improve content alignment")
            elif cat == EvaluationCategory.NARRATIVE_COHERENCE:
                recommendations.append("Add narrative pacing decisions aligned with the story arc structure")
            elif cat == EvaluationCategory.FOOTAGE_SUITABILITY:
                recommendations.append("Ensure high-quality source footage and confirm model-based analysis was performed")
            elif cat == EvaluationCategory.SHOT_DIVERSITY:
                recommendations.append("Include more shot type variety to support narrative pacing and engagement")
            elif cat == EvaluationCategory.CINEMATIC_CONSISTENCY:
                recommendations.append("Add justifications to all decisions and ensure priority distribution includes MANDATORY and RECOMMENDED items")
            elif cat == EvaluationCategory.VISUAL_DIRECTION:
                recommendations.append("Apply explicit visual style from brief and include color grading decisions")
            elif cat == EvaluationCategory.EFFECTS_RELEVANCE:
                recommendations.append("Include effects decisions with proper priority classification (MANDATORY/RECOMMENDED)")
            elif cat == EvaluationCategory.SOUND_DIRECTION:
                recommendations.append("Include sound design decisions that reference emotional direction and narrative structure")
            elif cat == EvaluationCategory.EMOTIONAL_PROGRESSION:
                recommendations.append("Add emotional pacing guidance and ensure sound design supports narrative emotional arc")

    if not recommendations:
        recommendations.append("Creative quality is within acceptable range; consider minor refinements")

    return recommendations


if __name__ == "__main__":
    import sys
    sys.path.insert(0, r'C:\davinci ai\_VideoProductionStudio\_StudioEngine\AI_Director')
    sys.path.insert(0, r'C:\davinci ai\_VideoProductionStudio\_StudioEngine\AI_Director\sprint13_output/PHASE4_CREATIVE_INTELLIGENCE')

    from cinematic_direction_engine import CinematicDirectionEngine, NarrativeArc
    from creative_brief_interpreter import interpret_creative_brief
    from shot_selection_intelligence import ShotSelection, ShotInfo, ShotQuality
    from story_intelligence_engine import StoryIntelligence, NarrativeArc
    from visual_understanding_engine import VisualAnalysis

    async def main():
        brief_text = (
            "Create a cinematic travel film showing my journey through the mountains. "
            "Start mysteriously, slowly build the energy, use beautiful transitions, "
            "atmospheric effects, emotional music, cinematic colour grading and a powerful ending."
        )

        brief = interpret_creative_brief(brief_text)

        engine = CinematicDirectionEngine(
            narrative_arc=NarrativeArc.HERO_JOURNEY,
            brief=brief,
        )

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

        story_intelligence = StoryIntelligence(
            narrative_structure=engine.narrative_arc,
            brief_alignment=0.33,
        )

        direction = engine.generate_directions(shot_selection, story_intelligence)

        # Run full evaluation
        eval_result = run_full_evaluation(brief, direction, story_intelligence,
                                          VisualAnalysis(description="mountain landscape, hero journey"))

        print("=== Creative Quality Evaluation Results ===")
        print("Evaluation ID: " + eval_result.evaluation_id)
        print("Overall Score: " + format(eval_result.overall_score, ".2f"))
        print("Overall Percentage: " + eval_result.overall_percentage)
        print()

        for cat, score in eval_result.scores.items():
            subj = " (subjective)" if score.subjective else ""
            print(f"{cat.value.replace('_', ' ').title()}: {score.percentage} {subj}")
            print(f"  Evidence: {', '.join(score.evidence[:3])}...")
            print(f"  Explanation: {score.explanation}")
            print()

        print("Recommendations:")
        for rec in eval_result.recommendations:
            print("  - " + rec)

        print("=== EVALUATION COMPLETE ===")

    asyncio.run(main())