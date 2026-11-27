# SPRINT 13 — PHASE 2: PRODUCTION INTEGRATION MAP

## Purpose

Design how the AI Director Intelligence Engine integrates with the existing FRAME Studio production pipeline (Sprints 1-12). This map ensures new subsystems extend without breaking established functionality.

---

## 1. Existing Pipeline Architecture (Sprints 1-12)

### 1.1 14-Stage DAG Pipeline

```text
Stage 1:  media_analysis_executor
Stage 2:  shot_selection_executor
Stage 3:  story_structure_executor
Stage 4:  timeline_compilation_executor
Stage 5:  cinematography_executor
Stage 6:  vfx_executor
Stage 7:  colour_executor
Stage 8:  motion_graphics_executor
Stage 9:  transitions_executor
Stage 10: sound_design_executor
Stage 11: rendering_executor
Stage 12: quality_control_executor
Stage 13: preview_executor
Stage 14: export_executor
```

**Each stage has:**
- Executor function (callable)
- Input artifacts (paths, metadata)
- Output artifacts (paths, generated media)
- Error handling
- Duration tracking
- Stage status (PENDING, RUNNING, COMPLETED, FAILED)

### 1.2 UnifiedProductionDirector

**Core methods (Sprint 11, preserved):**
- `create_production(brief, footage_paths, output_dir, plan_spec)` — Orchestrates end-to-end
- `_build_executors(plan_spec, available, footage_paths, output_dir, brief)` — Builds stage executors
- `resume_production(project_id, approve_export=False)` — Resumes after approval
- `approve_stage(project_id, stage_name)` — Mandatory approval checkpoint
- `reject_stage(project_id, stage_name)` — Produces FAILED status
- `get_status(project_id)` — Current project state

**Executor mapping (from _build_executors):**
Each executor maps to a pipeline stage:

| Stage | Executor Function | Purpose |
|---|---|---|
| 1 | `media_analysis_executor` | Analyze footage, generate metadata |
| 2 | `shot_selection_executor` | Select shots from available footage |
| 3 | `story_structure_executor` | Develop story from selected shots |
| 4 | `timeline_compilation_executor` | Build executable timeline (DAG) |
| 5 | `cinematography_executor` | Apply cinematic techniques |
| 6 | `vfx_executor` | Apply visual effects |
| 7 | `colour_executor` | Colour grading |
| 8 | `motion_graphics_executor` | Title animations, graphics |
| 9 | `transitions_executor` | Between-shot transitions |
| 10 | `sound_design_executor` | Audio mixing, music, effects |
| 11 | `rendering_executor` | FFmpeg-based final render |
| 12 | `quality_control_executor` | Technical + visual QC |
| 13 | `preview_executor` | Preview generation for review |
| 14 | `export_executor` | Final delivery export |

### 1.3 ProductionOrchestrator

**Key classes (Sprint 11, preserved):**
- `ProductionOrchestrator` — Manages project state, stages, approvals
- `ProductionPlan` — Plan structure (from creative_planner.py)
- `ProductionStage` — Individual stage state
- `StageStatus` — Enum: PENDING, RUNNING, COMPLETED, FAILED
- `approve_stage()` — Mandatory approval
- `reject_stage()` — User rejection
- `execute_plan()` — Execute all ready stages
- `get_status()` — Project status report

**SOURCE_LIMITED preservation:**
- `timeline_compilation_executor` reports `duration_status: "SOURCE_LIMITED"`
- Production plan includes `duration_note` with discrepancy
- User must explicitly approve via `approve_stage()` to proceed with reduced duration
- Pipeline never silently exports shorter video

### 1.4 CreativePlanner

**Profile-based plan generation:**
- `PRODUCTION_PROFILES` dict (7 profiles: cinematic_travel, documentary, vertical, commercial, music_video, personal_film, event_highlights)
- `ProductionPlanSpec` dataclass (profile, aspect_ratio, resolution, fps, target_duration, pacing, transitions, colour_look, music_style)
- `create_production_plan(profile)` → `ProductionPlanSpec`
- `get_available_profiles()` → List of profile names
- `get_profile_info(profile)` → Profile details

**Preserved unchanged** in Sprint 13.

---

## 2. AI Director Integration Points

### 2.1 Integration Layer: Production Coordinator

**New module:** `production_coordinator.py` — Bridges AI Director intelligence with existing orchestrator.

**Responsibilities:**
1. Receive ProductionPlan (all AI Director intelligence)
2. Convert to executor-compatible format
3. Dispatch to existing DAG pipeline executors
4. Preserve evidence trails across execution
5. Handle SOURCE_LIMITED reporting from Sprint 11
6. Coordinate mandatory approval checkpoints

**Interface with existing systems:**

```python
# ProductionCoordinator receives ProductionPlan and interfaces:
class ProductionCoordinator:
    def __init__(self, edition: str = "UNKNOWN"):
        self.edition = edition  # From resolve_edition.py
        self.orchestrator = ProductionOrchestrator()
        self.registry = get_capability_registry(edition)
    
    def plan_to_executors(self, production_plan: ProductionPlan) -> Dict[str, Any]:
        """Convert ProductionPlan to executor format for director_sprint11.py."""
        # 1. Convert timeline_plan → executor shot lists
        # 2. Map visual_style → colour executor parameters
        # 3. Map effects_plan → vfx executor parameters (capability-aware)
        # 4. Map sound_design_plan → sound executor parameters
        # 5. Preserve SOURCE_LIMITED reporting
        # 6. Return executor dict for _build_executors-style consumption
    
    def validate_capabilities(self, production_plan: ProductionPlan) -> List[str]:
        """Check planned operations against Resolve edition capabilities."""
        issues = []
        # Check each effect against resolve_capabilities.py
        # Check each cinematic technique against edition
        # Report warnings/errors
        return issues
```

### 2.2 Timeline Plan Compatibility

**AI Director generates `TimelinePlan` (List[TimelineSegment]), compatible with:**

```python
# Each TimelineSegment maps to executor expectations:
TimelineSegment fields that map to existing executors:
- source_asset: asset_id → media_analysis_executor input
- source_start, source_end: time → shot_selection_executor bounds
- timeline_start, duration: → timeline_compilation_executor placement
- editing_style: → cinematography_executor styling
- transition_in/out: → transitions_executor type
- duration_status: "FULL" | "SOURCE_LIMITED" → preserved from Sprint 11
- duration_note: → documented in plan for user awareness
```

**No executor signature changes.** All existing executors continue to receive same parameter format.

### 2.3 Production Plan Format

**ProductionPlan (new, integrates with existing):**

```python
# Unified plan that all existing modules can consume:
ProductionPlan fields that integrate:

| Field | Integrates With | Purpose |
|---|---|---|
| timeline_plan | director_sprint11.py executors | Executable timeline segments |
| effects_plan | vfx_engine.py / motion_graphics_advanced.py | Effect specifications (capability-aware) |
| sound_design_plan | sound_design.py | Audio plan (music never silently replaced) |
| cinematic_direction | director_sprint11.py cinematography_executor | Shot selection, style |
| asset_catalogue | All executors | Analyzed media references |
| resolve_edition | All capability checks | FREE/STUDIO/UNKNOWN from Sprint 12 |
| status | ProductionOrchestrator | "pending_approval", "approved", "revising" |
```

### 2.4 Approval Workflow Preservation

**Mandatory workflow unchanged:**

```text
Creative Brief
      |
      v
Creative Analysis (AI Director)
      |
      v
Asset Analysis (AI Director + asset_intelligence.py)
      |
      v
Story Development (AI Director + story_intelligence.py)
      |
      v
Cinematic Production Plan (AI Director + cinematic_direction.py)
      |
      v
Timeline and Effects Plan (AI Director + editing/Effects Intelligence)
      |
      v [PREFLIGHT - investigate if exists in Sprint 12]
      |
      v
Preview Generation (existing preview_executor)
      |
      v USER REVIEW (mandatory)
      |
      v EXPLICIT APPROVAL (approve_stage) — PRESERVED
      |
      v Final Production (existing DAG execution + quality control)
      |
      v Technical and Visual QC (existing qc_colour.py, qc_vfx.py)
      |
      v Final Delivery (existing export pipeline)
```

**Key preservation points:**
- ✅ `approve_stage()` must be called on correct production session
- ✅ Stale approvals invalidated when production plan modifies
- ✅ Export stage (`requires_approval=True`) cannot bypass without approval
- ✅ `reject_stage()` produces `FAILED` status with "Rejected by user"
- ✅ `resume_production(approve_export=False)` returns `{"status": "awaiting_approval"}`
- ✅ `resume_production(approve_export=True)` completes pipeline only after preview/QC

### 2.5 SOURCE_LIMITED Duration Integrity

**Preserved from Sprint 11, integrated throughout:**

```python
# SOURCE_LIMITED appears in:
# 1. TimelineSegment.duration_status = "SOURCE_LIMITED"
# 2. ProductionPlan.duration_status = "SOURCE_LIMITED"
# 3. ProductionPlan.duration_note = "description of discrepancy"
# 4. Preflight report (if exists) or AI Director-generated warning
# 5. User must approve via approve_stage() to proceed with reduced duration
# 6. Pipeline never silently exports shorter video

# AI Director role:
# - Identify when footage duration < target duration
# - Document the discrepancy in duration_note
# - Set duration_status: "SOURCE_LIMITED"
# - Include in creative_reason for transparency
# - Require explicit approval before proceeding
```

---

## 3. Integration Interfaces

### 3.1 ProductionCoordinator → DirectorSprint11

**`plan_to_executors()` output format matches `_build_executors()` expectations:**

```python
# Expected executor dict structure (simplified):
executors = {
    "media_analysis": {
        "footage_paths": [...],  # From production_plan.asset_catalogue
        "asset_catalogue": production_plan.asset_catalogue,  # Full analysis
        "resolve_edition": production_plan.resolve_edition,
    },
    "shot_selection": {
        "timeline_segments": production_plan.timeline_plan,  # List[TimelineSegment]
        "available_shots": [...],  # From asset catalogue
        "resolve_edition": production_plan.resolve_edition,
    },
    "story_structure": {
        "story_structure": production_plan.story_structure,  # StoryStructure
        "resolve_edition": production_plan.resolve_edition,
    },
    "timeline_compilation": {
        "timeline_segments": production_plan.timeline_plan,
        "resolve_edition": production_plan.resolve_edition,
        "source_limited": production_plan.duration_status == "SOURCE_LIMITED",
    },
    "cinematography": {
        "cinematic_direction": production_plan.cinematic_direction,
        "resolve_edition": production_plan.resolve_edition,
    },
    "sound_design": {
        "sound_design_plan": production_plan.sound_design_plan,
        "resolve_edition": production_plan.resolve_edition,
    },
    "quality_control": {
        "resolve_edition": production_plan.resolve_edition,
    },
}
```

**All existing executor functions receive same parameter types** they always have. No signature changes.

### 3.2 ProductionCoordinator → ProductionOrchestrator

**`execute_plan_with_plan(plan_id, production_plan)` — Enhanced orchestrator method:**

```python
# Enhanced method that accepts ProductionPlan instead of raw executors
def execute_plan_with_plan(self, project_id: str, production_plan: ProductionPlan) -> Dict[str, Any]:
    """Execute a full production plan through the orchestrator."""
    
    # 1. Validate capabilities against Resolve edition
    capability_issues = self.validate_plan_capabilities(production_plan)
    
    # 2. Convert plan to executor format
    executors = self.coordinator.plan_to_executors(production_plan)
    
    # 3. Check ready stages
    ready = self.get_ready_stages(project_id)
    
    # 4. Execute with evidence trail
    results = {}
    for stage in ready:
        executor = executors.get(stage.name.lower().replace(" ", "_"))
        if executor:
            result = self.execute_stage(project_id, stage.name, executor)
            results[stage.name] = result
            
            # Preserve SOURCE_LIMITED across stages
            if production_plan.duration_status == "SOURCE_LIMITED":
                # Ensure duration_note propagates
                pass
    
    # 5. Return execution results
    return {
        "project_id": project_id,
        "status": self.get_status(project_id),
        "execution_results": results,
        "capability_issues": capability_issues,
        "duration_status": production_plan.duration_status,
        "duration_note": production_plan.duration_note,
    }
```

### 3.3 Evidence Trail Integration

**Every stage execution preserves evidence:**

```python
# Evidence trail entries (existing pattern, preserved):
evidence_entry = {
    "stage": stage_name,
    "project_id": project_id,
    "start_timestamp": start_time,
    "end_timestamp": end_time,
    "duration": elapsed,
    "output_artifacts": [generated_paths],
    "errors": error_info_if_any,
    "warnings": warning_info_if_any,
    "execution_method": "AI_Director_enhanced"  # or "original" for pure Sprint 1-12
    "resolve_edition": edition_at_time_of_execution,
    "capability_status": capability_checks_at_execution,
}

# Added to existing orchestrator state (not breaking change)
# New evidence fields optional; existing code ignores unknown keys if using dict
```

---

## 4. Capability-Aware Integration

### 4.1 Resolve Edition Determines Capabilities

**Sprint 12 edition detection drives all capability-aware decisions:**

```python
# Edition affects what the AI Director can plan:

| Capability | FREE | STUDIO | UNKNOWN |
|---|---|---|---|
| fusion (node-based compositing) | Not available | Available | Not available (conservative) |
| fairlight (full audio tools) | Not available | Available | Not available |
| multi_user (collaborative) | Not available | Available | Not available |
| gpu_acceleration | Hardware-dependent | Hardware-dependent | Hardware-dependent (check nvidia-smi) |
| ComfyUI effects | May be available | May be available | May be available (check) |
| Resolve Python script API | Varies | Available (Studio) | Not available (typically) |
| Advanced colour grading | Basic | Full | Basic (conservative) |
| Audio post-production (Fairlight) | Limited | Full | Limited (conservative) |

# ALL AI Director decisions CHECK capability_registry before recommending.
# NEVER claim Studio capability from FREE edition assumption.
# UNKNOWN edition = conservative: only features confirmed available.
```

### 4.2 Capability Registry Integration

**ProductionPlan.capability_registry reflects current edition:**

```python
# Generated during plan creation:
capability_registry = {
    "fusion_available": edition == "STUDIO",
    "fairlight_available": edition == "STUDIO",
    "multi_user_available": edition == "STUDIO",
    "gpu_acceleration": has_gpu(),  # nvidia-smi check
    "comfyui_available": check_comfyui_health(),
    "resolve_python_api": edition in ("STUDIO", "FREE"),  # Varies by build
    "advanced_colour": edition in ("STUDIO",),  # Studio full grade
    "fairlight_full": edition == "STUDIO",  # Full Fairlight only Studio
}
```

**AI Director checks this before recommending:**
- "Would recommend film grain effect" → Always available (heuristic, not Resolve-specific)
- "Would recommend Fusion composite shot" → Check `capability_registry["fusion_available"]`
- "Would recommend Fairlight audio suite" → Check `capability_registry["fairlight_available"]`

### 4.3 Graceful Degradation

**When capability unavailable:**
1. **Document in effects_plan:** `EffectSpec.status = EffectStatus.UNAVAILABLE`
2. **Suggest alternative:** `EffectSpec.alternative` with heuristic equivalent
3. **User approval if material:** `EffectSpec.user_approval_required = True`
4. **Proceed without:** Pipeline continues with documented limitation
5. **Never silently apply unavailable capability.**

---

## 5. Revision Integration

### 5.1 CreativeRevisionManager → Existing Pipeline

**Targeted revisions integrate with existing approval workflow:**

```python
# When user feedback requires revision:
1. CreativeRevisionManager identifies affected segments
2. Regenerates only necessary creative decisions
3. Preserves unaffected approved decisions
4. Generates new preview (existing preview_executor)
5. Requests re-approval via approve_stage() (mandatory checkpoint)

# Revision does NOT rebuild entire project:
# - Preserved decisions keep their executor execution results
# - Only affected stages re-execute
# - Evidence trail records what changed and what preserved
```

### 5.2 Revision Version History

**Each revision step records:**

```python
RevisionStep fields:
- step_id: Unique identifier
- timestamp: ISO format
- feedback: User feedback text
- changes_made: What decisions changed
- preserved_decision_ids: What kept unchanged
- affected_segments: Which timeline segments impacted
- new_preview_requested: True → preview_executor called
- approval_required: True (mandatory for material changes)
- approval_granted: None/True/False
```

**Integration with ProductionOrchestrator:**
- Approval history updated when revision approval granted
- Project version advances through revision steps
- Unaffected earlier stages maintain their executed state

---

## 6. Integration Deliverables

Created in `sprint13_output/PHASE2_ARCHITECTURE/`:

- ✅ `PRODUCTION_INTEGRATION_MAP.md` — This document (complete)
- ⏳ `production_coordinator.py` implementation (Phase 3)
- ⏳ Integration tests with existing executors (Phase 8)
- ⏳ Preflight validation integration (Phase 4, depends on investigation)
- ⏳ SOURCE_LIMITED reporting preservation verification (Phase 8)
- ⏳ Approval workflow preservation verification (Phase 8)

**Phase 2 complete when:**
- ✅ Production Coordinator design documented with integration points
- ✅ Timeline plan compatibility with existing executors confirmed
- ✅ Production Plan format integrates with all existing modules
- ✅ Mandatory approval workflow preserved (all checkpoints)
- ✅ SOURCE_LIMITED duration integrity preserved (all stages)
- ✅ Capability-aware integration with Sprint 12 edition detection
- ✅ Revision integration with targeted regen + re-approval
- ✅ Evidence trail integration across new and existing modules
- ✅ All deliverables placed in sprint13_output/PHASE2_ARCHITECTURE/
- ✅ No breaking changes to existing executor signatures
- ✅ All Sprint 11 and Sprint 12 functionality preserved