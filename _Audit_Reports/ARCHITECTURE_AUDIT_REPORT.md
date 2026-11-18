# FRAME STUDIO ARCHITECTURE AUDIT REPORT
**Generated:** 2026-11-17 23:30 IST  
**Audit Mode:** Read-Only Non-Destructive Inspection  
**Studio Root:** `C:\davinci ai\_VideoProductionStudio`  

---

## 1. Executive Summary

A comprehensive architectural and diagnostic audit was conducted across the active FRAME Studio installation. The audit confirmed that the workstation has an active, long-running AI Director analysis process that was initiated prior to the Morning production run.

### Key Audit Findings:
1. **Active Job Status:** AI Director is actively running on port 8484 (`http://127.0.0.1:8484/api/create/status`). It is processing segment **206 of 230** in the `vision` phase.
2. **CPU Execution of Vision Model:** Ollama is executing `qwen3-vl:8b` entirely on the CPU (`size_vram: 0`). Consequently, each segment takes approximately 60–90 seconds, requiring ~4.5–5.5 hours total for 230 segments.
3. **Root Cause of Vision JSON Failures:** The model in use is a thinking variant (`dhiltgen/qwen3-vl:8b-thinking-q4_K_M-llamacpp`). Because `max_new_tokens` was configured to `768`, the `<think>` reasoning trace (400–600 tokens) exhausts the token budget mid-generation, causing truncated JSON, unterminated strings, and empty JSON candidate errors (`no JSON object found in model output: None`).
4. **Root Cause of Production Timeout:** The production runner `START_MORNING_FAST.bat` invoked `RUN_FRAME_STUDIO_10_FILMS_5_SHORTS.ps1` with `-TimeoutMinutes 240` (14,400 seconds). Because the AI Director was still analyzing segment 197/230 when the 14,400s threshold was hit, `wait_for_ai_job_idle()` raised `TimeoutError`, causing the runner to halt with exit code 2 before Film 1 could even be requested (`plan_id: None`).
5. **Critical System Alert (Disk Space):** Drive `C:` has **only ~71 MB of free space remaining**. This caused SQLite failures (`database or disk is full` at segment 197) and will cause `RUN_FRAME_STUDIO_10_FILMS_5_SHORTS.ps1`'s pre-flight check (`free < 20 GiB`) to fail unless drive space is cleared.

---

## 2. Active Processes and Service Topology

| Service | Port / Process | PID | Status | CPU Load | Notes |
| :--- | :--- | :--- | :--- | :--- | :--- |
| **AI Director Daemon** | `127.0.0.1:8484` | 40980, 45524 | Active (running) | High | Currently running `aidirector.exe app --port 8484 --no-browser` |
| **Ollama Server** | `127.0.0.1:11434` | 2028, 3980, 45704 | Active (serving) | High | Actively evaluating Qwen3-VL 8B segments |
| **ComfyUI Server** | `127.0.0.1:8188` | 52076, 57552 | Active (idle) | Moderate | Running with `--lowvram --preview-method auto` |
| **Studio Server** | In-process | 55544, 64432 | Active (listening) | Low | Running `studio_server.py` |
| **DaVinci Resolve** | System / MCP | 20792 | Running | Moderate | DaVinci Resolve is open and responsive |

---

## 3. Directory Layout & Artifact Locations

- **Launcher Directory:** `C:\davinci ai\_VideoProductionStudio\_10_Film_Launcher`
  - `START_MORNING_FAST.bat` — Fast delivery entry point (`-SkipComfy -SkipResolve -TimeoutMinutes 240 -StallMinutes 60`)
  - `FRAME_STUDIO_10_FILMS_5_SHORTS.py` — Orchestrator script for 10 films and 5 shorts
  - `RUN_FRAME_STUDIO_10_FILMS_5_SHORTS.ps1` — Environment and prerequisite wrapper
- **Production Output:** `C:\davinci ai\_VideoProductionStudio\Morning\20_Five_Films_Five_Shorts_20261117_185638`
  - `08_Logs\production_run.log` — Log recording the 14,400s timeout at segment 197
  - `production_state.json` — Empty state checkpoint created before exit
- **AI Director Engine:** `C:\davinci ai\_VideoProductionStudio\_StudioEngine\AI_Director`
  - Database: `workspace\AI_Director\media_memory.sqlite3` (230 segments, 77+ verified annotations)
  - Config: `config\local.yaml` (overrides default endpoints)
