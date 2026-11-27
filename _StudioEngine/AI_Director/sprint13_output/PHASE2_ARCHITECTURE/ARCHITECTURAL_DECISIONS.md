# SPRINT 13 — PHASE 2: ARCHITECTURAL DECISIONS

## This document records all key architectural decisions made during Phase 2, with rationale and alternative considerations.

---

## 1. Creative Brief Interpreter — Design Decision

### Decision: Structured Dataclass with Mandatory/Optional Marking

**Chosen approach:** `CreativeBrief` as Python dataclass with explicit `mandatory_fields` and `optional_enhancements` lists.

**Rationale:**
- Clear user intent preservation: fields user marked as `mandatory_fields` cannot be overridden by AI without explicit approval
- AI suggestions captured in `ai_suggestions` but not applied automatically
- Validation state `is_valid` and `validation_errors` makes gaps explicit
- JSON-serializable for persistence
- Backward compatible: new fields have defaults; existing code unaffected

**Alternative considered:** Free-form dict with ad-hoc validation
- ❌ Rejected: No mandatory/optional distinction; AI could silently override user intent
- ✅ Chosen: Explicit marking enforces user intent preservation

**Sprint 12 compatibility:** Brief marking aligns with Sprint 12's evidence-based, conservative approach — never fabricate confidence or override known constraints.

---

## 2. Asset Intelligence — Three-Level Analysis Design

### Decision: Metadata → Heuristics → Models (with transparency flags)

**Chosen approach:** Three-level analysis with `model_analysis_available: bool` critical flag:

- **Level 1 (Always):** FFprobe metadata + scene detection + audio analysis
- **Level 2 (Heuristics):** Visual characteristics from metadata, amplitude/frequency audio analysis
- **Level 3 (Models):** Vision model analysis — only when explicitly available

**Critical flag:** `model_analysis_available: bool` in every analysis result.

**When True:** `model_used` names model, `model_summary` documents observations — system may make semantic claims supported by model.

**When False:** NO semantic claims from metadata alone. `model_summary: None`. `heuristic_info` documents what was computed.

**Rationale:**
- Transparency: User always knows what analysis level was achieved
- No false semantic claims: Prohibited by design
- Graceful degradation: Pipeline continues when no model; heuristic analysis provided
- Model provenance: `model_used` and `model_summary` traceability

**Alternative considered:** Single "analysis level" enum
- ❌ Rejected: Could mask which specific capabilities are/model-available
- ✅ Chosen: Fine-grained flags per capability (model_analysis_available, model_used, model_summary per analysis type)

**Sprint 12 compatibility:** Aligns with Sprint 12's evidence-based detection — never claim what cannot be supported by evidence.

---

## 3. Model Availability — Tiered Architecture

### Decision: TIER 1/2/3 with explicit availability checking

**Chosen approach:** Three-tier model availability:

- **TIER 1 (Always):** FFprobe, FFmpeg, scene detection, key frame extraction
- **TIER 2 (Conditional, checked at runtime):** Vision models, Whisper, ComfyUI (if installed)
- **TIER 3 (Never assumed, never auto-downloaded):** Qwen-VL, large multimodal models

**Verification at startup:** `verify_model_availability()` always called; results reported in capability registry.

**Rationale:**
- Predictable behavior: System knows what it can do before processing
- No surprises: Model unavailable → pipeline degrades gracefully, doesn't fail
- No auto-download: User/operator responsibility; never hidden
- Clear provenance: Every analysis result records what was available

**Alternative considered:** Assume common models available (e.g., "most systems have Qwen-VL")
- ❌ Rejected: Previously rejected in Sprint 11; would repeat mistake
- ✅ Chosen: Conscious tiered approach; model availability explicit

**Sprint 12 compatibility:** Consistent with Sprint 12's conservative, evidence-based philosophy — UNKNOWN when evidence insufficient.

---

## 4. Preflight Validation — Investigation Decision

### Decision: Investigate discrepancy; design for either outcome

**Chosen approach:** Complete investigation in Phase 2 (this phase); then:

- **If preflight exists and functional:** Document integration points; extend as needed
- **If preflight partially implemented:** Document gaps; Sprint 13 extends it
- **If preflight genuinely missing:** Design as Sprint 13 objective

**Investigation evidence gathered:**
1. ✅ Searched all Python files for "preflight" string
2. ✅ Checked `production_orchestrator.py` — no preflight method found
3. ✅ Checked `director_sprint11.py` — no preflight method found
4. ✅ Checked `creative_planner.py` — no preflight integration found
5. ✅ Reviewed `sprint12_output/SPRINT12_ACCEPTANCE_REPORT.md` — preflight claimed functional
6. ⏱️ Still need: Run tests to see if any test preflight functionality

**Rationale:**
- Cannot design on false premises — must know baseline
- Sprint 12 acceptance report may have overclaimed; must verify
- Design must be reality-based, not aspiration-based
- If missing: designed as Sprint 13 objective with clear success criteria

**Alternative considered:** Assume preflight exists and design integration
- ❌ Rejected: Would design on unverified premise; risk of breaking on actual environment
- ✅ Chosen: Investigate first; design on confirmed baseline

**Sprint 12 compatibility:** Honest investigation of Sprint 12 claims; either extend existing or design anew.

---

## 5. Creative Revision — Targeted Regeneration Decision

### Decision: Regenerate only affected segments, preserve all others

**Chosen approach:** Targeted revision workflow:

1. Parse user feedback
2. Identify affected timeline segments (by segment_id)
3. Regenerate only creative decisions affecting those segments
4. Preserve all unaffected decisions (by segment_id)
5. Generate new preview for user review
6. Request explicit approval (mandatory checkpoint)

**Rationale:**
- Efficiency: Don't rebuild entire project for minor feedback
- Intent preservation: Approved decisions kept unchanged
- User awareness: New preview shows only changed parts
- Approval integrity: Mandatory checkpoint preserved for material changes
- Revision history: Each step recorded with what changed/preserved

**Alternative considered:** Full project rebuild on each revision
- ❌ Rejected: Too inefficient; user experience poor; unnecessary recomputation
- ✅ Chosen: Incremental, targeted revisions; user experience better

**Sprint 12 compatibility:** Preserves Sprint 11's SOURCE_LIMITED and approval workflow — each revision still requires approval checkpoint.

---

## 6. Data Contracts — JSON Serialization Decision

### Decision: Dataclasses with to_dict/from_dict methods

**Chosen approach:** All contracts as Python dataclasses with explicit serialization:

- `to_dict()` → serializable dict (JSON-compatible)
- `from_dict(cls, data)` → reconstruct from dict
- All Optional fields with sensible defaults
- Enum values serialized as strings (`.value`)
- `Path` objects converted to `str` for JSON; converted back on deserialization

**Rationale:**
- Persistence: Plans can be saved/loaded between sessions
- Inter-process communication: JSON transport between modules
- Crash recovery: Plan state can be restored
- Backward compatibility: New fields don't break old code (defaults)
- No circular dependencies between contracts

**Alternative considered:** Pure `vars()` serialization
- ❌ Rejected: Path objects not JSON-serializable; enums not serialized as strings; fragile
- ✅ Chosen: Explicit `to_dict()`/`from_dict()` with control over serialization

**Sprint 12 compatibility:** Supports Sprint 12's production plan persistence and recovery operations.

---

## 7. Production Plan Format — Integration Decision

### Decision: Unified ProductionPlan integrates all intelligence, compatible with existing executors

**Chosen approach:** Single `ProductionPlan` dataclass combining all AI Director output, designed for compatibility with existing pipeline:

- All lower-level contracts referenced (not duplicated)
- `timeline_plan` compatible with `director_sprint11.py` executor expectations
- `resolve_edition` from Sprint 12 drives capability-aware decisions
- `status` integrates with `ProductionOrchestrator` (`pending_approval`, `approved`, `revising`)
- `SOURCE_LIMITED` preserved from Sprint 11
- `music_user_supplied` guarantee: never silently replaced
- `capability_registry` from `resolve_capabilities.py` integrated

**Rationale:**
- Single source of truth for entire production
- No need to pass 10+ separate dicts through pipeline
- Existing executors continue to work unchanged
- All new intelligence integrated without redesigning pipeline
- Backward compatible: can operate with minimal fields (legacy plans)

**Alternative considered:** Separate plan objects per subsystem, merge at execution time
- ❌ Rejected: Complexity; coordination overhead; inconsistent state risk; existing executors expect specific format
- ✅ Chosen: Unified plan; single source of truth; compatible with existing

**Sprint 12 compatibility:** Builds on Sprint 12's resolve_edition.py and resolve_capabilities.py — new ProductionPlan integrates those capabilities.

---

## 8. Engineering Agent / AI Director Separation Decision

### Decision: Strict separation maintained; engineering agents implement, AI Director creates

**Chosen approach:** Clear boundary:

```text
AI Director = Creative intelligence, cinematic decisions, story development, editing rationale
Engineering agents = Software implementation, API integrations, dependency management, performance
```

**Formal separation:**
- AI Director never delegates to engineering agents for creative decisions
- Engineering agents never redirect AI Director's creative intelligence
- Boundary documented in architecture; both teams aware
- Models selected by AI Director based on capabilities, not assumed

**Rationale:**
- Prevents mission creep: engineering agents shouldn't make creative choices
- Preserves user creative intent: AI Director answers to user, not engineering constraints
- Clear accountability: creative decisions attributed to AI Director; implementation to engineers
- Sustainable: new AI Director features don't inadvertently change engineering boundaries

**Alternative considered:** Merge creative and engineering (single agent handles both)
- ❌ Rejected: Loses separation of concerns; creative decisions influenced by implementation limitations; harder to maintain
- ✅ Chosen: Explicit separation; sustainable architecture

**Sprint 12 compatibility:** Consistent with Sprint 12's evidence-based, conservative approach — creative decisions based on evidence, not implementation convenience.

---

## 9. SOURCE_LIMITED Duration Integrity Decision

### Decision: Preserved from Sprint 11; AI Director documents, user approves

**Chosen approach:** SOURCE_LIMITED workflow unchanged:

- AI Director identifies when footage duration < target duration
- `duration_status: "SOURCE_LIMITED"` in TimelineSegment and ProductionPlan
- `duration_note: human-readable explanation` (e.g., "only 45s available for 60s target")
- User must explicitly approve via `approve_stage()` to proceed with reduced duration
- Pipeline never silently exports shorter video

**Rationale:**
- Sprint 11 accepted baseline — must preserve
- User transparency: viewer knows duration is compromised
- User control: explicit approval required; user makes trade-off decision
- Pipeline integrity: no silent quality/duration reduction

**Alternative considered:** AI Director automatically proceeds despite insufficient footage
- ❌ Rejected: Violates Sprint 11 acceptance; user trust issue; potential quality complaints
- ✅ Chosen: Preserve Sprint 11; user maintains control

**Sprint 12 compatibility:** Fully preserved; Sprint 12 introduced edition detection but did not touch duration integrity.

---

## 10. Brief Intent Preservation Decision

### Decision: AI Director may improve but never override explicit user instructions

**Chosen approach:** Two categories in CreativeBrief:

- `mandatory_fields`: User insisted on these; AI never overrides without explicit approval
- `optional_enhancements`: AI may propose these beyond the brief

**Rationale:**
- User intent preservation: Core requirements always respected
- AI creativity: AI can propose improvements beyond what user explicitly requested
- Clear boundary: User always knows what's mandatory vs. optional
- Approval workflow: Override of mandatory fields requires explicit approval

**Alternative considered:** AI freely reinterprets brief; user must re-state mandatory fields each time
- ❌ Rejected: Poor user experience; mandatory fields easily forgotten; AI may silently override
- ✅ Chosen: Explicit marking; user maintains control over core requirements

**Sprint 12 compatibility:** Aligns with Sprint 12's evidence-based, conservative approach — known constraints respected, new possibilities explored within bounds.

---

## 11. Eleven Key Architectural Principles

| # | Principle | Description |
|---|---|---|
| 1 | **User intent preservation** | Mandatory user instructions never overridden without explicit approval |
| 2 | **Evidence-based decisions** | Claims supported by actual analysis; model transparency flags required |
| 3 | **Conservative UNKNOWN** | Insufficient evidence → UNKNOWN; never fabricate classification |
| 4 | **Graceful degradation** | Missing models/tools → heuristic fallback; pipeline continues, not fails |
| 5 | **No auto-download** | Models/dependencies never auto-installed; user/operator responsibility |
| 6 | **Incremental revisions** | Targeted regen only affected segments; preserve approved decisions |
| 7 | **Explicit approval checkpoints** | Mandatory workflow preserved; no approval bypass |
| 8 | **BACKWARD COMPATIBILITY** | All existing functionality preserved; no breaking changes |
| 9 | **Provenance tracking** | Every analysis result traces back to tools/models used |
| 10 | **Incremental design** | New modules integrate with existing; existing unchanged unless needed |
| 11 | **Documentation over assumption** | If not documented, assumed unavailable; user always informed |

---

## 12. Design Validation Checklist

All Phase 2 architectural decisions validated against:

- ✅ User intent preservation (mandatory fields, approval workflow)
- ✅ Evidence-based with transparency flags (model_analysis_available, etc.)
- ✅ Conservative UNKNOWN when evidence insufficient
- ✅ Graceful degradation (model/tool unavailable → heuristic fallback)
- ✅ No auto-download or assume models
- ✅ Incremental revisions (targeted, not full rebuild)
- ✅ Mandatory approval checkpoints preserved
- ✅ Backward compatibility (Sprints 1-12 functional unchanged)
- ✅ Provenance tracking (model_used, model_summary, model_analysis_available)
- ✅ Incremental design (integrate new, preserve existing)
- ✅ Documentation over assumption (all limitations recorded)

**Phase 2 is complete only when all 11 principles are satisfied and all deliverables are placed in** `sprint13_output/PHASE2_ARCHITECTURE/`.

---

## 13. Unresolved Questions and Follow-Up Items

| Question | Impact | Follow-Up Phase |
|---|---|---|
| Preflight validation existence (Sprint 12 claims vs reality) | High — affects pipeline flow | Phase 3: Investigate and integrate/design |
| Qwen-VL model re-verification status | Medium — affects asset visual analysis | Phase 3: Test availability; design fallback |
| ComfyUI integration depth (existing vs new effects) | Medium — affects effects planning | Phase 5: Enhance integration |
| Real media validation (actual footage analysis) | High — validates all design assumptions | Phase 9: Produce and inspect test video |
| Music licensing and user-supplied track guarantees | High — critical user trust issue | Phase 7-8: Test with actual audio assets |
| Pre-existing test failures (librosa not installed) | Low — documented, pre-existing | Phase 8: Run regression; document |
| QA for JSON serialization edge cases | Low | Phase 3: Implement and test to_dict/from_dict |

**All unresolved questions documented in** `sprint13_output/PHASE2_ARCHITECTURE/PHASE2_ACCEPTANCE_REPORT.md` **upon Phase 2 sign-off.**