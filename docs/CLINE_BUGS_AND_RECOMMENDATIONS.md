# FRAME STUDIO — BUGS AND RECOMMENDATIONS

**Document ID:** `CLINE-BUGS-RECOMMENDATIONS-2026-11-20`  
**Audit Basis:** Independent forensic inspection + runtime verification. Read-only; no repairs implemented.  
**Priority scale:** P0 = blocks production / corrupts trust; P1 = major functional gap; P2 = quality/reliability; P3 = documentation/hygiene.

---

## P0 — CRITICAL (blocks trust in production output)

### BUG-1: Shillong Mists master MP4 missing
**Location:** `Morning/00_Delivery/` (expected `shillong_mists:_the_highland_odyssey_1795107795_MASTER_1080p.mp4`); claim in `Morning/12_Reports/acceptance_test_result.json`  
**Defect:** Acceptance report claims a 35s master passed QC, but no such file exists on disk. Component shots exist but final assembly output is absent.  
**Impact:** Cannot verify end-to-end production; acceptance claim unsupported.  
**Recommended repair:** Re-run `run_acceptance_test.py` end-to-end and confirm the master MP4 is produced and persists; or correct the acceptance report to reflect actual artifacts. Investigate `qc_worker.assemble_final_video()` execution path.

### BUG-2: AI Video Worker misrepresents 2.5D/synthetic as Wan 2.2 AI video
**Location:** `src/aidirector/studio/workers/video_worker.py` `generate_moving_video()`  
**Defect:** No ComfyUI Wan 2.2 workflow submission exists. Code branches to FFmpeg `zoompan` (2.5D image animation) or `lavfi` synthetic noise. Shot 3 is synthetic noise.  
**Impact:** Claimed "AI-generated moving video" is not AI video.  
**Recommended repair:** Implement ComfyUI Wan 2.2 TI2V workflow submission; remove/label the 2.5D/synthetic fallback; verify real temporal motion output.

---

## P1 — MAJOR FUNCTIONAL GAPS

### BUG-4: Creative Planner is not AI-driven (no brief understanding)
**Location:** `src/aidirector/studio/creative_planner.py`  
**Defect:** `create_production_bible()` hardcodes all Bible fields; `logline = brief[:200]`; `plan_cinematic_shots()` returns hardcoded `ShotBeat` literals. No Ollama/LLM call.  
**Impact:** Natural-language brief is not genuinely interpreted; every project gets the same bible/shots.  
**Recommended repair:** Integrate Ollama (`qwen3.5:4b` / `nemotron-3-nano:4b`) to derive bible and shot list from the brief; validate LLM JSON output.

### BUG-5: AI Editing Director is deterministic, not intelligent
**Location:** `src/aidirector/studio/editing_director.py`  
**Defect:** `continuity_score = 0.94` hardcoded literal; transitions/pacing from fixed rules; no content analysis.  
**Impact:** Edit decisions are not content-aware; continuity claim is fabricated.  
**Recommended repair:** Implement content-aware pacing and continuity scoring; compute score from actual shot attributes.

### BUG-6: Visual worker procedural-gradient fallback masks ComfyUI failure
**Location:** `src/aidirector/studio/workers/visual_worker.py` `_generate_cinematic_fallback()`  
**Defect:** When ComfyUI is unavailable/slow, a Pillow gradient image is silently returned as if AI-generated.  
**Impact:** Failed AI generations reported as successes; no signal to operator.  
**Recommended repair:** Remove silent fallback; raise/return error when ComfyUI unavailable; optionally mark output as "fallback".

### BUG-7: DaVinci Resolve not actually controlled
**Location:** `src/aidirector/studio/resolve_integration.py`  
**Defect:** Only generates FCPXML/EDL interchange files and probes/launches Resolve. No timeline creation or media import in Resolve. `scripting_api_active: false` at acceptance.  
**Impact:** "Direct Resolve automation" claim unsupported.  
**Recommended repair:** Document interchange-only scope, or implement Resolve scripting-driven timeline creation when Resolve is running.

### BUG-8: Dashboard mislabeled as React
**Location:** `src/aidirector/studio/dashboard.html`; docs  
**Defect:** Single static HTML + vanilla JS, not React.  

---

## P2 — QUALITY / RELIABILITY

### BUG-10: No restart recovery for unfinished jobs
**Location:** `src/aidirector/studio/supervisor.py`  
**Defect:** No startup scan of `studio_jobs` for incomplete jobs; `_active_jobs` lost on restart.  
**Impact:** Jobs interrupted by crash/restart are stranded.  
**Recommended repair:** Implement startup recovery that reclaims `queued`/`running`/`retrying` jobs and re-queues them.

### BUG-11: Retry logic columns present but unused
**Location:** `studio_jobs` (`attempt`, `max_attempts=3`)  
**Defect:** No retry invocation/backoff observed in supervisor.  
**Impact:** Transient failures (ComfyUI timeout, GPU lease wait) fail the job outright.  
**Recommended repair:** Implement retry with exponential backoff up to `max_attempts`.

### BUG-12: QC metrics hardcoded to zero
**Location:** `qc_worker.py` `run_automated_qc()` — `frozen_frame_count=0`, `audio_clipping_events=0`  
**Defect:** Not actually measured.  
**Impact:** QC report understates defects.  
**Recommended repair:** Run FFmpeg `blackdetect`/`freezedetect` and audio clipping/true-peak analysis; record real values.

### BUG-13: No human approval workflow
**Location:** None found  
**Defect:** No approvals table, no approval/rejection endpoints, no UI for creative checkpoints.  
**Impact:** Cannot satisfy requirement #17 (human approval at creative checkpoints).  
**Recommended repair:** Add approval records and API endpoints for approve/reject/regenerate.

### BUG-14: GPU lease not persisted; external process can outlive lease
**Location:** `gpu_manager.py`  
**Defect:** Lease in-memory only; external ComfyUI/Blender processes not revoked when lease ends.  
**Impact:** GPU resource leak / contention after lease expiry.  
**Recommended repair:** Persist leases to `gpu_leases`; track child-process PIDs and terminate on lease release/timeout.

### BUG-15: Audio ducking is static, not dynamic sidechain
**Location:** `audio_worker.py` `build_soundtrack()`  
**Defect:** BGM at fixed `volume=0.28`, not keyed to voice activity.  
**Impact:** "Sidechain ducking" claim inaccurate.  
**Recommended repair:** Implement dynamic ducking envelope or sidechain compression.

---

## P3 — DOCUMENTATION / HYGIENE

### BUG-16: Test count attribution misleading
**Location:** `docs/FRAME_STUDIO_TEST_RESULTS.md`  
**Defect:** "208 tests" are mostly legacy AI Director tests (timeline, music, timecode, web); only 7 cover autonomous studio (`test_studio_autonomous.py`).  
**Impact:** Overstates autonomous-subsystem test coverage.  
**Recommended repair:** Clarify test suite composition; add worker-level integration tests.

### BUG-17: Hardcoded absolute Windows paths throughout
**Location:** All workers, supervisor, `studio_server.py`  
**Defect:** Paths like `C:\davinci ai\...` and user-specific `C:\Users\AMITH REDDY YANALA\...` not configurable.  
**Impact:** Non-portable; breaks on other machines/users.  
**Recommended repair:** Centralize paths in config/env; support relative and user-overridable roots.

### BUG-18: No authentication/rate limiting on local API
**Location:** `api_routes.py`  
**Defect:** Open endpoints on localhost.  
**Impact:** Low risk locally, but no protection if exposed.  
**Recommended repair:** Add optional auth/rate limiting; document localhost-only assumption.

---

## REPAIR PRIORITY ORDER (recommended)

1. BUG-1 (verify/regenerate missing master)
2. BUG-2 (implement real Wan 2.2 video)
3. BUG-4 (LLM-driven Creative Planner)
4. BUG-3 (remove fake GPU telemetry)
5. BUG-10 (restart job recovery)
6. BUG-11 (retry logic)
7. BUG-5 (content-aware editing)
8. BUG-6 (remove silent image fallback)
9. BUG-7, BUG-8, BUG-9, BUG-12, BUG-13, BUG-14, BUG-15, BUG-16, BUG-17, BUG-18

**Impact:** Documentation/architecture misrepresentation.  
**Recommended repair:** Correct documentation or build a real React frontend.

### BUG-9: Final master assembly not verifiable (missing output)
**Location:** `src/aidirector/studio/qc_worker.py` `assemble_final_video()`  
**Defect:** Master MP4 missing despite QC report claiming pass.  
**Impact:** Assembly/QC chain unproven end-to-end.  
**Recommended repair:** Confirm assembly executes and persists master; add post-assembly file-existence assertion.


### BUG-3: GPU telemetry fallback fabricates metrics
**Location:** `src/aidirector/studio/gpu_manager.py` `query_gpu()`  
**Defect:** On nvidia-smi failure, returns hardcoded `vram_used=1000`, `temp=45.0`, `util=0` as if real.  
**Impact:** Operators may be given false GPU health readings during contention/OOM conditions.  
**Recommended repair:** Remove hardcoded fallbacks; return `null`/error and surface nvidia-smi unavailability clearly.
