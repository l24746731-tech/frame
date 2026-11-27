#!/usr/bin/env python3
"""Creative Revision System for FRAME Studio AI Director.

Supports natural-language feedback instructions such as:
- "The opening is too slow. Make it more dramatic."
- "Use more scenic footage."
- "Reduce unnecessary transitions."
- "Make the ending more emotional."
- "Improve the colour direction."

The revision engine must:
1. Interpret feedback.
2. Identify affected creative decisions.
3. Update affected story elements.
4. Update affected shot selections.
5. Update visual recommendations.
6. Update audio recommendations.
7. Preserve unaffected decisions.
8. Record revision history.
9. Re-evaluate the revised plan.

Support versioned creative plans.
Do not rebuild the entire plan for a small revision.
"""

from __future__ import annotations

from dataclasses import dataclass, field
from enum import Enum
from typing import Any, Dict, List, Optional


class RevisionStatus(Enum):
    """Status of a creative revision."""
    PENDING = "pending"
    IN_PROGRESS = "in_progress"
    COMPLETED = "completed"
    REVERTED = "reverted"


@dataclass
class RevisionRecord:
    """A record of a creative revision."""
    id: str
    """Unique revision identifier."""
    timestamp: str
    """When the revision was made."""
    feedback: str
    """The original feedback text."""
    affected_decisions: List[str] = field(default_factory=list)
    """IDs of decisions affected by this revision."""
    changes_summary: str = ""
    """Summary of changes made."""
    status: RevisionStatus = RevisionStatus.PENDING
    """Current revision status."""
    parent_revision: Optional[str] = None
    """ID of the revision this builds upon (for versioning)."""


@dataclass
class CreativePlan:
    """A versioned creative plan with revision history."""
    plan_id: str
    """Unique plan identifier."""
    version: int = 1
    """Current version number."""
    brief: Any = None
    """The creative brief."""
    direction: Any = None
    """The cinematic direction set."""
    revisions: List[RevisionRecord] = field(default_factory=list)
    """Revision history."""
    created_at: str = field(default_factory=lambda: __import__('datetime').datetime.now().isoformat())
    """When the plan was created."""

    def add_revision(self, feedback: str, affected_decision_ids: List[str]) -> RevisionRecord:
        """Add a new revision to the plan."""
        revision_id = "rev_" + __import__('uuid').uuid4().hex[:8]
        timestamp = __import__('datetime').datetime.now().isoformat()

        record = RevisionRecord(
            id=revision_id,
            timestamp=timestamp,
            feedback=feedback,
            affected_decisions=affected_decision_ids,
            status=RevisionStatus.IN_PROGRESS,
        )

        # Set parent revision if this builds on a previous revision
        if self.revisions:
            record.parent_revision = self.revisions[-1].id

        self.revisions.append(record)
        self.version += 1
        return record

    def get_decision_ids(self) -> List[str]:
        """Get all decision IDs in the current plan."""
        decisions = []
        direction = self.direction
        if direction and hasattr(direction, 'decisions'):
            for d in direction.decisions:
                decisions.append(d.id)
        return decisions

    def get_revision(self, revision_id: str) -> Optional[RevisionRecord]:
        """Get a specific revision by ID."""
        for rev in self.revisions:
            if rev.id == revision_id:
                return rev
        return None


class CreativeRevisionEngine:
    """Engine for interpreting and executing creative revisions."""

    # Feedback interpretation patterns - ordered by specificity (most specific first)
    INTERPRETATION_PATTERNS = {
        "dramatic": {
            "category": "narrative_pacing",
            "operation": "increase_drama",
            "description": "Increase dramatic emphasis",
        },
        "too_slow": {
            "category": "narrative_pacing",
            "operation": "accelerate_pacing",
            "description": "Make the opening more dramatic by accelerating pacing",
        },
        "slow_opening": {
            "category": "shot_selection",
            "operation": "modify_pacing",
            "description": "Opening scene pacing adjustment",
        },
        "scenic_footage": {
            "category": "shot_selection",
            "operation": "add_scenic_shots",
            "description": "Incorporate more scenic footage",
        },
        "unnecessary_transitions": {
            "category": "transition_style",
            "operation": "reduce_transitions",
            "description": "Remove or reduce unnecessary transitions",
        },
        "more_emotional": {
            "category": "sound_design",
            "operation": "enhance_emotion",
            "description": "Make the ending more emotional via sound design",
        },
        "emotional_ending": {
            "category": "narrative_pacing",
            "operation": "emotional_resolution",
            "description": "Enhance emotional impact of ending",
        },
        "colour_direction": {
            "category": "color_grade",
            "operation": "adjust_color",
            "description": "Improve or adjust colour direction",
        },
        "colour_improve": {
            "category": "color_grade",
            "operation": "enhance_color",
            "description": "Improve colour grading",
        },
    }

    def interpret_feedback(self, feedback: str) -> Dict[str, any]:
        """Interpret natural-language feedback into structured revision parameters.

        Args:
            feedback: Natural-language feedback string.

        Returns:
            Dict with category, operation, and other parameters.
        """
        feedback_lower = feedback.lower()
        interpreted = {
            "category": None,
            "operation": None,
            "affected_decisions": [],
            "description": feedback,
            "confidence": 0.5,
        }

        # Pattern matching against known feedback types
        for pattern_key, pattern_info in self.INTERPRETATION_PATTERNS.items():
            # Check for exact word/phrase matches
            key_words = pattern_key.replace("_", " ").lower().split()
            if any(word in feedback_lower for word in key_words):
                interpreted["category"] = pattern_info["category"]
                interpreted["operation"] = pattern_info["operation"]
                interpreted["description"] = pattern_info["description"]
                interpreted["confidence"] = 0.8
                break

        # If no pattern matched, do a heuristic analysis
        if interpreted["category"] is None:
            interpreted = self._heuristic_interpretation(feedback_lower, interpreted)

        return interpreted

    def _heuristic_interpretation(self, feedback_lower: str, interpreted: Dict) -> Dict:
        """Heuristic fallback for feedback patterns not covered by explicit patterns."""
        # Check for emotional keywords
        emotional_keywords = ["emotional", "mood", "feeling", "feeling", "affect"]
        if any(kw in feedback_lower for kw in emotional_keywords):
            interpreted["category"] = "sound_design"
            interpreted["operation"] = "enhance_emotion"
            interpreted["description"] = "Enhance emotional content per feedback"
            interpreted["confidence"] = 0.55
            return interpreted

        # Check for pacing/ speed keywords
        pacing_keywords = ["slow", "fast", "pace", "speed", "rush", "drag"]
        if any(kw in feedback_lower for kw in pacing_keywords):
            interpreted["category"] = "narrative_pacing"
            interpreted["operation"] = "adjust_pacing"
            interpreted["description"] = "Adjust pacing per feedback"
            interpreted["confidence"] = 0.55
            return interpreted

        # Check for visual/color keywords
        color_keywords = ["colour", "color", "grade", "grade", "tone", "grade"]
        if any(kw in feedback_lower for kw in color_keywords):
            interpreted["category"] = "color_grade"
            interpreted["operation"] = "adjust_color"
            interpreted["description"] = "Adjust colour grading per feedback"
            interpreted["confidence"] = 0.55
            return interpreted

        # Check for shot/transition keywords
        shot_keywords = ["shot", "transition", "cut", "scene"]
        if any(kw in feedback_lower for kw in shot_keywords):
            interpreted["category"] = "shot_selection"
            interpreted["operation"] = "review_selection"
            interpreted["description"] = "Review shot selection per feedback"
            interpreted["confidence"] = 0.5
            return interpreted

        # Default: unknown feedback
        interpreted["confidence"] = 0.3
        return interpreted

    def identify_affected_decisions(self, feedback: str, plan: CreativePlan) -> List[str]:
        """Identify which creative decisions are affected by the feedback.

        Args:
            feedback: The natural-language feedback string.
            plan: The current creative plan.

        Returns:
            List of decision IDs that should be affected by this revision.
        """
        interpreted = self.interpret_feedback(feedback)
        category = interpreted["category"]
        operation = interpreted["operation"]

        if not category or not operation:
            return []

        decisions = []
        direction = getattr(plan, 'direction', None) if plan else None

        if direction and hasattr(direction, 'decisions'):
            for d in direction.decisions:
                should_affect = False

                if category == "shot_selection":
                    # Shot selection revisions affect shot-related decisions
                    if d.decision_type.value == "shot_selection":
                        should_affect = True
                    # Also affect key narrative moment decisions
                    if "Key Narrative Moment" in d.title:
                        should_affect = True

                elif category == "narrative_pacing":
                    # Pacing revisions affect narrative pacing decisions
                    if d.decision_type.value == "narrative_pacing":
                        should_affect = True

                elif category == "color_grade":
                    # Color grade revisions affect color grading decisions
                    if d.decision_type.value == "color_grade":
                        should_affect = True

                elif category == "sound_design":
                    # Sound design revisions affect sound decisions
                    if d.decision_type.value == "sound_design":
                        should_affect = True

                elif category == "transition_style":
                    # Transition revisions affect transition decisions
                    if d.decision_type.value == "transition_style":
                        should_affect = True

                if should_affect:
                    decisions.append(d.id)

        # If no specific decisions matched, return all decisions in the category
        if not decisions:
            all_decisions = [d.id for d in direction.decisions if d.decision_type.value == category]
            decisions = all_decisions if all_decisions else [d.id for d in direction.decisions]

        return decisions

    def apply_revision(self, feedback: str, plan: CreativePlan) -> Dict[str, any]:
        """Apply a creative revision to the plan based on feedback.

        Args:
            feedback: The natural-language feedback string.
            plan: The current creative plan to revise.

        Returns:
            Dict with revision results and updated plan state.
        """
        # Step 1: Interpret the feedback
        interpreted = self.interpret_feedback(feedback)
        category = interpreted["category"]
        operation = interpreted["operation"]

        if not category or not operation:
            return {
                "success": False,
                "error": "Could not interpret feedback: " + feedback,
                "revised_plan": plan,
            }

        # Step 2: Identify affected decisions
        affected_ids = self.identify_affected_decisions(feedback, plan)

        # Step 3: Record the revision
        revision_record = plan.add_revision(feedback, affected_ids)

        # Step 4: Create a deep copy of the direction for modification
        # (preserving unaffected decisions)
        from copy import deepcopy

        new_direction = deepcopy(getattr(plan, 'direction', None)) if plan and getattr(plan, 'direction', None) else None

        if new_direction and hasattr(new_direction, 'decisions'):
            # Step 5: Apply modifications to affected decisions
            modified = False
            for d in new_direction.decisions:
                if d.id in affected_ids:
                    modified = self._modify_decision(d, category, operation)
                    if modified:
                        d.justification = self._update_justification(d, feedback)

            # Step 6: Record changes summary
            if modified:
                revision_record.changes_summary = self._generate_changes_summary(
                    feedback, affected_ids, category, operation
                )

            revision_record.status = RevisionStatus.COMPLETED

        # Step 7: Return revised plan state
        result = {
            "success": modified if new_direction else False,
            "revision_id": revision_record.id,
            "feedback": feedback,
            "category": category,
            "operation": operation,
            "affected_count": len(affected_ids),
            "revised_plan": {
                "brief": getattr(plan, 'brief', None) if plan else None,
                "direction": new_direction,
            },
            "revision_record": revision_record,
        }

        return result

    def _modify_decision(self, decision: Any, category: str, operation: str) -> bool:
        """Modify a creative decision based on the revision operation.

        Args:
            decision: The decision to modify.
            category: The decision category.
            operation: The revision operation to perform.

        Returns:
            Whether the decision was modified.
        """
        modified = False

        if category == "shot_selection":
            if operation == "accelerate_pacing":
                # Make the opening more dramatic by adjusting confidence
                if decision.decision_type_priority == "MANDATORY":
                    decision.confidence = min(decision.confidence + 0.1, 1.0)
                    modified = True
            elif operation == "add_scenic_shots":
                # Add note about considering scenic footage
                if not hasattr(decision, 'alternatives') or "scenic footage" not in str(decision.alternatives):
                    if not decision.alternatives:
                        decision.alternatives = ["Consider scenic footage enhancement"]
                    else:
                        decision.alternatives.append("Consider scenic footage enhancement")
                    modified = True

        elif category == "narrative_pacing":
            if operation == "increase_drama":
                # Increase dramatic emphasis
                if decision.decision_type_priority == "RECOMMENDED":
                    decision.confidence = min(decision.confidence + 0.1, 1.0)
                    modified = True
            elif operation == "emotional_resolution":
                # Enhance emotional ending
                if "emotional" not in str(decision.title).lower():
                    decision.title = decision.title + " (emotional enhancement)"
                if "emotional" not in str(decision.justification).lower():
                    decision.justification = decision.justification + " Emotional impact enhanced per revision."
                modified = True
            elif operation == "adjust_pacing":
                # General pacing adjustment
                decision.confidence = round(decision.confidence, 1)
                modified = True

        elif category == "color_grade":
            if operation == "enhance_color":
                # Enhance color grading
                if not hasattr(decision, 'alternatives') or "color enhancement" not in str(decision.alternatives):
                    if not decision.alternatives:
                        decision.alternatives = ["Consider color enhancement"]
                    else:
                        decision.alternatives.append("Consider color enhancement")
                    modified = True

        elif category == "sound_design":
            if operation == "enhance_emotion":
                # Enhance emotional content
                if "emotional" not in str(decision.title).lower():
                    decision.title = decision.title + " (emotional enhancement)"
                if "emotional" not in str(decision.justification).lower():
                    decision.justification = decision.justification + " Emotional content enhanced per revision."
                modified = True

        return modified

    def _update_justification(self, decision: Any, feedback: str) -> str:
        """Update the justification for a decision based on feedback.

        Args:
            decision: The decision whose justification to update.
            feedback: The original feedback string.

        Returns:
            Updated justification text.
        """
        base = decision.justification or ""

        # Append feedback-based update
        update = " Revising per feedback: " + feedback

        if base and not base.endswith("."):
            return base + update
        elif base:
            return base + " " + update
        else:
            return update

    def _generate_changes_summary(self, feedback: str, affected_ids: List[str],
                                   category: str, operation: str) -> str:
        """Generate a human-readable summary of the changes made.

        Args:
            feedback: The original feedback string.
            affected_ids: List of decision IDs that were modified.
            category: The decision category that was revised.
            operation: The revision operation performed.

        Returns:
            Human-readable summary string.
        """
        summary_parts = []

        summary_parts.append("Feedback: " + feedback)
        summary_parts.append("Category: " + category)
        summary_parts.append("Operation: " + operation)
        summary_parts.append("Affected decisions: " + str(len(affected_ids)))

        if affected_ids:
            summary_parts.append("Decision IDs: " + ", ".join(affected_ids[:5]))
            if len(affected_ids) > 5:
                summary_parts.append("... (and " + str(len(affected_ids) - 5) + " more)")

        return " | ".join(summary_parts)

    def re_evaluate_plan(self, plan: CreativePlan) -> CreativeEvaluation:
        """Re-evaluate a revised creative plan using the creative quality evaluator.

        Args:
            plan: The revised creative plan.

        Returns:
            CreativeEvaluation with updated scores.
        """
        from creative_quality_evaluator import run_full_evaluation
        from visual_understanding_engine import VisualAnalysis

        direction = getattr(plan, 'direction', None)
        brief = getattr(plan, 'brief', None)

        if not direction:
            # Create a minimal evaluation
            from creative_quality_evaluator import CreativeEvaluation, EvaluationCategory, EvaluationScore
            return CreativeEvaluation(
                evaluation_id="rev_eval_" + __import__('uuid').uuid4().hex[:8],
                brief=brief,
                direction=direction,
                overall_score=0.0,
                overall_percentage="0.0%",
                scores={},
                recommendations=["No direction available for evaluation after revision"],
            )

        # Run full evaluation
        story_intelligence = getattr(plan, 'story_intelligence', None)
        if story_intelligence is None:
            from story_intelligence_engine import StoryIntelligence, NarrativeArc
            story_intelligence = StoryIntelligence(
                narrative_arc=getattr(direction, 'narrative_arc', NarrativeArc.LINEAR),
                brief_alignment=0.5,
            )

        eval_result = run_full_evaluation(brief, direction, story_intelligence,
                                          VisualAnalysis(description="revised plan analysis"))

        # Attach story intelligence if not already present
        if not hasattr(eval_result, 'story_intelligence') and story_intelligence:
            eval_result.story_intelligence = story_intelligence

        return eval_result

    def create_versioned_plan(self, brief: Any, direction: Any,
                              version: int = 1) -> CreativePlan:
        """Create a new versioned creative plan.

        Args:
            brief: The creative brief.
            direction: The initial cinematic direction.
            version: The version number.

        Returns:
            A new CreativePlan instance.
        """
        plan = CreativePlan(
            plan_id="plan_" + __import__('uuid').uuid4().hex[:8],
            version=version,
            brief=brief,
            direction=direction,
        )

        # Initialize with current state as version 1
        plan.add_revision(
            feedback="Initial plan creation",
            affected_decision_ids=[],
        )

        return plan


# Example usage
if __name__ == "__main__":
    import sys
    sys.path.insert(0, r'C:\davinci ai\_VideoProductionStudio\_StudioEngine\AI_Director')
    sys.path.insert(0, r'C:\davinci ai\_VideoProductionStudio\_StudioEngine\AI_Director\sprint13_output/PHASE4_CREATIVE_INTELLIGENCE')

    from cinematic_direction_engine import CinematicDirectionEngine, NarrativeArc
    from creative_brief_interpreter import interpret_creative_brief
    from shot_selection_intelligence import ShotSelection, ShotInfo, ShotQuality
    from story_intelligence_engine import StoryIntelligence, NarrativeArc
    from creative_revision_engine import CreativeRevisionEngine, CreativePlan

    async def main():
        # Create a base plan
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

        # Create a versioned plan
        engine2 = CinematicDirectionEngine(
            narrative_arc=NarrativeArc.HERO_JOURNEY,
            brief=brief,
        )

        direction2 = engine2.generate_directions(shot_selection, story_intelligence)

        plan = CreativePlan(
            plan_id="test_plan_001",
            brief=brief,
            direction=direction2,
        )

        print("=== Original Plan Created ===")
        print("Version: " + str(plan.version))
        print("Decisions: " + str(len(plan.direction.decisions)))

        # Apply a revision: "Make the opening more dramatic"
        print("\n=== Applying Revision: 'Make the opening more dramatic' ===")
        engine_rev = CreativeRevisionEngine()

        result = engine_rev.apply_revision(
            "Make the opening more dramatic.",
            plan,
        )

        if result["success"]:
            print("Revision applied successfully!")
            print("Revision ID: " + result["revision_id"])
            print("Affected decisions: " + str(result["affected_count"]))
            print("Category: " + result["category"])
            print("Operation: " + result["operation"])

            # Check the modified decision
            if result["revised_plan"]["direction"] and result["revised_plan"]["direction"].decisions:
                for d in result["revised_plan"]["direction"].decisions:
                    if "Opening" in d.title:
                        print("\nModified decision:")
                        print("  Title: " + d.title)
                        print("  Confidence: " + str(d.confidence))
                        print("  Justification: " + d.justification[-80:] + "...")
        else:
            print("Revision failed: " + result.get("error", "Unknown error"))

        # Apply another revision: "Use more scenic footage"
        print("\n=== Applying Revision: 'Use more scenic footage' ===")
        result2 = engine_rev.apply_revision(
            "Use more scenic footage.",
            plan,
        )

        if result2["success"]:
            print("Revision applied successfully!")
            print("Revision ID: " + result2["revision_id"])
            print("Affected decisions: " + str(result2["affected_count"]))
            print("Category: " + result2["category"])
            print("Operation: " + result2["operation"])

            # Check for alternatives containing scenic footage
            if result2["revised_plan"]["direction"] and result2["revised_plan"]["direction"].decisions:
                for d in result2["revised_plan"]["direction"].decisions:
                    if "Shot Type Diversity" in d.title or "Opening" in d.title:
                        print("\nDecision with alternatives:")
                        print("  Title: " + d.title)
                        print("  Alternatives: " + str(d.alternatives))

        # Re-evaluate the revised plan
        print("\n=== Re-evaluating Revised Plan ===")
        eval_result = engine_rev.re_evaluate_plan(plan)

        print("Overall Score: " + format(eval_result.overall_score, ".2f"))
        print("Overall Percentage: " + eval_result.compute_percentage())
        print("Recommendations:")
        for rec in eval_result.recommendations:
            print("  - " + rec)

        # Show revision history
        print("\n=== Revision History ===")
        for rev in plan.revisions:
            print("Revision " + rev.id + " (" + rev.status.value + "):")
            print("  Feedback: " + (rev.feedback[:60] + "...") if len(rev.feedback) > 60 else "  Feedback: " + rev.feedback)
            print("  Affected decisions: " + str(len(rev.affected_decisions)))
            print("  Changes: " + rev.changes_summary[:80] + "..." if rev.changes_summary else "  Changes: none")
            print()

        print("=== REVISION SYSTEM TEST COMPLETE ===")

    asyncio.run(main())