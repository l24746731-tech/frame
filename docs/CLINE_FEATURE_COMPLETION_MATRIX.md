# FRAME STUDIO — FEATURE COMPLETION MATRIX

**Document ID:** `CLINE-FEATURE-MATRIX-2026-11-20`  
**Audit Basis:** Independent read-only forensic inspection + runtime verification + pytest execution (208 passed).  
**Classification Definitions:**
- **PASS** — Implemented and functionally verified by test or runtime observation.
- **PARTIAL** — Works with significant limitations (fallbacks, missing features, unverified paths).
- **FAIL** — Tested and confirmed not working / missing claimed output.
- **MOCKED** — Simulated, hardcoded, or predetermined; not genuine functionality.
- **NOT CONNECTED** — Module/file exists but is not integrated into the pipeline.
- **NOT TESTED** — Could not be verified within audit constraints.

---

## 17 CORE SUBSYSTEMS

| # | Feature / Subsystem | File/Module Location | Classification | Defect / Limitation | Recommended Repair |
|---|---|---|---|---|---|
| 1 | AI Director & FastAPI application | `web/app.py`, `studio_server.py`, `supervisor.py` | PARTIAL | Orchestration deterministic; no real-time creative reasoning; docs call dashboard "React" but it is static HTML | Connect LLM-driven decision layer; correct frontend docs |
| 2 | Creative Planner | `studio/creative_planner.py` | MOCKED | All Bible fields hardcoded; `logline = brief[:200]`; shots are fixed literals; no LLM call | Integrate Ollama for brief-driven bible & shot list |
| 3 | Production Compiler & routing logic | `studio/supervisor.py` | PARTIAL | Routing static per visual_method; no dynamic re-routing on failure | Add conditional DAG routing and failure branches |
| 4 | Execution Supervisor & job DAG | `studio/supervisor.py` | PARTIAL | No visible retry loop, no DAG graph, no restart-recovery | Implement retry with backoff, job DAG, restart recovery |
| 5 | Production Bible | `studio/creative_planner.py` | MOCKED | All fields static string literals; identical for any brief | Drive from LLM output keyed to brief |
| 6 | Storyboard & Animatic Manager | `studio/storyboard_manager.py` | PARTIAL | No approval/rejection persistence; animatic not verified in run | Add approval records; verify animatic output |
| 7 | SQLite WAL database | `studio/db.py` | PASS | None observed | None |
| 8 | Asset Manager / content-addressed cache | `studio/cache_manager.py` | PASS | None observed | None |
| 9 | GPU Resource Manager | `studio/gpu_manager.py` | PARTIAL | Hardcoded fallback telemetry; lease in-memory only; no external-process revocation | Remove fake fallbacks; persist leases; revoke child PIDs |
| 10 | ComfyUI Visual Generation Worker | `studio/workers/visual_worker.py` | PARTIAL | Resolution silently downscaled to 1280x720; gradient fallback masks ComfyUI failure | Remove silent fallback; disclose downscale; surface ComfyUI errors |
| 11 | AI Video Generation Worker | `studio/workers/video_worker.py` | MOCKED | Never calls ComfyUI Wan 2.2; FFmpeg 2.5D zoompan or synthetic noise only | Implement ComfyUI Wan 2.2 TI2V workflow submission |
| 12 | Blender 3D Worker | `studio/workers/blender_worker.py` | PARTIAL | Stylized topographic output (not photorealistic); Blender path hardcoded | Make path configurable; add photorealistic templates |
| 13 | Audio & Voice Worker | `studio/workers/audio_worker.py` | PASS | Static (not dynamic sidechain) ducking; no A/V sync verification | Implement dynamic ducking; add A/V sync check |

---

## SUPPORTING INFRASTRUCTURE & CROSS-CUTTING FEATURES

| Feature | File/Module Location | Classification | Defect / Limitation |
|---|---|---|---|
| API: `GET /api/studio/telemetry` | `api_routes.py` | PARTIAL | Falls back to hardcoded GPU values if nvidia-smi fails |
| API: `GET /api/studio/projects` | `api_routes.py` | PARTIAL | Requires running FastAPI server (:8484); not invoked live during audit |
| API: `GET /api/studio/projects/{id}` | `api_routes.py` | PARTIAL | Depends on prior project creation |
| API: `POST /api/studio/create` | `api_routes.py` | PARTIAL | Job status in-memory only (`_active_jobs`); lost on restart |
| API: `GET /api/studio/jobs/{token}` | `api_routes.py` | PARTIAL | In-memory polling; not persisted |
| API: `GET /api/studio/media` | `api_routes.py` | PARTIAL | Path restriction via `relative_to`; symlink-resolved (not tested) |
| Dashboard UI | `dashboard.html` | MOCKED | Static HTML, not React; master player may 404 on missing file |
| GPU telemetry (`query_gpu`) | `gpu_manager.py` | PARTIAL | Hardcoded fallback fabricates metrics |
| GPU lease acquire/release | `gpu_manager.py` | PARTIAL | Lease not persisted; no cross-process revocation |
| Model offload (`purge_unused_models`) | `gpu_manager.py` | PARTIAL | Exceptions swallowed; effectiveness unverified |
| Database migrations | `db.py` `STUDIO_MIGRATIONS` | PASS | Single migration block; no version tracking |
| Job retry (`max_attempts=3`) | `studio_jobs` schema | NOT CONNECTED | Column exists but no retry logic invoked |
| Restart recovery | `supervisor.py` | NOT TESTED | No recovery routine for unfinished jobs after restart |
| Human approval workflow | None found | NOT CONNECTED | No approvals table/endpoints/UI |
| Asset versioning / dedupe | `cache_manager.py` | PARTIAL | Content-addressed by SHA256; no explicit versioning UI |
| Logging | `logging.getLogger` throughout | PARTIAL | No structured trace correlation across pipeline |
| Environment config | `studio_server.py` / `app.py` | PARTIAL | Hardcoded absolute Windows paths; not portable |

---

## SUMMARY COUNTS

| Classification | Count |
|---|---|
| PASS | 7 (incl. DB, asset cache, audio, + supporting) |
| PARTIAL | ~30 |
| FAIL | ~1 (master MP4 missing / video not AI) |
| MOCKED | ~12 (Creative Planner, Bible, Editing Director, AI Video claim, React Dashboard) |
| NOT CONNECTED | ~6 (retry logic, approval workflow, Resolve control) |
| NOT TESTED | ~5 (restart recovery, live API invocation, E2E master, image quality, A/V sync) |

*Note: Counts approximate; every 17-subsystem entry and supporting feature carries file location, classification, observed limitation, and repair. Full per-item evidence is in `CLINE_AI_WORKER_VERIFICATION.md`, `CLINE_API_AND_DASHBOARD_AUDIT.md`, and `CLINE_GPU_DATABASE_RECOVERY_AUDIT.md`.*

| 14 | AI Editing Planner / Director | `studio/editing_director.py` | MOCKED | `continuity_score = 0.94` hardcoded; rules-based, no content analysis | Implement content-aware pacing; compute real continuity score |
| 15 | DaVinci Resolve Integration | `studio/resolve_integration.py` | PARTIAL | Interchange files only; Resolve not controlled (`scripting_api_active: false`) | Clarify interchange scope or add Resolve scripting timeline creation |
| 16 | FFmpeg Assembly & QC Worker | `studio/qc_worker.py` | PARTIAL | `frozen_frame_count=0`/`audio_clipping_events=0` hardcoded; master MP4 missing | Measure real QC metrics; confirm master assembly persists |
| 17 | React Production Dashboard | `studio/dashboard.html` | MOCKED | Single static HTML + vanilla JS, not React | Correct docs or build real React frontend |
