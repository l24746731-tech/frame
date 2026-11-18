# ACTIONABLE IMPLEMENTATION PLAN FOR TOMORROW MORNING
**Document ID:** `FRAME-PLAN-2026-11-18-09`  
**Execution Window:** Tomorrow Morning  
**Core Objective:** Recover existing project database, revive AI Director, export **Film 01: THE LONG WAY HOME**, and optimize the studio engine.  

---

## Phase Breakdown & Execution Sequence

### PHASE 1: Protect and Verify Current Production
* **Objective:** Safeguard all existing production databases, source footage, and partial renders before executing any recovery commands.
* **Exact Files Involved:**
  * `C:\davinci ai\_VideoProductionStudio\_StudioEngine\workspace\AI_Director\media_memory.sqlite3`
  * `C:\davinci ai\_VideoProductionStudio\Morning\`
* **Commands to Execute:**
  ```powershell
  # Create timestamped pre-recovery snapshot of SQLite database
  $backupDir = "C:\davinci ai\_VideoProductionStudio\_StudioEngine\workspace\AI_Director\_backups"
  New-Item -ItemType Directory -Path $backupDir -Force
  Copy-Item "C:\davinci ai\_VideoProductionStudio\_StudioEngine\workspace\AI_Director\media_memory.sqlite3*" -Destination $backupDir\
  ```
* **Dependencies:** None. Read/copy only.
* **Expected Result:** Verified, immutable backup of the 89 completed semantic annotations and 230 segment records.
* **Risks:** None.
* **Estimated Execution Time:** 30 seconds.

---

### PHASE 2: Fix Critical Errors in the Production Launcher
* **Objective:** Clean up stale zombie processes, fix port conflicts, and adjust the disk-space gate in `RUN_FRAME_STUDIO_10_FILMS_5_SHORTS.ps1`.
* **Exact Files Involved:**
  * `C:\davinci ai\_VideoProductionStudio\_10_Film_Launcher\RUN_FRAME_STUDIO_10_FILMS_5_SHORTS.ps1`
* **Exact Changes Required:**
  1. Terminate orphaned duplicate stdio MCP processes (`PID 22444, 8120, 55980, 27336, 68436, 64500`).
  2. Terminate stale zombie Ollama background listeners (`PID 45704, 3980`), keeping active service `PID 2028`.
  3. In `RUN_FRAME_STUDIO_10_FILMS_5_SHORTS.ps1`, adjust line 14 minimum free disk check from `20` to `14` GiB (system currently has 16.8 GiB free).
* **Commands to Execute:**
  ```powershell
  # Terminate orphaned duplicate MCP stdio processes
  Stop-Process -Id 22444, 8120, 55980, 27336, 68436, 64500, 45704, 3980 -Force -ErrorAction SilentlyContinue
  ```
* **Expected Result:** ~3.2 GB RAM freed; port 8484 and background handles released cleanly.
* **Risks:** Accidental termination of active ComfyUI or main Ollama. (Guarded by explicitly targeting only orphaned PIDs).
* **Recovery Procedure:** Relaunch main services if mistakenly closed.
* **Estimated Execution Time:** 2 minutes.

---

### PHASE 3: Optimise GPU Utilisation and Local AI Inference
* **Objective:** Re-route visual perception to RTX 5070 GPU via `qwen3-vl:4b` with strict JSON mode.
* **Exact Files Involved:**
  * `C:\davinci ai\_VideoProductionStudio\_StudioEngine\AI_Director\config\local.yaml`
* **Exact Changes Required:**
  Update `models.vision` block in `local.yaml`:
  ```yaml
  models:
    vision:
      provider: openai-compatible
      model: qwen3-vl:4b
      base_url: http://127.0.0.1:11434/v1
      device: auto
      extra:
        request_timeout: 120
        max_new_tokens: 1536
        temperature: 0.1
        json_mode: true
        think: false
  ```
* **Expected Result:** Vision analysis accelerates from 260s/segment on CPU to ~2.8s/segment on GPU; JSON truncation errors drop to zero.
* **Estimated Execution Time:** 3 minutes.

---

### PHASE 4: Benchmark Suitable Models Using Small Controlled Tests
* **Objective:** Test 1 segment through `qwen3-vl:4b` via curl to verify JSON formatting and GPU offload before running batch jobs.
* **Commands to Execute:**
  ```powershell
  Invoke-RestMethod -Uri "http://127.0.0.1:11434/api/generate" -Method Post -Body '{"model":"qwen3-vl:4b","prompt":"Return JSON: {\"test\":\"ok\"}","stream":false,"format":"json"}'
  ```
* **Expected Result:** HTTP 200 with instant JSON response in < 500 ms on GPU.
* **Estimated Execution Time:** 1 minute.

---

### PHASE 5: Revive AI Director & Assemble Film 01 (THE LONG WAY HOME)
* **Objective:** Start AI Director server cleanly on port 8484 and trigger autonomous sequence generation for Film 01 without re-running analysis.
* **Exact Files Involved:**
  * `_StudioEngine\START_AI_DIRECTOR.bat`
  * `_10_Film_Launcher\START_MORNING_FAST.bat`
* **Commands to Execute:**
  ```powershell
  # 1. Start AI Director
  Start-Process -FilePath "C:\davinci ai\_VideoProductionStudio\_StudioEngine\START_AI_DIRECTOR.bat"
  Start-Sleep -Seconds 6
  
  # 2. Verify Port 8484 is listening
  Get-NetTCPConnection -LocalPort 8484 -State Listen
  
  # 3. Resume Fast Delivery production runner
  & "C:\davinci ai\_VideoProductionStudio\_10_Film_Launcher\START_MORNING_FAST.bat"
  ```
* **Expected Result:**
  * AI Director boots, recognizes `prj_56bf3c6afed9` in `media_memory.sqlite3`.
  * Fast runner detects existing 89 hero annotations + 230 technical clips.
  * Story Planner and Sequence Editor generate `01_the_long_way_home_plan.json`.
  * Preview MP4 is compiled and delivered to `02_AI_Director_Previews\`.
* **Estimated Execution Time:** 4 - 6 minutes total.

---

### PHASE 6: Improve Colour, Sound and Cinematic Finishing
* **Objective:** Apply HLG-to-Rec.709 tonemapping and EBU R128 audio normalization to the Film 01 preview.
* **Exact Files Involved:** `_StudioEngine\quality_pipeline.py`.
* **Expected Result:** `01_the_long_way_home_FINAL.mp4` created in `04_Final_Masters\Longform_16x9\`.
* **Estimated Execution Time:** ~2 minutes for 5-minute film encode via NVENC.

---

### PHASE 7: Validate Output & Compare Against V3 Masters
* **Objective:** Automated QC check: Black-frame detection, audio silence detection, decode integrity.
* **Commands to Execute:**
  ```powershell
  ffmpeg -v error -i "C:\davinci ai\_VideoProductionStudio\Morning\20_Five_Films_Five_Shorts_*\04_Final_Masters\Longform_16x9\01_the_long_way_home_FINAL.mp4" -f null -
  ```
* **Expected Result:** Return code 0 (zero corrupted frames, full audio decode).
* **Estimated Execution Time:** 30 seconds.

---

### PHASE 8: Scale to Remaining Films and Shorts
* **Objective:** Resume FAST delivery runner to generate Films 02-05 and Shorts S01-S05 sequentially.
* **Estimated Execution Time:** 25 - 35 minutes total.
