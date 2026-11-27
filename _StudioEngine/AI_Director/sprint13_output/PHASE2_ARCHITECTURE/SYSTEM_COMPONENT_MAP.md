# SPRINT 13 — PHASE 2: SYSTEM COMPONENT MAP

## Component Dependency Diagram

```text
┌─────────────────────────────────────────────────────────────────┐
│                        EXTERNAL SERVICES                        │
│  ┌─────────────────┐  ┌─────────────────────┐  ┌───────────────┐ │
│  │  DaVinci Resolve │  │    FFmpeg/FFprobe     │  │   ComfyUI     │ │
│  │  (Sprint 12:     │  │  (always available)   │  │ (when running)│ │
│   │   edition detect)│  │                       │  │               │ │
│  └───────┬─────────┘  └───────────┬─────────┘  └───────┬───────┘ │
│          │                       │                  │               │
│          ▼                       ▼                  ▼               │
│  ┌─────────────────────────────────────────────────────────┐    │
│  │         PRODUCTION COORDINATOR (new)                     │    │
│  │  │  │  │  │  │  │  │  │  │  │  │  │  │  │  │  │  │  │    │
│  │  │  │  │  │  │  │  │  │  │  │  │  │  │  │  │  │  │    │
│  │  └──▶│  │  │  │  │  │  │  │  │  │  │  │  │  │  │  │      │
│  │      │  │  │  │  │  │  │  │  │  │  │  │  │  │  │  │      │
│  │      ▼  │  │  │  │  │  │  │  │  │  │  │  │  │  │  │      │
│  │  ┌─────────────────────┐│┌─────────────────────┐││      │      │      │
│  │  │  CAPABILITY REGISTRY││  EDITION DETECTION  │││      │      │      │
│  │  │  (Sprint 12:        )││  (resolve_edition.py)│││      │      │      │
│  │  │  FREE/STUDIO/UNKNOWN││  evidence-based   │││      │      │      │
│  │  └───────┬─────────────┘│└─────────────────────┘││      │      │      │
│  │          │               │                 ││      │      │      │
│  ▼          ▼               ▼                 ▼▼      ▼      ▼      ▼
│ ┌─────────────────────────────────────────────────────────────────┐ │
│ │                    AI DIRECTOR INTELLIGENCE ENGINE           │ │
│ │  ┌─────────────────┐ ┌─────────────────┐ ┌─────────────────┐ │ │
│ │  │ Creative Brief  │ │ Asset Intelligence│ │ Story Intelligence│ │ │
│ │  │ Interpreter     │ │ Engine            │ │ Engine          │ │ │
│ │  │ (brief_interpreter.py)││(asset_intelligence.py)││(story_intelligence.py)│ │ │
│ │  └───────┬─────────┘ └───────┬───────────┘ └───────┬───────────┘ │ │
│ │          │                      │                     │       │ │
│ │          ▼                      ▼                     ▼       │ │
│ │  ┌─────────────────────────────────────────────────────────┐ │ │
│ │  │    CINEMATIC DIRECTION ENGINE (new)                    │ │ │
│ │  │ (cinematic_direction.py)                              │ │ │
│ │  └─────────────────────────────────────────────────────────┘ │ │
│ │       │               │               │               │       │ │
│ │  ▼               ▼               ▼               ▼       │ │ │
│ │ ┌─────────────────────┐ ┌─────────────────────┐ ┌─────────────────────┐ │ │
│ │ │ Visual Style Director│ │ Editing Intelligence │ │ Timeline Intelligence│ │ │
│ │ │ (visual_style.py)    │ │ (timeline_intelligence.py)│││ (timeline_intelligence.py)│ │ │
│ │ └─────────────────────┘ └─────────────────────┘ └─────────────────────┘ │ │ │
│ │       │               │               │               │       │ │ │
│ │  ▼               ▼               ▼               ▼       │ │ │
│ │ ┌─────────────────────┐ ┌─────────────────────┐ ┌─────────────────────┐ │ │ │
│ │ │ Effects Director    │ │ Creative Quality    │ │ Creative Revision   │ │ │ │
│ │ │ (effects_director.py)│ │ Evaluator           │ │ Manager             │ │ │ │
│ │ │ (new)               │ │ (creative_evaluator.py)││(creative_revision.py)│ │ │ │
│ │ └─────────────────────┘ └─────────────────────┘ └─────────────────────┘ │ │ │
│ └─────────────────────────────────────────────────────────────────┘ │
                                        │
                                        ▼
                          ┌─────────────────────────────┐
                          │   EXISTING DAG PIPELINE      │
                          │  (director_sprint11.py       │
                          │   executors + orchestrator) │
                          └─────────────────────────────┘
                                        │
                                        ▼
                          ┌─────────────────────────────┐
                          │   PREVIEW & APPROVAL        │
                          │   (existing workflow,       │
                          │    PRESERVED)               │
                          └─────────────────────────────┘
                                        │
                                        ▼
                          ┌─────────────────────────────┐
                          │   FINAL PRODUCTION          │
                          │   (existing DAG execution   │
                          │    + quality control)      │
                          └─────────────────────────────┘
```

---

## Component Integration Summary

| Component | New Module | Integrates With | Outputs To |
|---|---|---|---|
| **Creative Brief Interpreter** | `brief_interpreter.py` | User input → CreativeBrief | Asset Intelligence, Story Intelligence, Production Coordinator |
| **Asset Intelligence Engine** | `asset_intelligence.py` | FFprobe, FFmpeg, optional models | Brief Interpreter, Story Intelligence, Cinematic Direction, Production Plan |
| **Story Intelligence Engine** | `story_intelligence.py` | CreativeBrief, AssetCatalogue | Cinematic Direction, Production Plan |
| **Cinematic Direction Engine** | `cinematic_direction.py` | StoryStructure, AssetCatalogue, VisualStyle | Editing Intelligence, Production Plan |
| **Visual Style Director** | `visual_style.py` | ShotPlan, AssetCatalogue, Resolve edition/caps | Editing Intelligence, Effects Director, Production Plan |
| **Editing Intelligence Engine** | `timeline_intelligence.py` | ShotPlan, VisualStyle, SoundDesignPlan, TimelineConstraints | Production Plan, DAG Executors |
| **Effects Director** | `effects_director.py` | VisualStyle, AssetCatalogue, CapabilityRegistry | Editing Intelligence, Production Plan |
| **Sound Design Director** | `sound_design_director.py` | TimelinePlan, AssetCatalogue, CreativeBrief | Production Plan |
| **Creative Quality Evaluator** | `creative_evaluator.py` | ProductionPlan, original assets | Production Coordinator, User Review |
| **Creative Revision Manager** | `creative_revision.py` | User feedback, previous production plan, approval history | Production Coordinator, Preview & Approval |
| **Production Coordinator** | `production_coordinator.py` | All above + orchestrator + Resolve caps | All executor modules, DAG pipeline |

---

## Data Flow Summary

```text
USER CREATIVE BRIEF
        │
        ▼ (brief_interpreter.py)
CreativeBrief (structured, mandatory/optional identified)
        │
        ▼ (asset_intelligence.py - FFprobe/Audio/Scene/Frames)
AssetCatalogue (all media analyzed, references preserved)
        │
        ▼ (story_intelligence.py)
StoryStructure (segments with asset mappings, gaps identified)
        │
        ▼ (cinematic_direction.py)
CinematicDirection (shot plan, transition plan, style assignment)
        │
        ▼ (visual_style.py)
VisualStyle (colour grade specs, typography, mood per scene)
        │
        ▼ (effects_director.py)
EffectsPlan (capability-aware effect selections with fallbacks)
        │
        ▼ (sound_design_director.py)
SoundDesignPlan (music + ambience + fades + ducking plan)
        │
        ▼ (timeline_intelligence.py)
TimelinePlan (ordered segments, transitions, SOURCE_LIMITED notes)
        │
        ▼ (production_coordinator.py)
ProductionPlan (unified plan for orchestrator execution)
        │
        ▼ (existing DAG pipeline + preview/approval)
FINAL PRODUCTION (or revision cycle)
```

---

## Interface Contract Map

| From → To | Interface | Contract Type | Notes |
|---|---|---|---|
| User → Brief Interpreter | Text input | String | Natural language creative brief |
| Brief Interpreter → Asset Intelligence | Analysis request | AssetCatalogue | Include asset IDs, file paths (references only) |
| Brief Interpreter → Story Intelligence | Story brief + asset awareness | StoryStructure | Segment roles, desired durations |
| Asset Intelligence → Story Intelligence | Analyzed media | AssetCatalogue | asset_id keys, scene boundaries, quality |
| Story Intelligence → Cinematic Direction | Story + assets | CinematicDirection | style, shot assignments, transition plan |
| Cinematic Direction → Visual Style | Shot plan + style prefs | VisualStyle | Per-scene grade specs, mood reinforcement |
| Visual Style → Effects Director | Visual specs + edition caps | EffectsPlan | availability status, fallback docs |
| TimelinePlan → Effects Director | Timeline + visual style | EffectsPlan | per-segment effect specs |
| TimelinePlan → Sound Design Director | Timeline + brief | SoundDesignPlan | per-segment audio elements |
| All → Production Coordinator | All contracts + Resolve status | ProductionPlan | unified plan for orchestrator |
| Production Coordinator → DAG Executors | ProductionPlan | Stage execution commands | Existing executor signatures preserved |
| Creative Revision Manager → Production Coordinator | Feedback + previous plan | Revised ProductionPlan | Preserved decisions noted |
| Creative Evaluator → Production Coordinator | Evaluation results | CreativeEvaluation | Recommendations, segment focus |

---

## Dependency Order

1. **Foundation** (already established Sprints 1-12):
   - `resolve_edition.py` — Evidence-based edition detection
   - `resolve_capabilities.py` — Capability registry FREE/STUDIO/UNKNOWN
   - `production_orchestrator.py` — 14-stage DAG orchestrator
   - `director_sprint11.py` — UnifiedProductionDirector
   - `creative_planner.py` — Production profiles and plans

2. **Sprint 13 New Modules** (Phase 3-5 implementation order):
   - `brief_interpreter.py` — Creative Brief Interpreter (Phase 3)
   - `asset_intelligence.py` — Asset Intelligence Engine (Phase 3)
   - `story_intelligence.py` — Story Intelligence Engine (Phase 4)
   - `cinematic_direction.py` — Cinematic Direction Engine (Phase 4)
   - `visual_style.py` — Visual Style Director (Phase 4)
   - `timeline_intelligence.py` — Editing/Timeline Intelligence (Phase 5)
   - `effects_director.py` — Effects Director (Phase 5)
   - `sound_design_director.py` — Sound Design Director (Phase 5)
   - `creative_evaluator.py` — Creative Quality Evaluator (Phase 6)
   - `creative_revision.py` — Creative Revision Manager (Phase 7)
   - `production_coordinator.py` — Production Coordinator (Phase 7, orchestrator enhancement)

3. **Integration & Testing** (Phase 8-10):
   - All new modules integrated with existing pipeline
   - Regression tests run (Sprints 1-12)
   - Real media validation (Phase 9)
   - Acceptance review (Phase 10)

---

## Integration Preservation Checklist

- ✅ `ProductionOrchestrator.execute_plan()` signature unchanged
- ✅ `UnifiedProductionDirector.create_production()` signature unchanged
- ✅ `approve_stage()` and `reject_stage()` behavior unchanged
- ✅ `resume_production()` signature unchanged
- ✅ Mandatory approval checkpoint preserved between preview and final
- ✅ SOURCE_LIMITED duration reporting preserved
- ✅ Resolve edition detection (Sprint 12) integrated as capability check, not replaced
- ✅ Capability registry (Sprint 12) used for capability-aware decisions
- ✅ All new data contracts JSON-serializable for persistence
- ✅ No existing module rewritten without demonstrated need
- ✅ No duplicate production stages created