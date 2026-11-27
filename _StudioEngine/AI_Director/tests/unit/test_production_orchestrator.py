"""Regression tests for approval, failure and review-gated production DAG execution."""
from aidirector.production_orchestrator import ProductionOrchestrator, ProductionStage, StageStatus


def _plan(orchestrator, suffix="one"):
    plan = orchestrator.create_plan(
        project_id=f"test-{suffix}", title="Test", objective="Test objective",
        target_duration=10, aspect_ratio="16:9", resolution=(1920, 1080), fps=30,
    )
    plan.stages = [
        ProductionStage("analysis", "Analyze"),
        ProductionStage("preview", "Preview", ["analysis"]),
        ProductionStage("export", "Export", ["preview"], requires_approval=True),
    ]
    return plan


def test_approval_is_a_gate_and_resume_executes_stage():
    orchestrator = ProductionOrchestrator()
    plan = _plan(orchestrator)
    calls = []
    executors = {
        "analysis": lambda stage: {"status": "completed", "outputs": {"manifest": "analysis.json"}},
        "preview": lambda stage: calls.append("preview") or {"status": "success"},
        "export": lambda stage: calls.append("export") or {"status": "success"},
    }
    first = orchestrator.execute_plan(plan.project_id, executors)
    assert first["status"] == "awaiting_approval"
    assert first["waiting_for_approval"] == ["export"]
    assert calls == ["preview"]
    assert orchestrator.get_stage(plan.project_id, "export").status == StageStatus.WAITING_FOR_APPROVAL
    assert orchestrator.approve_stage(plan.project_id, "export") is True
    second = orchestrator.execute_plan(plan.project_id, executors)
    assert second["status"] == "completed"
    assert calls == ["preview", "export"]


def test_missing_executor_is_not_reported_as_success():
    orchestrator = ProductionOrchestrator()
    plan = _plan(orchestrator, "missing")
    result = orchestrator.execute_plan(plan.project_id, {"analysis": lambda stage: {"status": "completed"}})
    assert result["status"] == "needs_review"
    assert orchestrator.get_stage(plan.project_id, "preview").status == StageStatus.NEEDS_REVIEW
    assert orchestrator.get_stage(plan.project_id, "export").status == StageStatus.BLOCKED
    assert result["succeeded"] == 1


def test_failed_stage_blocks_downstream_stages():
    orchestrator = ProductionOrchestrator()
    plan = _plan(orchestrator, "failure")
    result = orchestrator.execute_plan(plan.project_id, {"analysis": lambda stage: {"status": "failed", "error": "bad source"}})
    assert result["status"] == "failed"
    assert orchestrator.get_stage(plan.project_id, "analysis").status == StageStatus.FAILED
    assert orchestrator.get_stage(plan.project_id, "preview").status == StageStatus.BLOCKED
    assert orchestrator.get_stage(plan.project_id, "export").status == StageStatus.BLOCKED


def test_executor_returning_none_requires_review():
    orchestrator = ProductionOrchestrator()
    plan = _plan(orchestrator, "none")
    result = orchestrator.execute_plan(plan.project_id, {"analysis": lambda stage: None})
    assert result["status"] == "needs_review"
    assert orchestrator.get_stage(plan.project_id, "analysis").status == StageStatus.NEEDS_REVIEW



def test_explicit_not_required_stage_is_successful_optional_scope():
    orchestrator = ProductionOrchestrator()
    plan = _plan(orchestrator, "not-required")
    result = orchestrator.execute_plan(plan.project_id, {
        "analysis": lambda stage: {"status": "not_required", "message": "no audio was requested"},
    })
    assert result["status"] == "needs_review"
    # The upstream optional stage is successful; the next unregistered stage is not.
    assert orchestrator.get_stage(plan.project_id, "analysis").status == StageStatus.SUCCEEDED
    assert orchestrator.get_stage(plan.project_id, "preview").status == StageStatus.NEEDS_REVIEW
