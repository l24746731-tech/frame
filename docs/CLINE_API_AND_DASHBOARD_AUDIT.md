# FRAME STUDIO — API AND DASHBOARD AUDIT

**Document ID:** `CLINE-API-DASHBOARD-AUDIT-2026-11-20`  
**Audit Basis:** Static inspection of API routes + dashboard HTML + live port checks (:8484 AI Director, :8188 ComfyUI, :11434 Ollama, :8777 studio_server not running). Read-only; no endpoints were invoked against a live production job.

---

## 1. API ENDPOINT INVENTORY

### AI Director FastAPI (`:8484`) — `web/app.py`
Mounts `.api.routes` (legacy review/edit UI, `/api`) and `.studio.api_routes` (`studio_router`, `/api/studio`). Serves `GET /studio` (dashboard HTML), `GET /` (legacy index), `GET /favicon.png`, `GET /api/docs` (OpenAPI).

### Studio REST API (`api_routes.py`) — prefix `/api/studio`

| Endpoint | Method | Function |
|---|---|---|
| `/api/studio/dashboard` | GET | Serve dashboard HTML |
| `/api/studio/media` | GET | Stream local media (restricted to `C:\davinci ai`) |
| `/api/studio/telemetry` | GET | GPU telemetry via `GPUResourceManager` |
| `/api/studio/projects` | GET | List studio projects from SQLite |
| `/api/studio/projects/{id}` | GET | Project detail (bible, shots, QC) |

---

## 2. INPUT VALIDATION & ERROR HANDLING

- `StudioProductionRequest` (pydantic): `project_name` (1–100), `brief` (min 5), `target_duration` (15–300), `genre`. Validated.
- `/api/studio/media`: resolves path and enforces `relative_to(C:\davinci ai)` — partial path-traversal mitigation. Returns 403 outside root, 404 if missing.
- `get_studio_project_details`: returns 404 if project missing.
- `start_autonomous_production`: exceptions caught in `_runner` and stored as job `status="failed"` with `error` string; HTTP 202 accepted immediately (job runs in background).
- No authentication on any endpoint. Local-only (`127.0.0.1`) binding assumed; no API keys, no rate limiting, no CSRF.

### Security assumptions
- Localhost-only exposure is the primary security control. No auth middleware observed.
- `studio_server.py` `stream_media` path check uses `Path.relative_to` — adequate but depends on `Path.resolve()` behavior with symlinks/junctions (not tested).
- Unrestricted `subprocess.Popen` for ComfyUI/Resolve launch (hardcoded commands). FFmpeg commands use list-form args (no shell injection) — good.


---

## 4. DASHBOARD AUDIT

**File:** `_StudioEngine/AI_Director/src/aidirector/studio/dashboard.html`

### Is it React?
**No.** It is a single static HTML file (~270 lines) with vanilla JavaScript and embedded CSS. The documentation's "React Production Dashboard" characterization is inaccurate.

### Visible controls and whether they trigger backend operations

| Control | Intended function | Actually triggers backend? |
|---|---|---|
| Project name / brief / duration / genre fields | Input for `/api/studio/create` | Yes — `fetch POST /api/studio/create` |
| Launch button | Start autonomous production | Yes — posts to API, starts polling |
| Job polling (2.5s interval) | Track phase/message | Yes — `GET /api/studio/jobs/{token}` |
| Master video player | Playback of `master_video_path` | Yes — `GET /api/studio/media?path=...` |
| QC badge / checks | Display QC report | Yes — from job result JSON |
| FCPXML / EDL download buttons | Download interchange files | Yes — `GET /api/studio/media?path=...` |
| Storyboard grid | Show shot thumbnails | Yes — renders shot media URLs |

### Button-vs-function verification
The dashboard controls **do** call the corresponding backend API endpoints (fetch). However:
- The master video player source points to `result.master_video_path`, which for the Shillong Mists job is a **missing file** — the player would show nothing/404.
- Shot media URLs point to `d.take_file` paths; those component files exist, so storyboard thumbnails should load.
- Telemetry cards in the header were not shown to fetch live data in the reviewed portion; telemetry is served by `studio_server.py` (`:8777`), not necessarily the :8484 dashboard.

---

## 5. API DOCUMENTATION ACCURACY

- OpenAPI docs at `/api/docs` auto-generated from FastAPI routes — accurate for defined endpoints.
- Docs (`FRAME_STUDIO_FINAL_ARCHITECTURE.md`) describe a "React/HTML Production Dashboard" and real-time telemetry streaming — partially inaccurate (static HTML; telemetry endpoint exists but live streaming not verified).

---

## 6. FINDINGS

| # | Finding | Severity | Classification |
|---|---|---|---|
| API-1 | No authentication/rate limiting on local API | Medium | Security gap |
| API-2 | Job status in-memory only; lost on restart | Medium | Reliability gap |
| API-3 | No cancel/timeout for long-running production jobs | Low | Usability gap |
| API-4 | "React Dashboard" is static HTML; documentation inaccurate | Low | Documentation gap |
| API-5 | Master video path may reference missing file (404 in player) | High | Defect (see E2E audit) |
| API-6 | `/api/studio/media` path restriction adequate but symlink-resolved | Low | Potential bypass |

---

## 3. RESPONSE SCHEMAS & TIMEOUTS

- `POST /api/studio/create` returns immediately with `job_token`; production runs as `asyncio.create_task`. No completion timeout surfaced to client; client polls `/jobs/{token}` every 2.5s (dashboard).
- Job status held **only in memory** (`_active_jobs` dict). Lost on server restart. No persistence of in-flight job state beyond SQLite job records (supervisor writes them, but `_active_jobs` is not reconciled on restart).
- Long-running production (acceptance test claimed 177s) has no client-side timeout or cancel endpoint.

| `/api/studio/create` | POST | Launch autonomous production (background task) |
| `/api/studio/jobs/{token}` | GET | Poll job status/result (in-memory `_active_jobs`) |

### Legacy API (`routes.py`) — prefix `/api`
Projects, music library, render jobs, preview, thumbnails, state, plans. Serves the legacy review/edit UI, not the autonomous studio. Covered by `test_web.py` in the 208-test suite.

### studio_server.py (`:8777`) — separate legacy dashboard server
Not running (port 8777 connection failed). Serves status, V3 package/report downloads, ComfyUI/Resolve launching. Not part of the AI Director on :8484.
