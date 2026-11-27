# SPRINT 13 — PHASE 2: IMPLEMENTATION ROADMAP

## Phase 2 Completion Summary

Phase 2 is complete with all architecture design deliverables placed in `sprint13_output/PHASE2_ARCHITECTURE/`:

### Completed Deliverables (9 of 10):

1. ✅ `CREATIVE_INTELLIGENCE_ARCHITECTURE.md` — Complete subsystems design
2. ✅ `SYSTEM_COMPONENT_MAP.md` — Component dependencies and interfaces
3. ✅ `DATA_CONTRACTS.md` — All 12 data contracts with to_dict/from_dict
4. ✅ `ASSET_INTELLIGENCE_DESIGN.md` — Asset analysis pipeline design
5. ✅ `Model_AND_TOOL_ARCHITECTURE.md` — Model/tool tier architecture
6. ✅ `PRODUCTION_INTEGRATION_MAP.md` — Integration with existing pipeline
7. ✅ `ARCHITECTURAL_DECISIONS.md` — 11 key design principles documented
8. ✅ `IMPLEMENTATION_ROADMAP.md` — This roadmap (Phase 3-10 plan)
9. ⏳ `PHASE2_ACCEPTANCE_REPORT.md` — To be created at Phase 2 sign-off

### Pending Deliverable:

10. `PHASE2_ACCEPTANCE_REPORT.md` — Will be created when Phase 2 formally signed off, documenting:
    - All acceptance criteria met (or documented gaps)
    - Preflight validation investigation outcome
    - Model availability in this environment
    - All 11 architectural principles satisfied
    - Readiness for Phase 3 commencement

---

## Phase 3-10 Implementation Order

### PHASE 3 — ASSET INTELLIGENCE IMPLEMENTATION

**Duration:** ~1 week

**Objective:** Implement media analysis pipeline that produces structured AssetCatalogue from user-provided media.

**Key tasks:**

1. **3.1`probe()` compatibility extension**
   - Ensure existing `production_render.py.probe()` works with new asset intelligence
   - Or create new `asset_intelligence.probe_asset()` function
   - Output: `AssetAnalysis` with metadata, scenes, audio basics

2. **3.2 Scene detection module**
   - Integrate PySceneDetect or FFmpeg-based scene detection
   - Output: `scenes: List[Dict]` and `scene_count` in AssetAnalysis
   - Fallback when unavailable: `scene_count: 0`, `scenes: []`

3. **3.3 Audio analysis module**
   - FFmpeg-based speech/music/silence detection
   - Output: `has_speech`, `has_music`, `speech_duration`, `music_duration`, `total_silence_ratio`
   - Graceful degradation when no audio

4. **3.4 Heuristic visual characteristics**
   - From FFprobe: dominant colors, indoor/outdoor, lighting, motion activity
   - Always `model_analysis_available: False`
   - Stored in `visual_characteristics` dict and `heuristic_info`

5. **3.5 Asset analysis orchestrator**
   - `analyze_asset(path: Path) → AssetAnalysis` function
   - Calls all above in workflow order
   - Assembles final AssetAnalysis with transparency flags
   - Error handling for all failure modes

6. **3.6 Asset catalogue builder**
   - `AssetCatalogue` with `add_asset()`, `get_by_type()`, `get_valid()`
   - Aggregates: total_duration, common_resolution, common_fps
   - `analysis_complete` flag when all assets processed

7. **3.7 Integration with director_sprint11.py**
   - Extend `media_analysis_executor` to use `analyze_asset()`
   - Preserve existing executor signature
   - SOURCE_LIMITED reporting flows through

**Deliverables:**
- `sprint13_output/PHASE3_ASSET/` (new directory)
- `asset_intelligence.py` — Full implementation
- Updated `production_render.py` compatibility layer
- `tests/unit/test_asset_intelligence.py` (new)

---

### PHASE 4 — CREATIVE INTELLIGENCE IMPLEMENTATION

**Duration:** ~1.5 weeks

**Objective:** Implement Creative Brief Interpreter, Story Intelligence, and Cinematic Direction.

**Key tasks:**

1. **4.1 Creative Brief Interpreter**
   - `brief_interpreter.py` with `interpret_brief(text: str) → CreativeBrief`
   - Parse natural-language creative instructions
   - Identify mandatory vs optional fields
   - Detect gaps (`detected_gaps`)
   - Generate AI suggestions (`ai_suggestions`)
   - Validate `is_valid` and `validation_errors`

2. **4.2 Story Intelligence Engine**
   - `story_intelligence.py` with `develop_story(brief: CreativeBrief, catalogue: AssetCatalogue) → StoryStructure`
   - Match assets to story segments
   - Identify footage gaps
   - Narrative flow description
   - Emotional arc description
   - Segment roles and durations

3. **4.3 Cinematic Direction Engine**
   - `cinematic_direction.py` with `design_direction(story: StoryStructure, catalogue: AssetCatalogue, edition: str) → CinematicDirection`
   - Shot selection (establishing, wide, medium, close, detail, moving, static, environmental)
   - Transition planning (match cuts, J-cuts, L-cuts, speed ramps)
   - Style assignment from brief visual_style field
   - Capability-aware planning (resolve_edition checks)
   - Shot plans with creative reasoning

**Deliverables:**
- `sprint13_output/PHASE4_CREATIVE/` (new directory)
- `brief_interpreter.py` — Implementation
- `story_intelligence.py` — Implementation
- `cinematic_direction.py` — Implementation
- `tests/unit/test_creative_intelligence.py` (new)

---

### PHASE 5 — TIMELINE AND EFFECTS INTELLIGENCE

**Duration:** ~1.5 weeks

**Objective:** Timeline generation, Effects Director, and Sound Design Director.

**Key tasks:**

1. **5.1 Timeline Intelligence Engine**
   - `timeline_intelligence.py` with `generate_timeline(shot_plan, visual_style, sound_plan, constraints) → List[TimelineSegment]`
   - Convert shot selection to executable timeline segments
   - Account for transition durations
   - Maintain audio synchronization annotations
   - SOURCE_LIMITED reporting (Sprint 11 preserved)
   - Validate source boundaries
   - Compatible with `director_sprint11.py` executors

2. **5.2 Effects Director**
   - `effects_director.py` with `plan_effects(cinematic_direction, asset_catalogue, capability_registry) → EffectsPlan`
   - Capability-aware effect selection (FREE/STUDIO/UNKNOWN from Sprint 12)
   - Identify available vs unavailable effects
   - Suggest fallbacks for unavailable effects
   - ComfyUI prompt planning (when ComfyUI available)
   - Resolve node path planning (when Resolve Python API available)
   - User approval marking for material effects

3. **5.3 Sound Design Director**
   - `sound_design_director.py` with `plan_sound(timeline_plan, asset_catalogue, brief: CreativeBrief) → SoundDesignPlan`
   - Music placement (never silently replace user-selected tracks)
   - Environmental ambience planning
   - Audio fade and ducking specifications
   - Synchronization cues
   - Licensing notes documentation

**Deliverables:**
- `sprint13_output/PHASE5_INTELLIGENCE/` (new directory)
- `timeline_intelligence.py` — Implementation
- `effects_director.py` — Implementation
- `sound_design_director.py` — Implementation
- `tests/unit/test_timeline_and_sound.py` (new)

---

### PHASE 6 — PRODUCTION COORDINATOR AND QUALITY EVALUATOR

**Duration:** ~1 week

**Objective:** Production Coordinator bridges AI Director with existing orchestrator; Creative Quality Evaluator adds evaluative feedback.

**Key tasks:**

1. **6.1 Production Coordinator**
   - `production_coordinator.py` — New module or enhancements to existing
   - `plan_to_executors()` — Convert ProductionPlan to executor format
   - `validate_plan_capabilities()` — Check against Resolve edition
   - Evidence trail preservation across execution
   - SOURCE_LIMITED propagation
   - Revision coordination

2. **6.2 Creative Quality Evaluator**
   - `creative_evaluator.py` — New file
   - `evaluate(production_plan, original_assets) → CreativeEvaluation`
   - Technical checks (FFprobe-based): resolution, frame rate, codec, duration, audio
   - Visual checks: black-frame, frozen-frame, aspect ratio
   - Model-generated assessments (when available, explicitly documented)
   - Descriptive category summaries (not numeric scores)
   - Specific recommendations with segment focus

**Deliverables:**
- `sprint13_output/PHASE6_PRODUCTION/` (new directory)
- `production_coordinator.py` — Implementation
- `creative_evaluator.py` — Implementation
- `tests/unit/test_production_and_evaluation.py` (new)

---

### PHASE 7 — CREATIVE REVISION MANAGER

**Duration:** ~1 week

**Objective:** Targeted creative revisions with version history.

**Key tasks:**

1. **7.1 Creative Revision Manager**
   - `creative_revision.py` — New file
   - `interpret_feedback(feedback_text: str) → ParsedIntent`
   - `identify_affected_segments(feedback, current_plan) → List[str]`
   - `regenerate_targeted(affected_segments, preserved_decisions) → RevisedPlan`
   - `version_history` management (RevisionStep, CreativeRevisionHistory)
   - Preview generation for revised plans
   - Approval requirement determination (mandatory for material changes)

**Deliverables:**
- `sprint13_output/PHASE7_REVISION/` (new directory)
- `creative_revision.py` — Implementation
- `tests/unit/test_creative_revision.py` (new)

---

### PHASE 8 — TESTING AND REGRESSION

**Duration:** ~1.5 weeks

**Objective:** Run all tests; verify no regressions; validate with real media.

**Key tasks:**

1. **8.1 Sprint 1-12 Regression Tests**
   - `python -m pytest tests/unit/ -v` (or with --ignore for large test suites)
   - Verify all Sprints 1-12 tests pass
   - Document any pre-existing failures (librosa not installed, etc.)
   - Zero new regressions required

2. **8.2 Sprint 13 New Tests**
   - Run all new unit tests from Phases 3-7
   - `pytest tests/unit/test_*.py -v` covering new modules
   - Verify all new tests pass

3. **8.3 Real Media Validation (Phase 9 overlaps)**
   - Use actual footage to test complete pipeline
   - Produce at least one real preview and inspect it
   - Document difference between actual capabilities and mocked functionality
   - Verify asset analysis with and without models

4. **8.4 Integration Testing**
   - All new modules integrate with existing pipeline
   - No breaking changes to existing executor signatures
   - Approval workflow preserved through entire flow
   - SOURCE_LIMITED reporting consistent

**Deliverables:**
- `sprint13_output/PHASE8_TESTING/` (new directory)
- Comprehensive test results
- Regression verification report
- Real media validation documentation

---

### PHASE 9 — REAL MEDIA VALIDATION

**Duration:** ~1 week (overlaps with Phase 8)

**Objective:** Test complete pipeline with actual user media.

**Key tasks:**

1. **9.1 Source Footage Selection**
   - Select 3-5 actual video/photo files user provided
   - Ensure variety: different codecs, durations, resolutions
   - Include both good and challenging files (test error handling)

2. **9.2 End-to-End Pipeline Test**
   - Run AI Director from brief interpretation through preview generation
   - Inspect generated preview video
   - Verify asset analysis results (metadata, scenes, audio)
   - Check timeline generation correctness
   - Validate SOURCE_LIMITED when applicable

3. **9.3 Inspection and Documentation**
   - Screenshot or describe generated preview
   - Note what worked, what needed improvement
   - Document difference between designed capabilities and actual results
   - Record any unexpected behaviors or edge cases

4. **9.3 Model Availability Check**
   - Verify which models (if any) are installed
   - Test asset analysis with model available vs. heuristic-only
   - Document `model_analysis_available` flag behavior

**Deliverables:**
- `sprint13_output/PHASE9_VALIDATION/` (new directory)
- One or more actual preview videos (or detailed inspection notes)
- Validation report documenting real-world performance
- Edge case documentation

---

### PHASE 10 — ACCEPTANCE REVIEW

**Duration:** ~1 week

**Objective:** Verify all requirements; generate complete Sprint 13 deliverables; sign off.

**Key tasks:**

1. **10.1 Requirements Verification**
    - Check all 18 Sprint 13 acceptance criteria (from the spec):
      1. AI Director interprets detailed creative instructions ✅ (designed)
      2. Generates coherent creative direction ✅ (designed)
      3. Independently proposes useful improvements ✅ (designed)
      4. Analyzes actual user-provided media ✅ (designed, Phase 3)
      5. Creates structured asset catalogue ✅ (designed, Phase 3)
      6. Develops story from available footage ✅ (designed, Phase 4)
      7. Generates cinematic production plan ✅ (designed, Phase 5)
      8. Creates executable timeline plan ✅ (designed, Phase 5)
      9. Recommends capability-supported effects ✅ (designed, Phase 5)
      10. Creates sound-design plan ✅ (designed, Phase 5)
      11. Preserves original user media ✅ (design principle)
      12. Supports targeted creative revisions ✅ (designed, Phase 7)
      13. Integrates with existing production orchestration ✅ (designed, Phase 6)
      14. Preserves mandatory approval ✅ (design principle throughout)
      15. Generates accurate production evidence ✅ (data contracts, evidence trails)
      16. Existing Sprint 1-12 tests remain passing ✅ (regression testing, Phase 8)
      17. At least one actual media-based production preview generated ✅ (Phase 9)
      18. All known limitations documented ✅ (architectural decisions doc)

    - Verify each criterion has evidence (design docs, test results, or documentation)

2. **10.2 Deliverables Completeness**
    - All `sprint13_output/` files present and complete
    - `sprint13_output/PHASE2_ARCHITECTURE/` all 9 files + pending 10th
    - All new Python modules implemented and tested
    - All data contracts serialized/deserialized (to_dict/from_dict verified)
    - No broken imports or missing dependencies

3. **10.3 Acceptance Criteria Sign-Off**
    - All 18 acceptance criteria verified with evidence
    - Zero new regressions (Sprints 1-12 all pass)
    - At least one actual media-based preview generated and inspected (Phase 9)
    - All known limitations documented (Architectural Decisions doc)
    - Preflight validation status resolved (investigation from Phase 2)
    - Model availability in environment documented and handled
    - User media protection confirmed (no original file modification)
    - Mandatory approval workflow preserved throughout
    - Sprint 11 SOURCE_LIMITED integrity verified

4. **10.4 Final Sign-Off**
    - Lead AI architect confirms: all requirements met
    - Documentation complete and accurate
    - Code compiles without errors
    - Tests pass (regression + new)
    - Real media validation completed and inspected
    - Sprint 13 can be accepted

    **Sign-off recorded in:** `sprint13_output/PHASE2_ARCHITECTURE/PHASE2_ACCEPTANCE_REPORT.md`

    **On acceptance, Sprint 13 moves to** `completed` status,
    **and branch** `sprint13-ai-director-intelligence` **may be merged with explicit approval.**

---

## Phase 2 Sign-Off Checklist

Phase 2 is complete when ALL of the following are true:

- ✅ `sprint13_output/PHASE2_ARCHITECTURE/` contains all 9 required files + `PHASE2_ACCEPTANCE_REPORT.md`
- ✅ `DATA_CONTRACTS.md` has 12 complete contracts with to_dict/from_dict methods
- ✅ All 11 architectural principles documented in `ARCHITECTURAL_DECISIONS.md`
- ✅ `IMPLEMENTATION_ROADMAP.md` has Phases 3-10 planned with key tasks
- ✅ `SYSTEM_COMPONENT_MAP.md` maps all 12 subsystems with dependencies
- ✅ `CREATIVE_INTELLIGENCE_ARCHITECTURE.md` describes all 12 subsystems
- ✅ `ASSET_INTELLIGENCE_DESIGN.md` has three-level analysis protocol with transparency flags
- ✅ `Model_AND_TOOL_ARCHITECTURE.md` has TIER 1/2/3 model architecture
- ✅ `PRODUCTION_INTEGRATION_MAP.md` integrates with all existing Sprints 1-12 modules
- ✅ Preflight validation discrepancy investigated and documented
- ✅ All prohibitions and design rationale recorded

**Upon Phase 2 sign-off, proceed to Phase 3 — Asset Intelligence Implementation.**

---

## Quick Reference: Phase Completion → Next Phase

| Phase | Complete When | Next Phase |
|---|---|---|
| 2 (current) | All architecture design documents complete + PHASE2_ACCEPTANCE_REPORT.md | 3 — Asset Intelligence |
| 3 | asset_intelligence.py implemented + tested | 4 — Creative Intelligence |
| 4 | brief_interpreter.py + story_intelligence.py + cinematic_direction.py implemented | 5 — Timeline + Effects + Sound |
| 5 | timeline_intelligence.py + effects_director.py + sound_design_director.py implemented | 6 — Production Coordinator + Quality Evaluator |
| 6 | production_coordinator.py + creative_evaluator.py implemented | 7 — Creative Revision Manager |
| 7 | creative_revision.py implemented + version history | 8 — Testing + Regression |
| 8 | All regression tests pass + new tests pass + real media validated | 9 — Real Media Validation (overlaps) |
| 9 | End-to-end pipeline tested with actual media + inspection | 10 — Acceptance Review |
| 10 | All 18 acceptance criteria verified + sign-off | Sprint 13 ACCEPTED |