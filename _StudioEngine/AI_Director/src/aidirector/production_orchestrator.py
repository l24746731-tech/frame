"""Central production orchestrator for FRAME Studio.

Coordinates all specialist engines through a unified DAG-based workflow.
"""

from __future__ import annotations

import logging
import time
from dataclasses import dataclass, field
from enum import Enum
from typing import Any, Callable, Dict, List, Optional

log = logging.getLogger("production.orchestrator")


class StageStatus(Enum):
    PLANNING = "PLANNING"
    READY = "READY"
    QUEUED = "QUEUED"
    RUNNING = "RUNNING"
    WAITING_FOR_APPROVAL = "WAITING_FOR_APPROVAL"
    SUCCEEDED = "SUCCEEDED"
    FAILED = "FAILED"
    CANCELLED = "CANCELLED"
    NEEDS_REVIEW = "NEEDS_REVIEW"
    BLOCKED = "BLOCKED"


@dataclass
class ProductionStage:
    """A single stage in the production pipeline."""
    name: str
    description: str
    dependencies: List[str] = field(default_factory=list)
    executor: Optional[Callable] = None
    status: StageStatus = StageStatus.READY
    result: Optional[Any] = None
    error: Optional[str] = None
    start_time: Optional[float] = None
    end_time: Optional[float] = None
    progress: float = 0.0
    outputs: Dict[str, str] = field(default_factory=dict)
    requires_approval: bool = False
    checkpoint_path: Optional[str] = None


@dataclass
class ProductionPlan:
    """A complete production plan."""
    project_id: str
    title: str
    objective: str
    creative_style: str
    target_duration: float
    aspect_ratio: str
    resolution: Tuple[int, int]
    fps: int
    stages: List[ProductionStage] = field(default_factory=list)
    metadata: Dict[str, Any] = field(default_factory=dict)


class ProductionOrchestrator:
    """Central orchestrator for FRAME Studio production workflows."""

    def __init__(self):
        self._plans: Dict[str, ProductionPlan] = {}
        self._stage_results: Dict[str, Dict[str, Any]] = {}
        self._cancelled = False

    def create_plan(
        self,
        project_id: str,
        title: str,
        objective: str,
        creative_style: str = "cinematic",
        target_duration: float = 60.0,
        aspect_ratio: str = "16:9",
        resolution: Tuple[int, int] = (1920, 1080),
        fps: int = 30,
    ) -> ProductionPlan:
        """Create a new production plan with standard stages."""
        plan = ProductionPlan(
            project_id=project_id,
            title=title,
            objective=objective,
            creative_style=creative_style,
            target_duration=target_duration,
            aspect_ratio=aspect_ratio,
            resolution=resolution,
            fps=fps,
        )

        # Define standard production stages
        standard_stages = [
            ProductionStage("media_analysis", "Analyze media library", []),
            ProductionStage("shot_selection", "Select best shots", ["media_analysis"]),
            ProductionStage("story_structure", "Build story structure", ["shot_selection"]),
            ProductionStage("timeline_compilation", "Compile timeline", ["story_structure"]),
            ProductionStage("cinematography", "Apply cinematography", ["timeline_compilation"]),
            ProductionStage("vfx", "Apply VFX", ["timeline_compilation"], requires_approval=False),
            ProductionStage("colour_grading", "Apply colour grading", ["timeline_compilation"]),
            ProductionStage("motion_graphics", "Add motion graphics", ["timeline_compilation"]),
            ProductionStage("transitions", "Apply transitions", ["timeline_compilation"]),
            ProductionStage("sound_design", "Design audio", ["timeline_compilation"]),
            ProductionStage("rendering", "Render final video", ["cinematography", "vfx", "colour_grading", "motion_graphics", "transitions", "sound_design"]),
            ProductionStage("quality_control", "Quality control", ["rendering"]),
            ProductionStage("preview", "Generate preview", ["quality_control"]),
            ProductionStage("export", "Export final deliverable (approval required)", ["preview"], requires_approval=True),
        ]

        plan.stages = standard_stages
        self._plans[project_id] = plan
        log.info("Created production plan: %s (%s)", project_id, title)
        return plan

    def get_plan(self, project_id: str) -> Optional[ProductionPlan]:
        """Get a production plan by ID."""
        return self._plans.get(project_id)

    def get_stage(self, project_id: str, stage_name: str) -> Optional[ProductionStage]:
        """Get a stage from a plan."""
        plan = self._plans.get(project_id)
        if not plan:
            return None
        for stage in plan.stages:
            if stage.name == stage_name:
                return stage
        return None

    def get_ready_stages(self, project_id: str) -> List[ProductionStage]:
        """Get stages that are ready to execute (all dependencies satisfied)."""
        plan = self._plans.get(project_id)
        if not plan:
            return []

        ready = []
        for stage in plan.stages:
            if stage.status != StageStatus.READY:
                continue
            # Check if all dependencies are succeeded
            deps_satisfied = all(
                self.get_stage(project_id, dep) and
                self.get_stage(project_id, dep).status == StageStatus.SUCCEEDED
                for dep in stage.dependencies
            )
            if deps_satisfied or not stage.dependencies:
                ready.append(stage)

        return ready

    def execute_stage(self, project_id: str, stage_name: str, executor: Optional[Callable] = None) -> StageStatus:
        """Execute one ready stage; never treat a placeholder as completed."""
        stage = self.get_stage(project_id, stage_name)
        if not stage:
            return StageStatus.FAILED

        if stage.status not in (StageStatus.READY, StageStatus.FAILED):
            return stage.status

        # Approval is a gate, not a completed stage.  Resume execute_plan after approval.
        already_approved = isinstance(stage.result, dict) and stage.result.get("status") == "approved"
        if stage.requires_approval and not already_approved:
            stage.status = StageStatus.WAITING_FOR_APPROVAL
            stage.result = {"status": "awaiting_approval", "stage": stage.name}
            return stage.status

        if executor is None:
            stage.status = StageStatus.NEEDS_REVIEW
            stage.error = "No executor is registered for this stage; it was not marked complete."
            stage.end_time = time.time()
            return stage.status

        # Check if user already approved proceeding despite duration limitation
        already_approved_duration = isinstance(stage.result, dict) and stage.result.get("approved_with_duration_limitation")

        stage.status = StageStatus.RUNNING
        stage.start_time = time.time()
        stage.end_time = None
        stage.progress = 0.0
        stage.error = None
        try:
            result = executor(stage)
            stage.result = result
            result_status = result.get("status") if isinstance(result, dict) else None
            if result_status in ("failed", "error", "cancelled"):
                stage.status = StageStatus.FAILED
                stage.error = str(result.get("error") or result.get("message") or result_status)
            elif result_status == "not_required":
                stage.status = StageStatus.SUCCEEDED
                stage.progress = 1.0
                if isinstance(result, dict) and isinstance(result.get("outputs"), dict):
                    stage.outputs.update({str(k): str(v) for k, v in result["outputs"].items()})
            elif result_status in ("partial", "planned", "skipped", "available", "unavailable", "needs_review", "awaiting_approval"):
                stage.status = StageStatus.NEEDS_REVIEW
                stage.error = str(result.get("error") or result.get("message") or f"Executor returned non-final status: {result_status}")
            elif isinstance(result, dict) and result_status not in ("success", "completed"):
                stage.status = StageStatus.NEEDS_REVIEW
                stage.error = "Executor did not return an explicit success/completed status."
            elif result.get("duration_status") == "SOURCE_LIMITED":
                # Report the duration limitation explicitly but do not block the pipeline.
                # The limitation will be documented in the production plan and status report.
                # User can review and decide to proceed with reduced duration or provide more footage.
                stage.status = StageStatus.SUCCEEDED
                stage.progress = 1.0
                # Add duration limitation to the stage result for visibility
                if isinstance(stage.result, dict):
                    stage.result["duration_status"] = "SOURCE_LIMITED"
                    stage.result["duration_note"] = (
                        f"Source footage provides {result.get('actual_duration', 0):.1f}s "
                        f"but target duration is {result.get('target_duration', 60):.1f}s. "
                        f"Video exported at reduced duration."
                    )
                # Update outputs from executor
                if isinstance(result, dict) and isinstance(result.get("outputs"), dict):
                    stage.outputs.update({str(k): str(v) for k, v in result["outputs"].items()})
            elif result is None:
                stage.status = StageStatus.NEEDS_REVIEW
                stage.error = "Executor returned no result."
            else:
                stage.status = StageStatus.SUCCEEDED
                if isinstance(result, dict) and isinstance(result.get("outputs"), dict):
                    stage.outputs.update({str(k): str(v) for k, v in result["outputs"].items()})
                stage.progress = 1.0
            stage.end_time = time.time()
        except Exception as exc:
            stage.status = StageStatus.FAILED
            stage.error = f"{type(exc).__name__}: {exc}"
            stage.end_time = time.time()
            log.exception("Stage %s failed", stage_name)
        return stage.status

    def execute_plan(self, project_id: str, executors: Optional[Dict[str, Callable]] = None) -> Dict[str, Any]:
        """Execute ready DAG stages and stop cleanly at approval/review/failure gates."""
        executors = executors or {}
        plan = self._plans.get(project_id)
        if not plan:
            return {"status": "error", "error": "Plan not found"}
        self._cancelled = False

        while True:
            if self._cancelled:
                for stage in plan.stages:
                    if stage.status in (StageStatus.READY, StageStatus.QUEUED):
                        stage.status = StageStatus.CANCELLED
                break

            ready = self.get_ready_stages(project_id)
            if ready:
                for stage in ready:
                    if self._cancelled:
                        break
                    self.execute_stage(project_id, stage.name, executors.get(stage.name))
                continue

            waiting = [s.name for s in plan.stages if s.status == StageStatus.WAITING_FOR_APPROVAL]
            needs_review = [s.name for s in plan.stages if s.status == StageStatus.NEEDS_REVIEW]
            failed = [s.name for s in plan.stages if s.status == StageStatus.FAILED]

            if waiting or needs_review or failed:
                blockers = set(waiting + needs_review + failed + [s.name for s in plan.stages if s.status == StageStatus.BLOCKED])
                for stage in plan.stages:
                    if stage.status != StageStatus.READY:
                        continue
                    if any(self.get_stage(project_id, dep) and self.get_stage(project_id, dep).status != StageStatus.SUCCEEDED for dep in stage.dependencies):
                        stage.status = StageStatus.BLOCKED
                        stage.error = "Blocked by an upstream stage requiring approval, review or repair."
                break

            unfinished = [s for s in plan.stages if s.status not in (StageStatus.SUCCEEDED, StageStatus.CANCELLED, StageStatus.BLOCKED)]
            if unfinished:
                for stage in unfinished:
                    if stage.status == StageStatus.READY:
                        stage.status = StageStatus.BLOCKED
                        stage.error = "Stage dependencies could not be satisfied."
                break
            break

        counts = {status.value: sum(1 for s in plan.stages if s.status == status) for status in StageStatus}
        succeeded = counts[StageStatus.SUCCEEDED.value]
        failed_count = counts[StageStatus.FAILED.value]
        waiting = [s.name for s in plan.stages if s.status == StageStatus.WAITING_FOR_APPROVAL]
        review = [s.name for s in plan.stages if s.status == StageStatus.NEEDS_REVIEW]
        blocked = [s.name for s in plan.stages if s.status == StageStatus.BLOCKED]
        if self._cancelled:
            status = "cancelled"
        elif waiting:
            status = "awaiting_approval"
        elif review:
            status = "needs_review"
        elif failed_count:
            status = "failed" if succeeded == 0 else "partial"
        elif blocked:
            status = "blocked"
        elif succeeded == len(plan.stages):
            status = "completed"
        else:
            status = "partial"
        return {
            "status": status,
            "total_stages": len(plan.stages),
            "succeeded": succeeded,
            "failed": failed_count,
            "waiting_for_approval": waiting,
            "needs_review": review,
            "blocked": blocked,
            "cancelled": self._cancelled,
            "stage_counts": counts,
        }

    def cancel(self):
        """Cancel the current execution."""
        self._cancelled = True
        log.info("Production execution cancelled")

    def get_status(self, project_id: str) -> Dict[str, Any]:
        """Get the status of all stages in a plan."""
        plan = self._plans.get(project_id)
        if not plan:
            return {"error": "Plan not found"}

        return {
            "project_id": project_id,
            "title": plan.title,
            "stages": [
                {
                    "name": s.name,
                    "description": s.description,
                    "status": s.status.value,
                    "progress": s.progress,
                    "error": s.error,
                    "duration": (s.end_time - s.start_time) if s.start_time and s.end_time else None,
                    "outputs": s.outputs,
                }
                for s in plan.stages
            ],
        }

    def approve_stage(self, project_id: str, stage_name: str) -> bool:
        """Approve a stage that requires approval."""
        stage = self.get_stage(project_id, stage_name)
        if stage and stage.status == StageStatus.WAITING_FOR_APPROVAL:
            stage.status = StageStatus.READY
            stage.result = {"status": "approved", "approved_at": time.time()}
            stage.error = None
            return True
        if stage and stage.status == StageStatus.NEEDS_REVIEW:
            # Allow user to approve proceeding despite duration/source limitations.
            error_text = (stage.error or "").lower()
            if "source footage provides" in error_text and "target duration" in error_text:
                stage.status = StageStatus.READY
                stage.result = {"status": "approved", "approved_at": time.time(),
                                "approved_with_duration_limitation": True}
                stage.error = None
                return True
        return False

    def reject_stage(self, project_id: str, stage_name: str) -> bool:
        """Reject a stage that requires approval."""
        stage = self.get_stage(project_id, stage_name)
        if stage and stage.status == StageStatus.WAITING_FOR_APPROVAL:
            stage.status = StageStatus.FAILED
            stage.error = "Rejected by user"
            return True
        return False