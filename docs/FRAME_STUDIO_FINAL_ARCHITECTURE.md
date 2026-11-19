# FRAME STUDIO — FINAL ARCHITECTURE SPECIFICATION

**Document ID:** `FRAME-STUDIO-ARCH-2026-11-19`  
**Architecture Type:** Modular Monolith with Central Orchestrator  
**Primary Host:** Windows 11 | AMD Ryzen 9 8940HX | NVIDIA GeForce RTX 5070 Laptop GPU (8 GB VRAM) | 24 GB RAM  

---

## 1. Architectural Overview

FRAME Studio is structured as a resilient **modular monolith** centered around the **AI Director**. Rather than decomposing the system into fragile distributed microservices, all production workers and intelligence layers operate as typed, in-process Python modules coordinated by the `ProductionSupervisor`.

Heavy external processes (Blender 5.3 background execution, ComfyUI 0.45.0 GPU diffusion, and FFmpeg transcoding) are controlled through managed child processes and REST/socket APIs, strictly synchronized by the `GPUResourceManager`.

```mermaid
flowchart TD
    UserBrief["Natural-Language Creative Brief"] --> AIDirector["Central AI Director (FastAPI :8484)"]
    
    subgraph PlanningLayer["Creative Planning & Bible"]
        AIDirector --> CreativePlanner["Creative Planner"]
        CreativePlanner --> ProductionBible["Production Bible & 7-Beat Story Arc"]
        ProductionBible --> ProductionCompiler["Production Compiler & Router"]
    end
    
    subgraph SupervisorCore["Execution Supervisor & State"]
        ProductionCompiler --> Supervisor["Execution Supervisor (DAG Engine)"]
        Supervisor <--> DB[("SQLite WAL Database\nmedia_memory.sqlite3")]
        Supervisor <--> Cache["Content-Addressed Asset Cache"]
        Supervisor <--> GPUMgr["GPU Resource Manager (8GB RTX 5070)"]
    end
    
    subgraph WorkerFleet["Production Workers (GPU Lease Controlled)"]
        GPUMgr -. Exclusive Leases .-> VisualWorker["Visual Worker (ComfyUI SDXL)"]
        GPUMgr -. Exclusive Leases .-> VideoWorker["AI Video Worker (Wan 2.2 / 2.5D)"]
        GPUMgr -. Exclusive Leases .-> BlenderWorker["Blender 3D Worker (5.3 OptiX/EEVEE)"]
        Supervisor --> AudioWorker["Audio & Voice Worker (Edge Neural TTS + BGM)"]
    end
    
    subgraph EditorialAndFinishing["AI Editing & Mastering"]
        VisualWorker --> Editor["AI Editing Director"]
        VideoWorker --> Editor
        BlenderWorker --> Editor
        AudioWorker --> Editor
        
        Editor --> Storyboard["Storyboard & Animatic Manager (540p Draft)"]
        Editor --> ResolveHandoff["DaVinci Resolve Interchange (FCPXML 1.8 / EDL)"]
        Editor --> QCWorker["FFmpeg Assembly & QC Worker"]
    end
    
    subgraph DeliveryAndUI["Deliverables & Interfaces"]
        QCWorker --> MasterMP4["1080p H.264 Master Delivery (EBU R128)"]
        QCWorker --> QCReportJSON["Automated QC Report JSON"]
        MasterMP4 --> Dashboard["React/HTML Production Dashboard (:8484/studio)"]
        ResolveHandoff --> ResolveStudio["DaVinci Resolve Studio 19.1.3.7"]
    end
```

---

## 2. Core Subsystems & Responsibilities

### 1. Central AI Director (`aidirector.web.app`)
* **Role:** Single orchestrator and API host.
* **Port:** `8484`
* **Features:** Mounts both the legacy review/edit timeline endpoints (`/api/...`) and the new studio autonomous production engine (`/api/studio/...`). Provides live telemetry streaming and dashboard asset serving.

### 2. Creative Planner (`aidirector.studio.creative_planner`)
* **Role:** Translates high-level natural language intent into cinematic story arcs.
* **Outputs:**
  * **Production Bible:** Title, logline, genre, visual style grammar, color palette hex codes, lighting design, camera language, and audio motif.
  * **Shot Manifest:** Scene and shot breakdown specifying duration, camera motion, prompt, lighting mood, narration text, and visual method.

### 3. Production Compiler & Router (`aidirector.studio.supervisor`)
* **Role:** Intelligent production routing. For each shot beat, the compiler assigns one of the three primary visual methods:
  * `blender_3d`: Procedural 3D animated scenes, topographic cartography, kinetic 3D typography, spatial elevation paths.
  * `still_motion`: AI-generated photorealistic still images animated with subpixel 2.5D camera moves (slow push-in, pan, tilt, crane).
  * `ai_video`: Generative moving video with physical motion and camera tracking.
* **Guarantees:** Every production run incorporates all three methods with deterministic fallback routing.

### 4. Execution Supervisor (`aidirector.studio.supervisor`)
* **Role:** DAG workflow executor.
* **Guarantees:** Idempotent job execution, shot-level retry handling, automatic crash recovery, execution timing, and persistent logging in SQLite.

### 5. Storyboard & Animatic Manager (`aidirector.studio.storyboard_manager`)
* **Role:** Visual manifest management and early-cut validation.
* **Output:** Compiles an ultra-fast 540p H.264 animatic video before full-resolution mastering, allowing rapid creative review.

### 6. Persistent SQLite WAL Database (`aidirector.studio.db`)
* **File:** `_StudioEngine/workspace/AI_Director/media_memory.sqlite3`
* **Mode:** `PRAGMA journal_mode = WAL`, `PRAGMA synchronous = NORMAL`, `PRAGMA foreign_keys = ON`, `PRAGMA busy_timeout = 10000`.
* **Studio Tables:**
  * `studio_projects`: Project metadata, brief, target duration, status.
  * `production_bibles`: Versioned bibles, visual style, color palettes, motifs.
  * `storyboard_shots`: Shot beats, visual method, prompts, statuses, output paths.
  * `studio_jobs`: Background worker jobs, attempts, logs, execution times.
  * `gpu_leases`: Real-time lease reservations and peak VRAM tracking.
  * `asset_cache`: Content-addressed file paths, hashes, and access timestamps.
  * `qc_reports`: Broadcast metrics, LUFS, peak dBFS, black frame counts.

### 7. Asset Manager & Content-Addressed Cache (`aidirector.studio.cache_manager`)
* **Role:** Hashes inputs `sha256(worker_type + json(params))` to avoid redundant expensive GPU generations. Supports granular single-shot invalidation for shot regeneration.

### 8. GPU Resource Manager (`aidirector.studio.gpu_manager`)
* **Target Hardware:** NVIDIA GeForce RTX 5070 Laptop GPU (8,151 MiB VRAM).
* **Policy:** Exclusive lease gating via `asyncio.Lock` and context managers.
* **Workload Isolation:** Prevents ComfyUI diffusion, Blender OptiX rendering, and local Ollama inference from running concurrently. Automatically evicts idle models when VRAM head-room drops below thresholds.

---

## 3. Worker Fleet Architecture

### Visual Generation Worker (`aidirector.studio.workers.visual_worker`)
* **Engine:** ComfyUI 0.45.0 on port `8188`.
* **Model:** `sd_xl_base_1.0.safetensors` (6.93 GB safetensors in `ComfyUI/models/checkpoints/`).
* **Graph:** 20-step Euler sampler, normal scheduler, CFG 7.0, VAE decode to 16:9 aspect.
* **Fallback:** Procedural multi-stop atmospheric gradient with volumetric scattering.

### AI Video Worker (`aidirector.studio.workers.video_worker`)
* **Engines:** ComfyUI Wan 2.2 TI2V (5B diffusion, UMT5 text encoder, Wan VAE) + FFmpeg subpixel 2.5D camera motion dynamics.
* **Capabilities:** Smooth 24fps camera push-ins, pull-backs, horizontal pans, and organic fluid flow synthesis.

### Blender 3D Worker (`aidirector.studio.workers.blender_worker`)
* **Engine:** Blender 5.3.0 background execution (`blender.exe -b -P <script>`).
* **Renderer:** EEVEE / OptiX GPU rendering.
* **Procedural Scripts:** Generates animated 3D topographic contours, kinetic camera dolly paths, and emission-shaded 3D titles directly into high-res PNG frame sequences.
* **Encoding:** FFmpeg compiles rendered PNG frames into 1080p H.264 video.

### Audio and Voice Worker (`aidirector.studio.workers.audio_worker`)
* **Narration:** Microsoft Edge Neural TTS (`edge-tts`) using natural broadcast baritone voice (`en-US-ChristopherNeural` / `en-US-GuyNeural`).
* **Music Scoring:** Selects and loops appropriate acoustic and ambient stems from `Morning/07_Music_SFX_Voice/Music`.
* **Ducking & Mastering:** Automates sidechain attenuation during narration segments (-14 dB ducking with 1.5s fade-in and 2.5s fade-out), master highpass filtering at 45Hz, and EBU R128 loudness normalization.

### AI Editing Director (`aidirector.studio.editing_director`)
* **Role:** Makes authored cinematic editing decisions rather than simple concatenation.
* **Intelligence:**
  * Analyzes shot duration and tempo curves (establishing shots: 5-6s, mid-beats: 4-5s, resolution: 6s).
  * Selects transition types: cut, crossfade, fade from black, dip to black based on adjacent visual methods.
  * Aligns voiceover onsets with cut boundaries (0.4-0.5s offset) for natural breathing room.

### DaVinci Resolve Integration (`aidirector.studio.resolve_integration`)
* **Supported Interfaces:**
  1. Universal NLE interchange: FCPXML 1.8 and CMX 3600 EDL referencing exact media files.
  2. Direct Python scripting via `DaVinciResolveScript` when Resolve Studio 19 is running.
  3. Non-blocking fallback: When Resolve is not active or headless, interchange packages are generated and verified without blocking pipeline completion.

### FFmpeg Assembly & QC Worker (`aidirector.studio.qc_worker`)
* **Assembly:** Multi-stream concatenation with Lanczos 1080p scaling and AAC audio multiplexing.
* **Automated Quality Control (QC):**
  * `integrity`: Container parsing and frame decodability.
  * `duration`: Verified against project target boundaries.
  * `resolution` & `fps`: Strict 1920x1080 @ 24.0 fps conformance.
  * `loudness`: Integrated loudness (-14 LUFS target, -1.0 dBFS True Peak).
  * `black_frames`: Automated `blackdetect` scanning.

---

## 4. Data Flow Lifecycle

```mermaid
sequenceDiagram
    participant User as User / Client
    participant UI as Dashboard (:8484/studio)
    participant Supervisor as Production Supervisor
    participant GPU as GPU Resource Manager
    participant Blender as Blender 5.3 Worker
    participant Comfy as ComfyUI (SDXL / Wan)
    participant Audio as Audio & Voice Worker
    participant Editor as AI Editing Director
    participant FFmpeg as FFmpeg QC Engine
    participant DB as SQLite WAL DB

    User->>UI: Submit Creative Brief & Title
    UI->>Supervisor: POST /api/studio/create
    Supervisor->>DB: Persist Project & Production Bible
    Supervisor->>DB: Persist Storyboard Shot Beats
    
    Supervisor->>GPU: Acquire Lease (Blender 3D)
    GPU-->>Supervisor: Lease Granted
    Supervisor->>Blender: Render 3D Topographic Scene
    Blender-->>Supervisor: blender_shot.mp4
    Supervisor->>GPU: Release Lease
    
    Supervisor->>GPU: Acquire Lease (ComfyUI Visual)
    GPU-->>Supervisor: Lease Granted
    Supervisor->>Comfy: Generate SDXL Stills & Wan Motion
    Comfy-->>Supervisor: still_shot.png & motion.mp4
    Supervisor->>GPU: Release Lease
    
    Supervisor->>Audio: Generate Neural Narration & Master Soundtrack
    Audio-->>Supervisor: soundtrack.aac (EBU R128 Ducked)
    
    Supervisor->>Editor: Compile Timeline & Transition Grammar
    Editor-->>Supervisor: Timeline Manifest + FCPXML + EDL
    
    Supervisor->>FFmpeg: Assemble Final 1080p Master & Run QC
    FFmpeg-->>Supervisor: final_master.mp4 & QC Report
    Supervisor->>DB: Record QC Metrics & Mark Completed
    Supervisor-->>UI: Broadcast Completed Status & Playback Link
    UI-->>User: In-Browser 1080p Playback & Download Links
```
