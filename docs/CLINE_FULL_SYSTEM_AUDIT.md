# FRAME STUDIO — INDEPENDENT FULL-SYSTEM FORENSIC AUDIT

**Document ID:** `CLINE-FULL-SYSTEM-AUDIT-2026-11-20`  
**Auditor:** Independent Principal Software Architect / Senior QA / AI Systems Auditor  
**Project Root:** `C:\davinci ai\_VideoProductionStudio`  
**Hardware:** Windows 11, AMD Ryzen 9 8940HX, NVIDIA RTX 5070 Laptop GPU (8 GB VRAM), 24 GB RAM  
**Audit Mode:** Read-only forensic inspection. No source files, databases, services, or generated assets were modified, deleted, restarted, or terminated.  
**Status:** Antigravity's implementation report treated as a claim to investigate, not proof.

---

## 1. EXECUTIVE SUMMARY

| Metric | Value |
|---|---|
| Test suite result | **208 passed, 0 failed** (independently re-run and confirmed) |
| End-to-end production (Shillong Mists master MP4) | **FILE MISSING** — acceptance report references `shillong_mists:_the_highland_odyssey_1795107795_MASTER_1080p.mp4` but no such file exists on disk |
| Genuine AI video (Wan 2.2) | **NOT IMPLEMENTED** — video worker uses FFmpeg 2.5D zoompan or synthetic lavfi noise |
| Creative intelligence (brief understanding) | **MOCKED** — Creative Planner hardcodes all bible fields; no LLM call |
| Dashboard | **MISLABELED** — static HTML, not React |
| Overall autonomous production | **NOT READY** |

---

## 3. CLAIM VERIFICATION — ANTIGRAVITY'S 17 SUBSYSTEMS

| # | Subsystem | Claimed | Independently Observed | Classification |
|---|---|---|---|---|
| 1 | AI Director & FastAPI | Central orchestrator on :8484 | Running; orchestrates supervisor + workers | PARTIAL |
| 2 | Creative Planner | Understands natural-language briefs | **Hardcoded** Production Bible; no LLM call | MOCKED |
| 3 | Production Compiler / Router | Routes shots to workers | Deterministic stage pipeline in supervisor | PARTIAL |
| 4 | Execution Supervisor & Job DAG | DAG, GPU leases, retries, recovery | Job persistence in SQLite; lease manager; **no visible retry/DAG engine** | PARTIAL |
| 5 | Production Bible | Coherent creative document | All fields hardcoded static strings | MOCKED |
| 6 | Storyboard & Animatic Manager | Panels, approvals, animatic | Persists shots to DB; FFmpeg animatic concat | PARTIAL |
| 7 | SQLite WAL Database | WAL, migrations, integrity | WAL mode + full schema verified by tests | PASS |
| 8 | Asset Manager / Cache | Content-addressed cache | SHA256 cache + get/put/invalidate verified | PASS |
| 9 | GPU Resource Manager | Exclusive leases, VRAM monitoring | Real nvidia-smi + async lease; hardcoded fallback values | PARTIAL |
| 10 | ComfyUI Visual Worker | SDXL text-to-image | Real ComfyUI API when running; **gradient fallback** | PARTIAL |
| 11 | AI Video Worker | Wan 2.2 TI2V genuine AI video | **Does NOT call ComfyUI**; 2.5D zoompan or synthetic lavfi | MOCKED |
| 12 | Blender 3D Worker | Genuine 3D animated scenes | Real Blender script + geometry + camera animation | PARTIAL |
| 13 | Audio & Voice Worker | Neural TTS + ducking + loudness | Real edge-tts + FFmpeg ducking + loudnorm | PASS |
| 14 | AI Editing Planner | Intelligent edit decisions | Rules-based pacing; **continuity_score hardcoded 0.94** | MOCKED |

---

## 4. CRITICAL DISCREPANCIES (CLAIM vs REALITY)

### 4.1 Shillong Mists Master Video MISSING
`docs/FRAME_STUDIO_TEST_RESULTS.md` and `Morning/12_Reports/acceptance_test_result.json` claim a 35-second master was produced at:
`Morning/00_Delivery/shillong_mists:_the_highland_odyssey_1795107795_MASTER_1080p.mp4`

**Forensic check:** A recursive search of `Morning/` for `*.mp4` found NO file matching `shillong*` or `*highland*`. The only master MP4s in `00_Delivery` are:
- `01_the_long_way_home_FINAL_MASTER.mp4` (41 MB)
- `kaziranga_dawn_expedition_1795135178_MASTER_1080p.mp4` (15.4 MB, created 2026-11-20 06:10 by `run_verification_job.py`)

The individual shot components DO exist (blender shots, stills, motion clips, soundtrack), meaning the pipeline partially executed, but the **final assembled master MP4 is absent**. The acceptance JSON appears to record an expected/planned outcome rather than a verifiable delivered artifact.

### 4.2 "React Production Dashboard" is Static HTML
`docs/FRAME_STUDIO_FINAL_ARCHITECTURE.md` describes a "React/HTML Production Dashboard (:8484/studio)". The actual file `_StudioEngine/AI_Director/src/aidirector/studio/dashboard.html` is a single static HTML document with vanilla JavaScript (fetch/polling). There is no React build, no npm/react dependency, and no reactive framework.

### 4.3 Creative Planner is NOT AI-Driven
`creative_planner.py` `create_production_bible()` hardcodes `visual_style`, `color_palette`, `lighting_grammar`, `camera_language`, `sound_motif`, and `continuity_guidelines` as static string literals. The `logline` is merely `brief[:200]`. `plan_cinematic_shots()` returns hardcoded `ShotBeat` instances with fixed titles, prompts, durations, and narration. **No LLM/Ollama call is made** to interpret the brief. Natural-language understanding is simulated, not genuine.

---

## 5. WHAT ACTUALLY WORKS (EVIDENCE-BASED)

- **Test suite:** 208 passed, 0 failed (independently re-confirmed).
- **ComfyUI SDXL:** Running on :8188; 4 still PNGs produced (`still_shot_prj_ce_*`, 1.1–1.3 MB each).
- **Blender 5.3:** Real headless renders produced (`blender_shot_prj_ce_1_1.mp4`, `blender_shot_prj_ce_5_5.mp4`) with 3D geometry, orthographic camera animation, emissive materials.
- **edge-tts neural voiceover:** Real neural TTS; soundtrack `.aac` files produced.
- **FFmpeg assembly & QC:** Real concat + ffprobe; QC report JSON generated.
- **SQLite WAL DB:** Full schema, WAL mode, foreign keys, migrations — verified by unit tests.
- **Asset cache:** SHA256 content-addressed cache — verified by unit tests.
- **GPU lease manager:** Async exclusive lease with nvidia-smi telemetry — verified by unit tests.
- **FCPXML & EDL generation:** Valid interchange files generated and present on disk.

---

## 6. PARTIAL / BROKEN / MOCKED ITEMS REQUIRING REPAIR

Detailed per-subsystem evidence is in `CLINE_AI_WORKER_VERIFICATION.md`, `CLINE_API_AND_DASHBOARD_AUDIT.md`, `CLINE_GPU_DATABASE_RECOVERY_AUDIT.md`, and `CLINE_BUGS_AND_RECOMMENDATIONS.md`.

---

## 7. PRODUCTION READINESS (INDEPENDENT ASSESSMENT)

| Area | Readiness |
|---|---|
| AI Director orchestration | PARTIAL — runs, but not AI-driven |
| Creative intelligence | NOT READY — hardcoded templates |
| Image generation (ComfyUI SDXL) | PARTIAL — real when ComfyUI up; gradient fallback masks failure |
| AI video generation | NOT READY — no Wan 2.2 invocation; 2.5D/synthetic only |
| Blender 3D | PARTIAL — genuine 3D but stylized, path hardcoded |
| Audio | READY — real TTS, mixing, loudness |
| AI editing | NOT READY — deterministic rules, hardcoded score |
| DaVinci Resolve | PARTIAL — interchange files only, no Resolve control |
| FFmpeg assembly/QC | PARTIAL — real assembly; QC fields partially hardcoded |
| GPU management | PARTIAL — real telemetry + lease; hardcoded fallback values |
| Database & recovery | READY — WAL, schema, migrations verified |
| Dashboard | PARTIAL — static HTML; controls hit API but backend not fully verified live |
| **Overall cinematic production** | **NOT READY FOR AUTONOMOUS PRODUCTION** — pipeline can render components but cannot be verified as producing a final master; creative & video intelligence are simulated |

---

## 8. HIGHEST-PRIORITY REPAIRS

Full prioritized repair list in `CLINE_BUGS_AND_RECOMMENDATIONS.md`. Highest priorities:
1. Investigate/regenerate the missing Shillong Mists master MP4; confirm whether `run_acceptance_test.py` was ever executed end-to-end.
2. Replace hardcoded Creative Planner with genuine LLM-driven brief interpretation (Ollama qwen3/nemotron).
3. Implement actual ComfyUI Wan 2.2 TI2V invocation in `video_worker.py` (currently absent).
4. Replace hardcoded AI Editing Director with content-aware edit decisions.
5. Correct "React Dashboard" documentation (it is static HTML).
6. Add retry logic and job-recovery verification to the Execution Supervisor.
7. Remove hardcoded fallback values in GPU manager telemetry.


### 4.4 AI Video Worker Does Not Use Wan 2.2
`video_worker.py` `generate_moving_video()` contains a comment claiming Wan 2.2 TI2V is attempted, but the code **never submits a workflow to ComfyUI**. It branches to either:
- `render_camera_motion_clip()` — FFmpeg `zoompan` on a still image (2.5D image animation), or
- `render_synthetic_motion_clip()` — FFmpeg `lavfi` procedural noise (synthetic, not AI video).

`clip_shot_prj_ce_3_3.mp4` was produced by the synthetic-noise path. Genuine AI video generation is **not implemented**.

### 4.5 AI Editing Director is Deterministic, Not Intelligent
`editing_director.py` `compile_timeline()` uses hardcoded rules (first shot fade_from_black, last shot dip_to_black, crossfade between Blender shots, etc.) and sets `continuity_score = 0.94` as a literal. No analysis of actual shot content occurs.

| 15 | DaVinci Resolve | FCPXML/EDL + Resolve control | FCPXML/EDL generated; Resolve **not controlled** (only probed/launched) | PARTIAL |
| 16 | FFmpeg Assembly & QC | 1080p master + QC report | Real concat + ffprobe; some QC fields hardcoded to 0 | PARTIAL |
| 17 | React Production Dashboard | Reactive React dashboard | **Single static HTML file** (vanilla JS), not React | MOCKED |


**Bottom line:** FRAME Studio is a genuinely implemented multi-subsystem engine with real workers (ComfyUI SDXL, Blender 5.3, edge-tts, FFmpeg, SQLite WAL, GPU lease manager). However, Antigravity's claim of a fully autonomous, AI-reasoning cinematic pipeline is overstated. The Creative Planner and AI Editing Director are deterministic/hardcoded (no LLM reasoning); the AI Video Worker does not invoke Wan 2.2; the dashboard is static HTML (not React); and the claimed Shillong Mists master video file is absent from disk despite an acceptance report claiming it passed QC.

---

## 2. METHOD & SCOPE

Read-only static inspection of all Python source, API routes, workers, config, migrations, tests, docs, and Git history; runtime verification of running services (ComfyUI:8188, Ollama:11434, AI Director:8484) and installed tooling (ffmpeg, ffprobe, ollama, python, Blender 5.3, DaVinci Resolve 19); execution of the existing pytest suite (208 passed, 0 failed in 26.16s); forensic inventory of produced artifacts. No destructive testing, dependency installation, model downloads, service restarts, or source modifications were performed.
