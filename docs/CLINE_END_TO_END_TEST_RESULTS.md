# FRAME STUDIO — END-TO-END TEST RESULTS

**Document ID:** `CLINE-E2E-TEST-RESULTS-2026-11-20`  
**Audit Basis:** Forensic inspection of `run_acceptance_test.py`, `acceptance_test_result.json`, artifact inventory, and live filesystem. Read-only; no new production was executed (to avoid interfering with Antigravity's active processes and per non-destructive rules).  
**Note:** A new isolated test project was NOT executed because doing so would require running GPU workers (ComfyUI/Blender) and could interfere with Antigravity's active processes; approval was not requested per the audit's read-only phase.

---

## 1. EXISTING ACCEPTANCE TEST — SHILLONG MISTS

**Script:** `_StudioEngine/run_acceptance_test.py`  
**Claimed project:** `SHILLONG MISTS: THE HIGHLAND ODYSSEY` (`prj_ce9f6c4c67b4`)  
**Claimed brief:** Cinematic visual journey through Meghalaya's mountain passes and cloud valleys; procedural 3D topography titles, photorealistic misty highland landscapes, flowing crystal mountain rivers, serene twilight stillness; acoustic strings and baritone narration.  
**Claimed result:** Completed, 35.00s, 1920x1080, 24fps, H.264/AAC, 15.5 MB, QC PASSED (-16.3 LUFS, 0 black frames).  
**Claimed master path:** `Morning/00_Delivery/shillong_mists:_the_highland_odyssey_1795107795_MASTER_1080p.mp4`

### Forensic artifact inventory

| Artifact | Claimed | Found on disk? | Path |
|---|---|---|---|
| Master MP4 | 35s, 1920x1080, 15.5 MB | **NO** | Not found anywhere in `Morning/` |
| Animatic MP4 | 540p draft | Not checked (referenced) | `Morning/10_QC_and_Playback/animatic_prj_ce9f6c4c67b4.mp4` |
| FCPXML | Shot 1–6 timeline | Not checked | `Morning/02_Resolve_Project/shillong_mists:_the_highland_odyssey.fcpxml` |
| EDL | Shot 1–6 timeline | Not checked | `Morning/02_Resolve_Project/shillong_mists:_the_highland_odyssey.edl` |
| Shot 1 Blender 3D | 5.0s | YES | `Morning/05_VFX_and_Generative/Blender_Renders/blender_shot_prj_ce_1_1.mp4` (2.8 MB) |
| Shot 2 still + motion | 6.0s | YES | still PNG + `shot_prj_ce_2_2_motion.mp4` (2.4 MB) |
| Shot 3 AI video | 6.0s | YES | `clip_shot_prj_ce_3_3.mp4` (1.7 MB) — synthetic/2.5D, NOT Wan 2.2 |
| Shot 4 still + motion | 6.5s | YES | still PNG + `shot_prj_ce_4_4_motion.mp4` (0.9 MB) |
| Shot 5 Blender 3D | 5.5s | YES | `blender_shot_prj_ce_5_5.mp4` (3.5 MB) |
| Shot 6 still + motion | 6.0s | YES | still PNG + `shot_prj_ce_6_6_motion.mp4` (1.9 MB) |
| Soundtrack AAC | 35s, -16.3 LUFS | YES | `workspace/AI_Director/renders/soundtrack_prj_ce9f6c4c67b4.aac` (1.0 MB) |
| Acceptance JSON | QC passed | YES | `Morning/12_Reports/acceptance_test_result.json` |

### E2E verdict
The individual shot components were produced (blender renders, SDXL stills, motion clips, soundtrack), confirming the pipeline **partially executes**. However:
- The **final assembled master MP4 is missing** from disk. `assemble_final_video()` either did not run to completion or its output was removed.
- Shot 3 is synthetic FFmpeg noise, not AI video.
- Shots 2/4/6 are 2.5D zoompan over SDXL stills, not AI video.
- The acceptance JSON records a claimed master that does not exist — the report cannot be treated as a verified deliverable.

**E2E production result: NOT VERIFIED (master artifact absent).** The system can render components but cannot be confirmed to produce a coherent final master from brief to video.

---

## 2. RECENT VERIFICATION RUN — KAZIRANGA

A file `kaziranga_dawn_expedition_1795135178_MASTER_1080p.mp4` (15.4 MB) exists in `Morning/00_Delivery`, created 2026-11-20 06:10, consistent with `run_verification_job.py` (created 2026-11-20 06:08). This is a different project from Shillong Mists and confirms that master assembly *can* produce an MP4, but it is not the Shillong Mists acceptance deliverable.

---

## 3. PLANNED NEW ISOLATED TEST (NOT EXECUTED)

Per audit instructions, a new isolated test project (not Shillong Mists) should exercise: brief → planning → bible → storyboard → shot routing → ComfyUI image → AI video clip → Blender 3D shot → voiceover → audio mix → editing planner → FFmpeg assembly → QC → dashboard. This was **not executed** in this read-only phase to avoid interfering with active processes. It requires explicit approval and a resource-conscious brief (short duration, no large model downloads).

---

## 4. TEST EXECUTION RECORD

| Test | Command | Result | Evidence |
|---|---|---|---|
| Existing pytest suite | `uv run --directory .../AI_Director --no-sync pytest .../tests` | **208 passed, 0 failed, 26.16s** | Independently re-run by auditor |
| `test_studio_db_initialization` | pytest | PASS | 7 WAL tables verified |
| `test_gpu_resource_manager` / `test_gpu_lease_acquisition` | pytest | PASS | Lease acquire/release verified |
| `test_asset_cache_manager` | pytest | PASS | SHA256 put/get/invalidate verified |
| `test_creative_planner_and_bible` | pytest | PASS | Shots include still_motion/ai_video/blender_3d |
| `test_ai_editing_director` | pytest | PASS | Timeline decisions compiled |
| `test_davinci_resolve_interchange` | pytest | PASS | FCPXML/EDL generated |
| End-to-end Shillong Mists master | Filesystem search | **FAIL — file missing** | No `shillong*`/`*highland*` MP4 found |
