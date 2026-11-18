# CURRENT ARCHITECTURE: FRAME STUDIO AUTONOMOUS SYSTEM
**Document ID:** `FRAME-AUDIT-2026-11-18-02`  
**Scope:** Architecture, Interconnects, Storage Layout, Process Models  

---

## 1. System Block Diagram

```mermaid
flowchart TD
    subgraph Storage_and_Media ["Storage & Media Repository"]
        SM["Source Media (59 Videos, 85 HEIC)"]
        MM["Media Memory (SQLite3 + WAL)"]
        Cache["Cache: Proxies / Frames / Waveforms"]
    end

    subgraph Perception_Engine ["Perception & Feature Ingestion"]
        Whisper["faster-whisper (large-v3-turbo on CPU)"]
        CV["OpenCV Technical CV (Luma/Sharpness/LUFS)"]
        VLM["Ollama: Qwen3-VL (Port 11434)"]
        Embed["SentenceTransformers: Qwen3-VL-2B"]
    end

    subgraph AI_Director_Core ["AI Director Orchestrator (Port 8484)"]
        API["FastAPI App (uvicorn / routes.py)"]
        Story["Story Planner (DirectorProfile)"]
        Beats["Beat Planner (Time Architecture)"]
        Editor["Sequence Editor & Chronology Engine"]
        Compiler["Timeline Compiler (OTIO/FCPXML/EDL)"]
    end

    subgraph Production_Runner ["Production Execution Layer"]
        PR["FRAME_STUDIO_10_FILMS_5_SHORTS.py"]
        QP["Quality Pipeline (Rec.709 / EBU R128 / YuNet)"]
        FFmpeg["FFmpeg / FFprobe (H.264 / AAC Encoding)"]
    end

    subgraph Creative_Finishing ["Finishing & Mastery Layer"]
        Comfy["ComfyUI (Port 8188) Wan 2.2 / SDXL"]
        Resolve["DaVinci Resolve Studio 19.1.3.7"]
        MCP["DaVinci Resolve MCP Server (stdio)"]
        Dashboard["FRAME Studio Dashboard (Port 8777)"]
    end

    SM --> CV & Whisper
    CV & Whisper --> MM
    SM --> Cache
    Cache --> VLM --> MM
    MM --> Embed --> MM
    MM --> API
    API --> Story --> Beats --> Editor --> Compiler
    Compiler --> PR
    PR --> QP --> FFmpeg --> FinalExports["Final Master MP4s"]
    PR -.-> Comfy
    PR -.-> MCP -.-> Resolve
```

---

## 2. Component Analysis

### A. AI Director Core (`_StudioEngine\AI_Director`)
* **Framework:** Python 3.12 / FastAPI / Pydantic v2 / Uvicorn.
* **Entry Point:** `desktop\bin\uv.exe run --directory ... aidirector app --port 8484 --no-browser`.
* **State Management:** Fully encapsulated in SQLite (`media_memory.sqlite3`).
* **Design Philosophy:** "AI judges meaning; code guarantees facts". The AI generates story plans and semantic associations, while deterministic Python code clamps boundaries, enforces chronology, trims tails, and ensures no duplicate footage.

### B. Production Runners & Launchers (`_10_Film_Launcher`)
* **Standard Bundle:** `RUN_FRAME_STUDIO_10_FILMS_5_SHORTS.ps1` -> `FRAME_STUDIO_10_FILMS_5_SHORTS.py`.
* **Fast Delivery Bundle (`START_MORNING_FAST.bat`):** Passes `-SkipComfy -SkipResolve -TimeoutMinutes 240 -StallMinutes 60`. It features per-film streaming assembly: immediately after an individual film plan is exported from AI Director, it runs the quality pass and masters the MP4 without waiting for all 10 plans.

### C. Local Inference Infrastructure
* **Ollama (Port 11434):** Host service running as Windows background process.
* **ComfyUI (Port 8188):** Standalone virtual environment running Wan 2.2 TI2V (5B) and SDXL Base 1.0. Configured with `--lowvram` flag to avoid hard crashes on 8 GB GPUs.
* **DaVinci Resolve MCP (Stdio Server):** Python bridge running `server.py` that interfaces with Resolve Studio’s scripting API (`fusionscript.dll`).

---

## 3. Storage & Workspace Structure

```
C:\davinci ai\_VideoProductionStudio\
├── _StudioEngine\
│   ├── AI_Director\                     <- Application source and virtual environment
│   │   ├── config\local.yaml            <- Active model and path configuration
│   │   └── src\aidirector\              <- Core pipeline and editorial algorithms
│   ├── workspace\AI_Director\
│   │   ├── media_memory.sqlite3         <- Master production database (1.9 MB + 931 KB WAL)
│   │   ├── cache\
│   │   │   ├── frames\                  <- 690 extracted JPEG inspection frames
│   │   │   └── proxies\                 <- HLG-to-Rec.709 tonemapped 720p analysis proxies
│   │   └── source_media\                <- Source archive: 51 .mov, 8 .mp4, 85 .heic (144 media items)
│   ├── ComfyUI\                         <- Generative pipeline (Wan 2.2 / SDXL)
│   ├── studio_server.py                 <- Web dashboard server (Port 8777)
│   └── quality_pipeline.py              <- Modular OpenCV / FFmpeg quality pass
├── _10_Film_Launcher\                   <- Automated production batch controllers
│   ├── FRAME_STUDIO_10_FILMS_5_SHORTS.py <- Autonomous 10+5 master assembler
│   ├── START_MORNING_FAST.bat           <- Fast Delivery execution entry point
│   └── PRODUCTION_PLAN.json             <- Film specifications (Durations, Profiles, Prompts)
└── Morning\
    └── 20_Five_Films_Five_Shorts_20261117_185638\ <- Active project folder
        ├── 01_Plans_and_Interchange\    <- Story JSONs, FCPXML, OTIO, EDL, SRT
        ├── 04_Final_Masters\            <- Destination for master renders
        ├── 08_Logs\production_run.log   <- Live audit trail
        └── production_state.json        <- Resumption checkpoint database
```
