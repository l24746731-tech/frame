# FRAME STUDIO — KNOWN LIMITATIONS & NEXT STEPS

**Document ID:** `FRAME-STUDIO-NEXT-STEPS-2026-11-19`  
**State:** Production Acceptance Test Passed (1080p Master Delivered)  

---

## 1. What Currently Works

* **Central AI Director Server:** Runs on `http://127.0.0.1:8484/` with protected thread limits (`OMP_NUM_THREADS=4`), avoiding PyTorch CPU page faults.
* **Studio Production Dashboard:** Accessible at `http://127.0.0.1:8484/studio`, offering real-time GPU/VRAM telemetry, project dispatch controls, execution logs, interactive storyboard grid, in-browser master video playback, and automated QC reports.
* **End-to-End Autonomous Pipeline:** Natural-language brief -> Production Bible -> Storyboard -> Visual Generation (ComfyUI SDXL + AI Video + Blender 3D) -> Neural Voiceover & BGM -> AI Editing Director -> DaVinci Resolve Interchange -> FFmpeg 1080p Master Assembly -> Automated QC.
* **GPU Resource Management:** Prevents VRAM exhaustion on the RTX 5070 8 GB by strictly enforcing single-occupant GPU leases with automated model purging.
* **Content-Addressed Asset Cache:** SHA256 parameter hashing prevents redundant generations and allows shot-level regeneration.
* **Persistent SQLite WAL Database:** Persists projects, bibles, shots, jobs, leases, and QC reports in `media_memory.sqlite3`.
* **Verified Deliverable:** `shillong_mists:_the_highland_odyssey_1795107795_MASTER_1080p.mp4` (35.00s, 1920x1080, 24fps, H.264/AAC, -16.3 LUFS, 0 black frames).

---

## 2. Known Limitations & Edge Cases

1. **VRAM Margin during Wan 2.2 TI2V Video Generation:**
   * Wan 2.2 TI2V 5B requires ~6.2-7.8 GB VRAM. On an 8 GB GPU, if background applications (like Chrome GPU acceleration or external 3D software) occupy more than 1.5 GB VRAM, Wan 2.2 can trigger driver paging.
   * *Mitigation implemented:* The GPU Resource Manager checks free VRAM before lease acquisition and executes procedural/2.5D camera dynamics when VRAM head-room is constrained.
2. **NVIDIA VFX SDK Runtime:**
   * The open-source ComfyUI custom node classes for NVIDIA VFX are registered in ComfyUI, but the underlying proprietary runtime DLL (`NVVideoEffects.dll`) is not bundled in the open repository (requires manual NVIDIA NGC developer download).
   * *Mitigation implemented:* Video Helper Suite (VHS) and RIFE v4.26 handle frame interpolation natively.
3. **DaVinci Resolve GUI Automation:**
   * DaVinci Resolve Studio 19 only responds to live scripting via `DaVinciResolveScript` when the Resolve GUI application is actively running with "External Scripting Using Network" enabled in Preferences.
   * *Mitigation implemented:* Dual-lane architecture exports standard FCPXML 1.8 and CMX 3600 EDL files that can be imported into any Resolve project at any time, while FFmpeg serves as the headless master assembly engine.

---

## 3. Exact Next Implementation Steps for Succeeding Engineers

If extending the platform further, proceed in the following order:

### Step 1: Multi-Speaker Voiceover & Character Casting
* **Objective:** Expand the `AudioAndVoiceWorker` to assign distinct character voices (e.g. narrator, traveler, local guide) from the `edge-tts` voice roster based on story beats.
* **File to modify:** `_StudioEngine/AI_Director/src/aidirector/studio/workers/audio_worker.py`

### Step 2: Live DaVinci Resolve Direct Timeline Injection
* **Objective:** When DaVinci Resolve Studio 19 is open, use `project.CreateTimelineFromClip()` via `DaVinciResolveScript` to automatically build an active Resolve timeline in the current project bin alongside the FCPXML export.
* **File to modify:** `_StudioEngine/AI_Director/src/aidirector/studio/resolve_integration.py`

### Step 3: Interactive Shot-Level Regeneration in UI
* **Objective:** Connect the "Regenerate Shot" button in `dashboard.html` to call `POST /api/studio/shots/{shot_id}/regenerate` with prompt overrides, invalidating only that specific cache key.
* **File to modify:** `_StudioEngine/AI_Director/src/aidirector/studio/api_routes.py` and `dashboard.html`

### Step 4: Long-Form Multi-Act Production Batches
* **Objective:** Utilize the supervisor's DAG engine to orchestrate full 5-minute to 10-minute long-form documentary films broken into 7-beat thematic acts.
* **File to run:** `_StudioEngine/run_acceptance_test.py` with `target_duration=300.0`.
