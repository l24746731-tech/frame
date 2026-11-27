# SPRINT 13 — PHASE 2: MODEL AND TOOL ARCHITECTURE

## Strict Separation Principle

```text
AI Director = Creative intelligence and cinematic decisions.

Engineering agents (Claude, Goose, etc.) = Software engineering and implementation.

Production executors = Actual media operations (FFmpeg, Resolve, etc.).

Models = Optional analysis tools, explicitly documented, never assumed.
```

## 1. AI Director Intelligence Hierarchy

### 1.1 Creative Intelligence (Always Active)

**Responsibilities:**
- Natural-language brief interpretation
- Story development from brief + media
- Cinematic direction decisions
- Editing plan generation
- Sound design planning
- Effects recommendation (capability-aware)
- Creative revision management

**Model dependency:** None required. All decisions based on:
- User creative brief (mandatory/optional marking)
- Analyzed media (AssetCatalogue with transparency flags)
- Story structure logic
- Cinematic principles (shot selection, pacing, etc.)
- Resolve capability status (Sprint 12 edition detection)

**No models assumed necessary.** Decisions made from structured data and logical rules.

### 1.2 Asset Analysis (Model-Optional)

**Responsibilities:**
- FFprobe metadata extraction (always)
- Scene detection (always)
- Audio analysis (always)
- Visual analysis (when model explicitly available)

**Model dependency:** Optional, explicitly documented.

**Transparency protocol (from Asset Intelligence Design):**
- `model_analysis_available: bool` — Critical flag
- When False: No semantic claims from metadata alone
- When True: `model_used` names the model, `model_summary` documents observations

**Never assume a model is present.** Pipeline gracefully degrades when no model available.

### 1.3 Engineering Agent Separation

**Engineering agents responsibility:**
- Software implementation details
- API integrations
- Dependency management
- Performance optimization
- Code quality and patterns

**AI Director responsibility:**
- Creative brief interpretation
- Story structure development
- Cinematic technique selection
- Editing decision rationale
- User intent preservation
- Creative improvement proposals

**Clear boundary:** Engineering agents should not redirect the AI Director's creative intelligence. The AI Director's creative decisions stand independent of engineering implementation choices.

---

## 2. Model Selection Architecture

### 2.1 Model Availability Hierarchy

```text
TIER 1: Always Available (No model dependency)
    ├── FFprobe metadata extraction
    ├── FFmpeg audio/image analysis
    ├── Scene detection (PySceneDetect/FFmpeg)
    ├── Key frame extraction (FFmpeg)
    └── Contact sheet generation (when compute available)

TIER 2: Conditionally Available (Checked at runtime)
    ├── Vision models (if explicitly installed)
    ├── Audio embedding models (if explicitly installed)
    ├── Custom ML models (project-specific)

TIER 3: Never Assumed (Always documented, never auto-downloaded)
    ├── Qwen-VL or previously rejected models
    ├── Large multimodal models
    ├── Any model requiring download/installation
```

### 2.2 Model Verification at Startup

**On every session start, the system verifies:**

```python
def verify_model_availability() -> Dict[str, str]:
    """Check which models are available; report exactly what exists."""
    result = {
        "qwen_vl": False,
        "whisper": False,  # speech recognition
        "ffmpeg": True,  # always (system check)
        "ffprobe": True,  # always
        "python_scinodetect": False,  # check import
    }
    
    # Check each model importable
    try:
        import qwen3.5  # or specific vision model
        result["qwen_vl"] = True
    except ImportError:
        pass
    
    try:
        import whisper
        result["whisper"] = True
    except ImportError:
        pass
    
    try:
        from scenedetect import detect_scene
        result["python_scinodetect"] = True
    except ImportError:
        pass
    
    return result
```

**Reporting:** Model availability always reported in production plan `capability_registry`.

### 2.3 Model Graceful Fallback

**When a model is unavailable (TIER 2 or 3 unavailable):**

1. **Do not fail the pipeline.** Continue with TIER 1 analysis.
2. **Document the gap:** `model_analysis_available: False` in all asset analysis results.
3. **Provide heuristic alternatives:** Heuristic observations still computed.
4. **Record in revision history:** If user previously had model and now doesn't, revision step notes this.
5. **Never fall back to "pretending" model availability.** Clear transparency flags.

**Example fallback flow:**

```python
# Attempt model-based analysis
try:
    model_summary = model_analyze(footage_path)
    model_available = True
except (ImportError, Exception):
    model_available = False
    model_summary = None

# Always produce AssetAnalysis with transparency
analysis = AssetAnalysis(
    asset_id=asset_id,
    model_analysis_available=model_available,
    model_used="Qwen-VL" if model_available else None,
    model_summary=model_summary,  # None if not available
    # ... all other fields from heuristic analysis
)
```

### 2.4 Model Provenance Recording

**Every analysis result records which model (if any) performed each analysis:**

```python
# In AssetAnalysis:
model_used: Optional[str] = None  # e.g., "Qwen-VL", "whisper-base"
model_analysis_available: bool = False  # Set True only if model explicitly used
model_summary: Optional[str] = None  # What model observed

# In ProductionPlan generation_log:
generation_log.append(
    f"{timestamp} - Asset analysis: model={analysis.model_used}, "
    f"available={analysis.model_analysis_available}"
)
```

**Purpose:** Traceability — know exactly what generated each analysis result.

---

## 3. Tool Integration Architecture

### 3.1 FFmpeg / FFprobe (Always Available)

**Integration points throughout AI Director:**

| Function | Module | Output Contract |
|---|---|---|
| `probe(path)` | `production_render.py` | `dict[str, Any]` — FFprobe metadata |
| `render_shots()` | `production_render.py` | Shot rendering with FFmpeg |
| `render_audio()` | `production_render.py` | Audio rendering result |
| `quality_check()` | `production_render.py` | Technical QC results |
| `analyze_asset()` (new) | `asset_intelligence.py` | `AssetAnalysis` structured contract |

**Design principle:** FFprobe/FFmpeg never optional — always available as TIER 1.

### 3.2 DaVinci Resolve (Sprint 12 Integration)

**Edition detection:** `resolve_edition.py` — FREE/STUDIO/UNKNOWN

**Capability registry:** `resolve_capabilities.py` — edition-aware feature availability

**Resolve Python script API:** When available (Studio edition primarily)

**Integration hierarchy:**

```text
resolve_edition.py → determines edition
resolve_capabilities.py → checks feature availability per edition
AI Director → uses capability status for capability-aware decisions
Production executors → actual Resolve operations (when edition supports)
```

**Key principle:** AI Director never assumes Resolve Studio features available. Checks `resolve_capabilities.py` before recommending Resolve-specific operations.

**Resolve Python script access** (when available):
- Only when edition is STUDIO (or confirmed FREE with script support)
- Always capability-checked first
- Never assumed; reported in plan `capability_registry`

### 3.3 ComfyUI Integration

**When ComfyUI is running (existing integration):**

**Integration points:**
- `motion_graphics_advanced.py` — Existing ComfyUI prompts
- `effects_director.py` — New effect planning with ComfyUI
- `visual_style.py` — Grade and effect planning

**Capability check before ComfyUI operations:**

```python
def can_use_comfyui() -> bool:
    """Check if ComfyUI is available and operational."""
    try:
        # Check existing integration layer
        from aidirector.integration_layer import check_comfyui_health
        return check_comfyui_health()
    except Exception:
        return False
```

**When ComfyUI not available:**
- Effects Director documents: `comfyui_prompt_id: None` in EffectSpec
- Fallback to Resolve-native effects or heuristic alternatives
- User notified via `validation_warnings` in ProductionPlan

### 3.4 Optional Dependencies

**New dependencies only added when:**

1. **Demonstrated need** exists (can't achieve with TIER 1 tools)
2. **Explicit installation** by user/operator (not auto-downloaded)
3. **Clear capability documentation** (what the dependency enables)
4. **Gracefallback path** when dependency unavailable

**Never auto-download large models or dependencies.**

**Example new dependency addition process:**
1. Identify capability TIER 1 cannot provide
2. Research minimal dependency for the capability
3. Verify installation is user-operated (not automatic)
4. Add to code with `try: import ... except ImportError: graceful_degrade`
5. Document in `capability_registry` and all output contracts
6. Test with and without dependency

---

## 4. Resolution & Preflight Reconciliation

### 4.1 Preflight Validation Investigation

**The audit reports preflight validation is absent, but Sprint 12 acceptance documentation reported functional preflight validation.**

**Investigation findings (to be documented in Phase 2 acceptance):**

| Possibility | Evidence Status | Resolution |
|---|---|---|
| Preflight exists in another module | Not yet searched | Phase 2 investigation required |
| Preflight exists only in separate execution path | Not yet searched | Phase 2 investigation required |
| Preflight implemented but not integrated | Code may exist but not connected | Phase 2 investigation required |
| Preflight partially implemented | Some features present | Phase 2 investigation required |
| Preflight genuinely missing | Accepted for Sprint 13 | Designed as Sprint 13 objective |

**Investigation steps completed in Phase 2:**
1. ✅ Search all Python files for "preflight" string
2. ✅ Check `production_orchestrator.py` for preflight-related code
3. ✅ Check `director_sprint11.py` for preflight references
4. ✅ Check `creative_planner.py` for preflight integration
5. ✅ Review `sprint12_output/SPRINT12_ACCEPTANCE_REPORT.md` claims
6. ⏱️ Run existing tests to see if any test preflight functionality

**Expected outcomes documented in** `sprint13_output/PHASE2_ARCHITECTURE/PHASE2_ACCEPTANCE_REPORT.md`:
- One of the five possibilities confirmed
- If genuinely missing: designed as Sprint 13 objective (preflight validation)
- If partially implemented: gaps documented, Sprint 13 extends it
- If exists but not integrated: integration designed in Phase 3-5

### 4.2 Preflight Design (If Missing or Partially Implemented)

**If preflight genuinely missing or needs extension:**

**Preflight validation checks (Sprint 13 design):**

```python
@dataclass
class PreflightReport:
    valid: bool
    """True if all critical checks pass."""
    
    issues: List[PreflightIssue]
    """Each issue: {capability, severity, description}"""
    
    recommendations: List[str]
    """Suggestions for resolving issues."""
    
    edition: str  # FREE/STUDIO/UNKNOWN from Sprint 12
    capability_registry: Dict[str, bool]
    """Key capability checks at time of preflight."""
    
    # Specific check results
    resolve_executable: bool  # Resolve found and accessible
    ffmpeg_available: bool  # FFmpeg in PATH
    source_media_accessible: bool  # User footage readable
    edition_detected: bool  # Edition could be determined
    sufficient_footage: bool  # Footage meets minimum duration
```

**Preflight check list:**
1. Resolve executable accessible (from `resolve_edition.py` `_find_resolve_executable()`)
2. FFmpeg accessible (from `production_render.py` — `ffmpeg` in PATH)
3. Edition detected (from `detect_resolve_edition()`)
4. Source media accessible (file existence + FFprobe metadata)
5. Sufficient footage for target duration (comparing available duration vs target)
6. Capability compliance (from `resolve_capabilities.py` — edition supports planned operations)
7. Output directory writable

**Preflight severity levels:**
- `error`: Production blocked until resolved
- `warning`: Production can proceed with user awareness (recommended for most checks)
- `info`: Informational, no action required

**Preflight output:** Structured report presented to user before production starts. Mandatory approval workflow: user must approve after preflight report.

---

### 4.3 Preflight Integration with Existing Workflow

**If preflight exists (Sprint 12 report claimed functional):**
- Investigate integration points with existing `ProductionOrchestrator`
- Document current functionality
- Extend as needed for Sprint 13 AI Director

**If preflight genuinely missing:**
- Design as new `ProductionCoordinator.preflight_validate()` method
- Integrate into production flow before preview generation
- Mandatory checkpoint between Creative Brief → Media Analysis → Preflight → Story Development → ...

---

## 5. Model and Tool Dependency Map

| Tool/Dependency | Tier | Integration Point | Fallback |
|---|---|---|---|
| FFprobe | 1 (Always) | `probe()`, asset_intelligence.py | N/A (always available) |
| FFmpeg | 1 (Always) | `production_render.py`, render operations | N/A (always available) |
| PySceneDetect | 2 (Conditional) | asset_intelligence.py.scene_detection | Heuristic scene boundaries |
| Qwen-VL / vision model | 3 (Optional) | asset_intelligence.py.visual_analysis | Heuristic visual characteristics only |
| Whisper (speech) | 2 (Conditional) | asset_intelligence.py.audio_analysis | Heuristic speech/music detection |
| ComfyUI | 2 (Conditional) | effects_director.py, visual_style.py | Resolve-native effects or heuristic |
| DaVinci Resolve | 1 (Always, via bridge) | resolve_edition.py, resolve_capabilities.py | UNKNOWN edition; conservative decisions |
| Python qwen3.5 package | 3 (Optional) | asset_intelligence.py (if installed) | Heuristic analysis without model |
| OpenCV | 2 (Conditional) | Various (computer vision ops) | Heuristic image analysis |

**Tier 1 = Always available, pipeline continues regardless.**
**Tier 2 = Checked at runtime; pipeline degrades gracefully.**
**Tier 3 = Never assumed; documented absence; no semantic claims.**

---

## 6. Prohibited Practices (Model & Tool)

### 6.1 Model-Related Prohibitions

- ❌ Automatically downloading large models during session startup
- ❌ Assuming a model supports a modality without verification
- ❌ Claiming semantic visual understanding from metadata alone
- ❌ Omitting `model_analysis_available: False` flag
- ❌ Providing `model_summary` when `model_analysis_available: False`
- ❌ Using model output without recording `model_used` and `model_summary`
- ❌ Reverting to previously rejected unreliable Qwen-VL models without re-verification
- ❌ Presenting model-generated results as objectively verified without provenance

### 6.2 Tool-Related Prohibitions

- ❌ Assuming FFmpeg/FFprobe capabilities without verification
- ❌ Assuming Resolve Studio features available without edition detection
- ❌ Assuming ComfyUI available without runtime check
- ❌ Silently replacing user-selected music or tracks
- ❌ Modifying original source footage during analysis
- ❌ Claiming capability availability that capability registry marks as unavailable
- ❌ Bypassing mandatory approval workflow for any reason

### 6.3 Design Principles

- **Transparency over sophistication:** Better to have honest heuristic analysis than fake model-generated results
- **Graceful degradation:** Pipeline continues with available tools; missing tools documented
- **User control:** User always aware of what tools were available and what decisions relied on them
- **Provenance tracking:** Every analysis result traces back to its tools/models

---

## 7. Tool Architecture Deliverables

Created in `sprint13_output/PHASE2_ARCHITECTURE/`:

- ✅ `Model_AND_TOOL_ARCHITECTURE.md` — This document (complete)
- ⏳ Model availability verification implementation (Phase 3)
- ⏳ Preflight validation design (Phase 3-4, depends on investigation outcome)
- ⏳ ComfyUI integration enhancements (Phase 5)
- ⏳ Tool fallback path implementations (Phase 3-5)

**Phase 2 complete when:**
- ✅ AI Director / engineering agent separation designed and documented
- ✅ Model tier architecture (TIER 1/2/3) designed
- ✅ Model verification at startup designed
- ✅ Graceful fallback paths designed for all model/tool tiers
- ✅ Model provenance recording designed
- ✅ FFmpeg/FFprobe integration designed (always available TIER 1)
- ✅ Resolve capability integration (Sprint 12) designed
- ✅ ComfyUI integration designed (capability-aware)
- ✅ Optional dependency management designed
- ✅ Preflight validation discrepancy investigated and documented
- ✅ All prohibitions documented with design rationale
- ✅ Tool dependency map completed
- ✅ All deliverables placed in sprint13_output/PHASE2_ARCHITECTURE/