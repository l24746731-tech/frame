# EXECUTIVE AUDIT REPORT: FRAME STUDIO & AI DIRECTOR
**Document ID:** `FRAME-AUDIT-2026-11-18-01`  
**Classification:** READ-ONLY SYSTEM FORENSICS & UPGRADE BLUEPRINT  
**Target Hardware:** HP OMEN Laptop | AMD Ryzen 9 HX | NVIDIA RTX 5070 Laptop (8 GB VRAM) | 24 GB RAM | Windows 11  
**Target Software:** DaVinci Resolve Studio 19.1.3.7, Ollama, ComfyUI, AI Director, FRAME Studio StudioEngine  

---

## 1. Executive Summary

A comprehensive, non-destructive, read-only forensic audit of the **FRAME Studio Autonomous Cinematic Production Engine** and **AI Director** was conducted following the cessation of the overnight production run.

### Current Operating State (Forensic Snapshot)
* **Ollama (PID 2028):** **ONLINE** on port `11434`. Loaded model `qwen3-vl:8b` was running with `size_vram: 0` (100% offloaded to CPU inference).
* **ComfyUI (PID 57552):** **ONLINE** on port `8188` (`--lowvram --preview-method auto`).
* **FRAME Studio Dashboard (PID 64432):** **ONLINE** on port `8777` (`studio_server.py`).
* **AI Director Server (PID 45524):** **OFFLINE** on port `8484`. Terminated via hard crash at `2026-11-18 00:49:37` due to an Access Violation (`0xc0000005`) in `torch_cpu.dll` during CPU-based embedding generation.
* **Production Runner (`FRAME_STUDIO_10_FILMS_5_SHORTS.py`):** Timed out cleanly at `2026-11-17 22:56:48` after hitting the 14,400s (240 min) safety threshold while waiting for segment reanalysis.
* **Disk Space:** Recovered to **16.8 GB free** (was severely degraded to 112 MB during the peak of analysis).

---

## 2. Key Findings Matrix

| Component | Status | Critical Issue Identified | Impact |
| :--- | :--- | :--- | :--- |
| **AI Director Port 8484** | **OFFLINE** | Crashed at 00:49:37 in `torch_cpu.dll` (PID 45524, 0xc0000005). | Port closed; API calls fail. |
| **Media Memory DB** | **INTACT** | `media_memory.sqlite3` is fully valid with active WAL. Contains 142 assets, 230 segments, 690 frames, 58 transcripts, 230 technical CV records, and 89 rich semantic annotations. | **Data is safe.** No loss of analysis. |
| **Analysis Progress** | **PARTIAL** | Counter showed 201/230 segments attempted. 89 succeeded with rich metadata; 112 failed JSON validation (`invalid VisionAnalysis: no JSON object found in model output` or string truncation). | Qwen3-VL 8B hallucinated/truncated JSON due to lack of `json_mode` and low token ceiling (`max_new_tokens: 768`). |
| **GPU Inference** | **BOTTLENECK** | RTX 5070 (8 GB VRAM) was bypassed (`size_vram: 0`). Vision inference ran on CPU (~260s per segment vs. ~3-5s on GPU). | 50x slowdown in visual analysis. |
| **Process Tree** | **BLOATED** | Multiple redundant parent/wrapper processes spawned by IDEs and terminals: 6 Resolve MCP processes, 4 Obscura processes, 3 Ollama processes, 2 ComfyUI processes. | Consuming ~3.2 GB RAM and locking file handles. |
| **Plan Generation** | **FEASIBLE** | AI Director's `story_planner` and `editor` degrade gracefully. They can build an editorial plan from the 89 annotated hero segments + 230 technical clips right now. | **THE LONG WAY HOME can be generated immediately without re-running analysis.** |

---

## 3. High-Priority Action Summary

1. **Immediate Goal:** Recover the existing project database, revive the AI Director API cleanly, and assemble/export **Film 01: THE LONG WAY HOME** using the 89 verified high-fidelity segments and 58 transcripts.
2. **GPU Inference Re-alignment:** Switch from `qwen3-vl:8b` (which overflows 8 GB VRAM when Resolve/ComfyUI are loaded) to **`qwen3-vl:4b` (Q4_K_M)** or a dedicated vision model with explicit GPU layer offloading and structured JSON enforcement (`json_mode: true`).
3. **Process Hygiene:** Safely terminate orphaned duplicate stdio MCP workers and redundant `ollama serve` instances before initiating tomorrow's render cycle.
4. **Resiliency:** Patch `local.yaml` to enforce `json_mode: true`, increase token limits to 1536, and adjust timeout parameters.
