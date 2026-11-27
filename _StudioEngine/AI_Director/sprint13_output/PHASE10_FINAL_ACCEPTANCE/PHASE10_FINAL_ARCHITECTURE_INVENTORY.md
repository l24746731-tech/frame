# Phase 10K — Final Architecture Inventory

## Core Source Modules

### AI Director
- `src/aidirector/ai/providers/director.py` — Director provider
- `src/aidirector/ai/providers/vision.py` — Vision provider
- `src/aidirector/ai/providers/_http.py` — HTTP utilities

### Creative Intelligence (Phase 4)
- `src/aidirector/creative_planner.py` — Creative planning
- `src/aidirector/director_sprint9.py` — Sprint 9 director
- `src/aidirector/director_sprint10.py` — Sprint 10 director
- `src/aidirector/director_sprint11.py` — Sprint 11 director
- `src/aidirector/director_vfx.py` — VFX director
- `src/aidirector/director_colour.py` — Colour director
- `src/aidirector/director_cinematography.py` — Cinematography director
- `src/aidirector/director_image_animation.py` — Image animation director

### Asset Intelligence (Phase 3)
- `src/aidirector/media/intelligence.py` — Media intelligence
- `src/aidirector/media/shot_selection.py` — Shot selection
- `src/aidirector/perception/music.py` — Music analysis
- `src/aidirector/perception/music_features.py` — Music features

### Timeline Intelligence (Phase 5)
- `sprint13_output/PHASE5_TIMELINE_INTELLIGENCE/timeline_contracts.py`
- `sprint13_output/PHASE5_TIMELINE_INTELLIGENCE/plan_to_timeline.py`
- `sprint13_output/PHASE5_TIMELINE_INTELLIGENCE/shot_placement_engine.py`
- `sprint13_output/PHASE5_TIMELINE_INTELLIGENCE/transition_engine.py`
- `sprint13_output/PHASE5_TIMELINE_INTELLIGENCE/multitrack_engine.py`
- `sprint13_output/PHASE5_TIMELINE_INTELLIGENCE/titles_graphics_effects.py`
- `sprint13_output/PHASE5_TIMELINE_INTELLIGENCE/timeline_validator.py`
- `sprint13_output/PHASE5_TIMELINE_INTELLIGENCE/timeline_exporter.py`
- `sprint13_output/PHASE5_TIMELINE_INTELLIGENCE/timeline_engine.py`
- `sprint13_output/PHASE5_TIMELINE_INTELLIGENCE/timeline_revision.py`
- `sprint13_output/PHASE5_TIMELINE_INTELLIGENCE/production_handoff.py`

### Production (Phase 6)
- `src/aidirector/resolve_capabilities.py` — Capability registry
- `src/aidirector/resolve_edition.py` — Edition detector
- `src/aidirector/studio/resolve_integration.py` — Resolve integration
- `src/aidirector/production_orchestrator.py` — DAG orchestrator
- `src/aidirector/production_render.py` — Rendering engine
- `src/aidirector/pipeline.py` — Production pipeline

### Dashboard (Phase 7)
- `src/aidirector/studio/dashboard.html` — Autonomous Production OS
- `src/aidirector/web/static/index.html` — AI Director web interface
- `src/aidirector/web/app.py` — FastAPI app
- `src/aidirector/web/api/routes.py` — API routes

### ComfyUI
- `C:/davinci ai/_VideoProductionStudio/_StudioEngine/ComfyUI/` — ComfyUI 0.45.0

### Tests
- `tests/unit/` — 42 test files, 342 tests
- `tests/integration/` — 1 test file, 4 tests
- `sprint13_output/PHASE5_TIMELINE_INTELLIGENCE/test_timeline_engine.py` — 41 tests
- `sprint13_output/PHASE6_COMFYUI_COMPLETION/` — ComfyUI tests
- `sprint13_output/PHASE7_DASHBOARD_PREVIEW/` — Dashboard tests
- `sprint13_output/PHASE8_COMPREHENSIVE_TESTING/` — Integration tests
- `sprint13_output/PHASE9_REAL_PRODUCTION_VALIDATION/` — Production validation

### Configuration
- `pyproject.toml` — Project configuration
- `src/aidirector/web/` — Web application
- `.venv/` — Python virtual environment

### Output Directories
- `sprint9_output/` — Source footage (15 clips)
- `sprint10_output/` — Sprint 10 outputs
- `sprint11_output/` — Sprint 11 outputs
- `sprint12/` — Sprint 12 outputs
- `sprint12_output/` — Sprint 12 outputs
- `sprint13_output/` — Sprint 13 outputs (Phases 1-10)
