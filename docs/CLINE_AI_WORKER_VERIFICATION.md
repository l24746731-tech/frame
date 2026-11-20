# FRAME STUDIO — AI WORKER VERIFICATION

**Document ID:** `CLINE-AI-WORKER-VERIFICATION-2026-11-20`  
**Audit Basis:** Static code inspection + artifact inventory + runtime port checks. No worker was executed end-to-end during this audit (read-only mode).  
**Conventions:** Genuine AI inference = model weights actually executed (ComfyUI SDXL, Blender 3D render, edge-tts neural). Simulated = FFmpeg effects, hardcoded values, procedural gradients.

---

## A. ComfyUI / Image Generation (VisualGenerationWorker)

**File:** `_StudioEngine/AI_Director/src/aidirector/studio/workers/visual_worker.py`

### Implementation exists?
Yes. `VisualGenerationWorker.generate_still()` submits an SDXL prompt graph to ComfyUI `http://127.0.0.1:8188/prompt`, polls `/history/{prompt_id}`, and retrieves the saved image.

### Real connection to ComfyUI?
ComfyUI is running on port 8188 (verified via TCP). The worker probes `/system_stats` before submitting. Connection code is real (urllib.request).

### Model availability?
### Seed handling?
`seed = seed or secrets.randbelow(2**32)` — random seed if not supplied. Passed to KSampler.

### GPU resource allocation?
Acquires `GPUResourceManager` lease (`visual_still`, required_vram_mb=4096) before generation.

### Image generation completion?
Polls ComfyUI `/history/{prompt_id}` up to `timeout` (120s). Extracts filename from history output and copies to output dir.

### Actual output file existence?
4 still PNGs exist in `Morning/06_Photo_Stills/Generated/`:
- `still_shot_prj_ce_2_2_2393532722.png` (1.3 MB)
- `still_shot_prj_ce_3_3_init_918964269.png` (1.3 MB)
- `still_shot_prj_ce_4_4_250203426.png` (1.1 MB)
- `still_shot_prj_ce_6_6_1425570980.png` (1.1 MB)

### Image validity / quality?
Cannot visually verify (no image analysis performed). File sizes consistent with 1280x720 PNGs.

### Error / timeout handling?
**CRITICAL GAP:** `_generate_cinematic_fallback()` creates a Pillow procedural gradient image (atmospheric sky + mountains) when ComfyUI is unavailable, slow, or fails. This is a **mocked/simulated output** silently substituted for a failed AI generation. The caller receives a valid image path with no indication it was procedurally drawn rather than AI-generated. This masks ComfyUI outages.

### Classification: PARTIAL
Real ComfyUI SDXL integration exists and produced 4 stills. BUT: (1) resolution silently downscaled to 1280x720; (2) procedural-gradient fallback masks failures as successes.

---

## B. AI Video Generation (AIVideoWorker)

**File:** `_StudioEngine/AI_Director/src/aidirector/studio/workers/video_worker.py`

### Does it use actual AI video inference (Wan 2.2)?
**NO.** Despite the class docstring and integration docs claiming "ComfyUI Wan 2.2 TI2V", `generate_moving_video()` **never submits a workflow to ComfyUI**. The comment "If ComfyUI is up and Wan 2.2 model files are intact, attempt Wan 2.2 generation" is not backed by any ComfyUI API call in the method body.

### What does it actually do?
- If `initial_image_path` exists → `render_camera_motion_clip()` — FFmpeg `zoompan` over a still image = **2.5D image animation** (slow zoom in/out, pan right, crane up).

---

## C. Blender 3D Worker (Blender3DWorker)

**File:** `_StudioEngine/AI_Director/src/aidirector/studio/workers/blender_worker.py`

### Correct Blender executable?
`BLENDER_EXE = C:\Program Files\Blender Foundation\Blender 5.3\blender.exe` — confirmed exists on disk.

### Python script execution?
Generates a temporary `.py` Blender script and runs `blender -b --python-exit-code 1 -P script.py` via `asyncio.create_subprocess_exec` with timeout. Real subprocess execution.

### Scene creation / actual 3D geometry?
Script creates: ground plane (mesh.primitive_plane_add), 20 topographic contour curves (3D splines with bevel), orthographic camera, 3D text objects (title/subtitle), emissive materials. Genuine bpy scene graph.

### Materials and lighting?
Emissive shaders via ShaderNodeEmission; world background color set. Real material nodes.

### Camera positioning and animation?
Orthographic camera at (0,0,18); `ortho_scale` keyframed 18→19.5→16.5 (camera dolly/zoom). Contour objects scale-keyframed. Text objects scale-keyframed.

### Frame rendering?
`bpy.ops.render.render(animation=True)` renders `total_frames` PNGs to temp dir, then FFmpeg assembles to MP4.

### GPU / OptiX?
Script does not explicitly set EEVEE/OptiX or GPU device; relies on Blender defaults. `gpu_manager.acquire_lease("blender_3d", required_vram_mb=3072)` wraps it.

### Video output integrity?
3 blender MP4s exist:
- `blender_shot_prj_7c_1_1.mp4` (2.7 MB) — another project
- `blender_shot_prj_ce_1_1.mp4` (2.8 MB) — Shot 1
- `blender_shot_prj_ce_5_5.mp4` (3.5 MB) — Shot 5

### Genuine 3D vs flat image?
Genuine 3D geometry and camera animation. However, output is **stylized topographic cartography** (orthographic rings), not photorealistic 3D. Not "flat images presented as 3D" — it is real 3D, but limited artistic scope.

### Classification: PARTIAL
Real Blender 3D rendering works. Limitations: hardcoded Blender path; stylized (non-photorealistic) output; no explicit GPU renderer selection; output not verified for corrupted frames.

---

## D. Audio and Voice Worker (AudioAndVoiceWorker)

**File:** `_StudioEngine/AI_Director/src/aidirector/studio/workers/audio_worker.py`

### Real neural voice generation?
Yes. `edge_tts.Communicate(text, voice="en-US-ChristopherNeural", rate, pitch).save()` — real Microsoft Edge neural TTS. No fallback.

### TTS engine & voice selection?
`edge_tts` engine; voice `en-US-ChristopherNeural` hardcoded in constructor (configurable param).

### Narration accuracy?
TTS reads the provided narration text verbatim. Pronunciation is handled by edge_tts (not independently verified).

### Audio timing?
Narration segments placed at `accum_time + 0.4s` offset in supervisor. No forced alignment to video; timing is approximate.

### Music integration?
`select_background_music()` picks first available track from a preferred list in `Morning/07_Music_SFX_Voice/Music`; falls back to any MP3; raises `FileNotFoundError` if none.

### Voice/music balance?
`build_soundtrack()` mixes BGM at `volume=0.28` with narration at `volume=1.0` via FFmpeg `amix`.

### Sidechain ducking?
The docstring promises "sidechain ducking," but the implementation is a **static volume envelope** (BGM at 0.28), not true sidechain compression keyed to voice. Ducking is not dynamic.

### Loudness normalization?

---

## F. DaVinci Resolve Integration

**File:** `_StudioEngine/AI_Director/src/aidirector/studio/resolve_integration.py`

### Installed Resolve version?
Resolve.exe confirmed at `C:\Program Files\Blackmagic Design\DaVinci Resolve\Resolve.exe`. Version string `19.1.3.7` hardcoded (not actually queried).

### Script API availability?
`probe_resolve_status()` checks for running `Resolve` process via PowerShell `Get-Process`, then attempts `import DaVinciResolveScript` and `dvr.scriptapp("Resolve")`. At acceptance time, `process_running: false`, `scripting_api_active: false`.

### Python integration compatibility?
Only when Resolve is actively running and the scripting module path exists. Not currently active.

### FCPXML validity?
`export_fcpxml_timeline()` generates FCPXML 1.8 with resources, assets, sequence, spine. Valid structure; references exact media file URIs.

### EDL validity?
`export_cmx3600_edl()` generates CMX 3600 with TITLE, FCM NON-DROP FRAME, clip entries with timecode. Valid structure.

### Timeline import compatibility?
Files are generated; import into Resolve not tested (Resolve not running).

### Media path correctness?
Assets use `p.as_uri()` (file:// URIs) in FCPXML.

### Actual timeline creation/injection?
**NO.** The integration only generates interchange files and probes/launches Resolve. It does not create a timeline, import media, or render within Resolve. "Direct Scripting / MCP Automation" is conditional on Resolve running.

### Classification: PARTIAL
Interchange file generation is real and files exist on disk. Direct Resolve control is not implemented/active. Generating an interchange file ≠ controlling Resolve.

---

## G. FFmpeg Assembly & QC Worker

**File:** `_StudioEngine/AI_Director/src/aidirector/studio/qc_worker.py`

### Assembly?
`assemble_final_video()` writes a FFmpeg concat list, runs `ffmpeg -f concat` with `scale=1920:1080:flags=lanczos,format=yuv420p`, muxes AAC 256k audio, `-shortest`. Real FFmpeg assembly. **However, the final master MP4 for Shillong Mists does not exist on disk**, so this stage either did not run to completion or its output was removed.

### QC?
`run_automated_qc()` uses ffprobe for duration/resolution/fps/codecs; FFmpeg `loudnorm` for LUFS/peak; checks black frames, resolution, codecs, duration window. Real technical checks.

### Hardcoded QC fields?
`frozen_frame_count = 0` and `audio_clipping_events = 0` are hardcoded literals, not measured. `blackdetect` scanning claimed but not visibly invoked for the count.

### Classification: PARTIAL
Real FFmpeg assembly and ffprobe-based QC. Limitations: some QC metrics hardcoded to zero; final master assembly not verifiable (output file missing).

---

## WORKER SUMMARY MATRIX

| Worker | Genuine AI? | Real output produced? | Connected to Director? | Classification |
|---|---|---|---|---|
| ComfyUI Visual (SDXL) | Yes (SDXL) | 4 stills | Yes | PARTIAL |
| AI Video (Wan 2.2 claim) | **No** (2.5D/synthetic) | 1 synthetic clip + 3 zoompan clips | Yes | MOCKED |
| Blender 3D | Yes (3D render) | 3 blender MP4s | Yes | PARTIAL |
| Audio / Voice | Yes (edge-tts neural) | Soundtrack AAC | Yes | PASS |
| AI Editing Director | **No** (hardcoded rules) | Timeline manifest JSON | Yes | MOCKED |
| FFmpeg Assembly & QC | No (FFmpeg, not AI) | QC report (master missing) | Yes | PARTIAL |
| DaVinci Resolve | No (interchange only) | FCPXML + EDL files | Yes | PARTIAL |

FFmpeg `loudnorm=I=-14:LRA=7:TP=-1.0` (EBU R128) applied. Real.

### True peak?
`loudnorm TP=-1.0` targets -1.0 dBFS true peak.

### Audio/video synchronization?
No A/V sync verification. Narration start offsets are fixed (0.4s), not measured against actual audio duration or video cuts.

### Classification: PASS
Real neural TTS, real FFmpeg mixing, real loudness normalization. Limitations: static (not dynamic sidechain) ducking; no A/V sync verification; music directory dependency.

---

## E. AI Editing Director (AIEditingDirector)

**File:** `_StudioEngine/AI_Director/src/aidirector/studio/editing_director.py`

### Genuine editing decisions?
No. `compile_timeline()` applies hardcoded rules:
- First shot: `fade_from_black`; last: `dip_to_black`.
- Crossfade if either adjacent shot is `blender_3d`, else `cut`.
- Pacing weights hardcoded (0.6 first, 0.85 mid, 0.5 last).
- `continuity_score = 0.94` is a **hardcoded literal** — not computed from any content analysis.

### Shot order, duration, pacing, transitions?
Taken directly from input shots (which themselves come from the hardcoded Creative Planner). No independent re-ordering or re-timing based on narrative analysis.

### Scene continuity / narrative progression?
Not evaluated. Continuity score is fabricated.

### Audio synchronization?
Narration offset fixed at 0.5s after cut. No alignment to actual audio duration.

### Classification: MOCKED (deterministic rules, not AI)
Editing decisions come from hardcoded rules, not actual planning logic or content analysis.

- Else → `render_synthetic_motion_clip()` — FFmpeg `lavfi` `nullsrc` + `geq` procedural noise = **synthetic moving texture**, not AI video.

### Genuine moving video?
No. Shot 3's `clip_shot_prj_ce_3_3.mp4` (1.7 MB) was produced by the synthetic-noise path. No Wan 2.2 latent video diffusion occurred.

### Duration / FPS / resolution correct?
FFmpeg commands set `-t duration`, `-r fps`, `-s 1920x1080`, `libx264`, `yuv420p`. Technically well-formed MP4s, but content is 2.5D/synthetic, not AI-generated motion.

### Motion coherent?
2.5D zoompan is geometrically coherent but is image animation, not video synthesis. Synthetic noise is coherent procedural texture, not scene motion.

### Failure detection?
No ComfyUI call = no ComfyUI failure to detect. FFmpeg `subprocess.check_call` raises on non-zero exit.

### Classification: MOCKED (2.5D simulation misrepresented as AI video)
The worker does not perform AI video generation. Wan 2.2 TI2V is claimed but not implemented. Genuine AI video must be added via ComfyUI Wan 2.2 workflow submission.

Wan 2.2 model files exist (~16.9 GB): `wan2.2_ti2v_5B_fp16.safetensors` (9.31 GB), `wan2.2_vae.safetensors` (1.31 GB), `umt5_xxl_fp8_e4m3fn_scaled.safetensors` (6.27 GB). SDXL checkpoint `sd_xl_base_1.0.safetensors` (6.93 GB) claimed in docs but path under `checkpoints/` not independently listed. ComfyUI custom nodes installed: Impact-Pack, KJNodes, Manager, VideoHelperSuite, controlnet_aux, IPAdapter_plus, Nvidia_VFX_Nodes.

### Workflow correctness?
`_build_sdxl_graph()` constructs a 9-node graph: CheckpointLoaderSimple → CLIPTextEncode (pos/neg) → EmptyLatentImage → KSampler (Euler, normal, denoise 1.0) → VAEDecode → SaveImage. Resolution clamped to 1280x720 (SDXL aspect bucket), not the requested 1920x1080.

### Prompt / negative prompt delivery?
Yes — prompt and negative_prompt passed to CLIPTextEncode nodes 6 and 7.

### Resolution / aspect ratio?
Requested width/height are `min(width,1280)` / `min(height,720)`. A request for 1920x1080 becomes 1280x720. Downscale is not disclosed to caller.
