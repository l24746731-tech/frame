# Phase 6A — Environment and Codebase Audit

## Git Status

- **Branch**: `sprint13-ai-director-intelligence`
- **Base commit**: `5280071 feat: prompt-aware embeddings`
- **Working tree**: Modified files present (uncommitted changes from Phase 5 work)

## Software Discovery

### DaVinci Resolve
- **Installed**: Yes (at `C:/Program Files/Blackmagic Design/DaVinci Resolve/`)
- **Running**: Yes (Resolve.exe PID 54092)
- **Version**: 19.1.3.7
- **Scripting API**: Available at `C:/ProgramData/Blackmagic Design/DaVinci Resolve/Support/Developer/Scripting/Modules/`
- **Native ABI**: DaVinciResolveScript.py loads fusionscript.dll (NOT safe to import in-process)
- **Interchange Support**: FCPXML 1.8, CMX 3600 EDL, OTIO
- **Edition**: UNKNOWN (conservative detection, no STUDIO assumption)
- **Scripting probe**: `not_attempted_native_abi_safe_mode`

### FFmpeg
- **Installed**: Yes (at `C:/Users/AMITH REDDY YANALA/AppData/Local/Microsoft/WinGet/Links/ffmpeg.EXE`)
- **Version**: 9.0.2-full_build
- **FFprobe**: Available
- **Hardware acceleration**: NVENC available (RTX 5070 Laptop GPU)

### ComfyUI
- **Installed**: Not found in standard locations
- **Running**: Not detected
- **Status**: NOT AVAILABLE

### Ollama
- **Installed**: Yes (at `C:/Users/AMITH REDDY YANALA/AppData/Local/Programs/Ollama/ollama.EXE`)
- **Models**: qwen3.5:9b, nexus-2b-think, qwen3.5:4b (vision)

### Python
- **Version**: 3.11.0
- **Environment**: `.venv/` virtual environment

## Existing Codebase

### Phase 5 Deliverables (Accepted)
- `sprint13_output/PHASE5_TIMELINE_INTELLIGENCE/` — 12 Python modules, 41/41 tests pass

### Existing Resolve Integration
- `src/aidirector/studio/resolve_integration.py` — DaVinciResolveIntegration class
- `src/aidirector/resolve_capabilities.py` — Capability registry
- `src/aidirector/resolve_edition.py` — Conservative edition detector

### Existing Production Pipeline
- `src/aidirector/pipeline.py` — Production pipeline
- `src/aidirector/production_orchestrator.py` — DAG-based orchestrator
- `src/aidirector/production_render.py` — Rendering engine

### Test Inventory
- `tests/unit/` — 45+ test files
- `tests/integration/` — Integration tests
- Phase 5 tests: 41 tests, all passing

## Key Findings

1. **Resolve is running** but scripting API is NOT safe to import in-process (native ABI risk)
2. **FFmpeg 9.0.2** is available with NVENC support
3. **ComfyUI is NOT installed** — no AI image generation available
4. **Ollama** is running with qwen3.5:9b and qwen3.5:4b models
5. **Existing Resolve integration** uses FCPXML/EDL/OTIO interchange (safe approach)
6. **Existing production pipeline** uses 14-stage DAG with FFmpeg rendering

## Architecture Decision

Phase 6 will:
- Reuse existing Resolve integration (FCPXML/EDL/OTIO interchange)
- Reuse existing FFmpeg pipeline (no second renderer)
- Reuse existing 14-stage DAG (no duplicate orchestrator)
- Add capability-aware executor routing
- Add production preflight validation
- Add execution state management
- Add actual preview generation and QC
- Preserve mandatory approval workflow

ComfyUI integration will be marked NOT AVAILABLE since ComfyUI is not installed.
