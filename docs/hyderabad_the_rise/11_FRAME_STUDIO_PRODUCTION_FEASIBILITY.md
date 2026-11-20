# HYDERABAD: THE RISE — FRAME STUDIO PRODUCTION FEASIBILITY ASSESSMENT

---

## 1. PRODUCTION OVERVIEW

- **Project Title**: HYDERABAD: THE RISE
- **Format**: Five-Minute Grand Cinematic Trailer & Extended Narrative Showcase
- **Target Duration**: 300.0 Seconds (5 Minutes)
- **Target Video Standard**: 1920x1080 (Full HD) @ 24.0 fps | H.264 High Profile (yuv420p)
- **Target Audio Standard**: 48.0 kHz 24-bit Stereo AAC @ 320 kbps | Integrated Loudness: -14.0 LUFS (±1.0 LUFS) | True Peak < -1.0 dBFS
- **Target Interchange Deliverables**: Final Master MP4, FCPXML (DaVinci Resolve / Premiere Pro), CMX3600 EDL, Automated QC Compliance Certificate

---

## 2. SHOT ARCHITECTURE & ENGINE ALLOCATION (300 SECONDS / 45 SHOTS)

To achieve a true Hollywood-grade commercial production on the RTX 5070 8 GB VRAM envelope, the 45 shots are strategically allocated across the three verified generation pipelines:

```
Total Shots: 45 | Average Shot Length: 6.6 Seconds
-----------------------------------------------------------------------------------
1. BLENDER 3D (OptiX Ray-Tracing)       : 10 Shots (22%) — Grand architecture, 3D titles, drone sweeps
2. WAN 2.2 TI2V 5B (FP8 Diffusion)      : 20 Shots (45%) — Moving character action, fluid rain, vehicles
3. SDXL + 2.5D CAMERA MOTION (Fallback) : 15 Shots (33%) — Intimate close-ups, environmental plates
```

### Visual Engine Responsibilities

| Visual Engine | Production Role | Hardware & Execution Parameters |
| :--- | :--- | :--- |
| **Blender 3D (Cycles OptiX)** | Grand architectural environments: Charminar dawn flyover, Durgam Cheruvu bridge, 3D metallic title genesis, container crane collisions. | Background CLI render via `blender -b -P`; Cycles OptiX ray-tracing; 128 samples + OpenImageDenoise; VRAM peak: ~3.2 GB. |
| **Wan 2.2 TI2V 5B (ComfyUI)** | Kinetic narrative shots: Rudra stepping off the bus in rain, Surma’s truck ambush, close-quarters combat strikes, beedi smoke dissipation. | ComfyUI low-vram execution; `fp8_e4m3fn` UNET quantisation; 640x384 native 17 frames conformed to 1080p24 via lanczos & frame interpolation; VRAM peak: ~7.76 GB. |
| **SDXL Base 1.0 (ComfyUI)** | Photorealistic portrait plates, character introductions (Nawab, Goud, Samyuktha, The Emperor), still-life textures. | SDXL 1024x1024 native, FP16 VAE decode; VRAM peak: ~5.4 GB. |
| **2.5D Camera Motion** | Strictly reserved as an emergency fallback if Wan 2.2 diffusion fails or for specific subtle Ken Burns documentary plates. | FFmpeg `zoompan` affine transformation; CPU/FFmpeg execution; 0 GB VRAM. |

---

## 3. HARDWARE BUDGETING & GPU RESOURCE SAFETY

### The 8,151 MB VRAM Challenge
The NVIDIA GeForce RTX 5070 Laptop GPU possesses 8,151 MB of dedicated GDDR6 VRAM.
- Wan 2.2 5B FP8 diffusion peaks at **7,766 MB** (~95.2% of total VRAM).
- Blender Cycles OptiX peaks at **3,200 MB** (~39.2% of total VRAM).
- **CRITICAL RULE**: Running ComfyUI diffusion and Blender background rendering simultaneously will trigger an immediate, fatal CUDA Out-Of-Memory (OOM) crash.

### Serialization Strategy via `GPUResourceManager`
1. Every heavy visual task must acquire an exclusive GPU lease from `GPUResourceManager`.
2. When Wan 2.2 executes, Blender renders are placed into a FIFO queue.
3. After ComfyUI completes diffusion, model weights are unloaded or put into low-VRAM sleep before the Blender lease is granted.
4. Active lease timeouts are enforced at 180 seconds to prevent deadlocks.

---

## 4. AUDIO & NARRATION SYNTHESIS PIPELINE

1. **Bilingual Narration & Dialogue**:
   - Primary: Deep, authoritative baritone for Rudra and the Narrator.
   - Secondary: Cultured, quiet, aristocratic cadence for The Emperor.
   - Tertiary: Urgent, passionate female voice for Samyuktha Rao.
   - Audio segments generated through the audio worker, conformed to 48 kHz, and gated with background noise reduction.
2. **Dynamic Sound Mixing**:
   - Music stems (Deccani *Dappu* drums, orchestral brass, distorted 8-string guitars) ducked automatically by -9 dB whenever voiceover or key dialogues occur.
   - Low-end sub-bass transients aligned with action impacts and title reveals.
3. **Automated EBU R128 Loudness Normalization**:
   - Target: -14 LUFS integrated, -1.0 dB True Peak, zero audio clipping.

---

## 5. PHASE 1 PRODUCTION READINESS AUDIT

| Subsystem / Requirement | Status | Verification Evidence / Reference |
| :--- | :--- | :--- |
| **1. AI Director Central Engine** | **VERIFIED READY** | Running on `127.0.0.1:8484`; REST API and telemetry active; Task-779 daemon. |
| **2. ComfyUI Server** | **VERIFIED READY** | Running on `127.0.0.1:8188`; Task-192 daemon; lowvram mode enabled. |
| **3. Wan 2.2 TI2V 5B Model Weights** | **VERIFIED READY** | Installed: `wan2.2_ti2v_5B_fp16.safetensors` (9.31 GB), `umt5_xxl_fp8` (6.27 GB), `wan2.2_vae` (1.31 GB). |
| **4. Wan 2.2 AI Video Routing** | **VERIFIED READY** | Commit `93d259a`; verified 24.53s generation, 7,766 MB peak VRAM, 0 OOM; provenance metadata working. |
| **5. Blender 3D Engine** | **VERIFIED READY** | Blender 5.3.0 installed; OptiX GPU acceleration verified in prior test runs. |
| **6. SQLite WAL State Database** | **VERIFIED READY** | `media_memory.sqlite3` migrated with `actual_method` and `metadata_json` columns. |
| **7. 208-Test Regression Suite** | **VERIFIED READY** | 208 passed, 0 failed in 25.51s (100% pass rate). |
| **8. Creative Pre-Production Bibles** | **COMPLETED** | Story concept, synopsis, character bible, world-building, scene breakdown, screenplay, dialogues, and action notes generated. |
| **9. Human Creative Approval** | **PENDING** | **Awaiting user approval** of screenplay, character bibles, and production plan before generating representative Phase 3 sequence. |

---

## 6. PRODUCTION ROADMAP & NEXT GATES

```
[CURRENT STEP: PHASE 1]
- Complete Screenplay & Creative Bibles Delivered (Done)
- Production Readiness Audited (Done)
- USER CREATIVE APPROVAL REQUIRED (Gate 1)
           |
           v
[PHASE 2: PRE-PRODUCTION STAGING]
- Prepare Character LoRA/Prompt Anchors & Negative Embeddings
- Configure Blender 3D Scene Assets (Charminar mesh, 3D titles, freight terminal)
- Generate Staging Reference Boards
           |
           v
[PHASE 3: REPRESENTATIVE SEQUENCE TEST (GATE 2)]
- Generate Shot A: Wan 2.2 AI Video (Rudra MGBS rain entrance)
- Generate Shot B: Blender 3D OptiX Render (Charminar & 3D Title Genesis)
- Submit to User for Visual & Audio Sign-Off
           |
           v
[PHASE 4: FULL BATCH PRODUCTION]
- Produce Remaining 43 Shots in Serialized Batches
- Continuous Provenance & VRAM Logging
           |
           v
[PHASE 5: TIMELINE ASSEMBLY & CONFORMING]
- Multi-track FFmpeg Assembly, Color Conforming, Titles, Sound Mixing
           |
           v
[PHASE 6: QUALITY CONTROL & FINAL REPORT]
- Automated EBU R128 Loudness, Black Frame, Vsync QC Check & FCPXML Export
```
