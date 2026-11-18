# FRAME STUDIO — Local Creative Production Engine

Dashboard: http://127.0.0.1:8777
ComfyUI: http://127.0.0.1:8188
Studio workspace: C:\davinci ai\_VideoProductionStudio\_StudioEngine\workspace

## Host
Windows 11 · AMD Ryzen 9 8940HX · NVIDIA RTX 5070 Laptop GPU (8 GB VRAM) · 24 GB RAM.
DaVinci Resolve 19.1.3.7 and FFmpeg/FFprobe 9.0.2 are already installed.
Original sources and the old 17 edited MP4 deliverables remain intact.

## Installed and verified
- ComfyUI 0.45.0 in isolated Python 3.12 environment with PyTorch 2.14.1 + CUDA 13.0.
- Official ComfyUI Manager, VideoHelperSuite and KJNodes GitHub repositories cloned.
- ComfyUI API running locally; VideoHelperSuite video loading/combine nodes confirmed by object_info.
- Separate studio_venv with PySceneDetect, faster-whisper, OpenCV, HEIC/HEIF, FastAPI/Uvicorn, Pillow and analysis packages.
- Ollama qwen3.5:4b image understanding tested with a real HEIC-derived photo; visual model runs via CPU in this setup, so keep scene vision batches small.
- Real-ESRGAN NCNN/Vulkan installed; RTX 5070 GPU 1 successfully completed a 2x upscale test.
- Eight FRAME Studio agent skills in the local CoWork OS skills folder.
- Studio MCP server and example stdio registration JSON provided.

## Model downloads
Wan 2.2 TI2V-5B, Wan 2.2 VAE and UMT5 FP8 text encoder are downloading into the official ComfyUI model folders. They are not ready until all three files pass size and model-load checks.
SDXL 1.0 base checkpoint is also downloading to models\checkpoints for still-image generation. It is not ready until complete and ComfyUI can load it.

## Engine features
- FFprobe media inventory, colour metadata, clip durations and codecs.
- PySceneDetect shot/scene detection and representative keyframes.
- Photo/HEIC metadata and contact sheets.
- Qwen3.5 vision descriptions.
- Five editorial directions and proposal-only EDL generation.
- faster-whisper CPU transcription, JSON transcripts and SRT captions.
- Real-ESRGAN photo upscaling to separate, derived output files.
- ComfyUI generative media lane.
- Technical QC: FFprobe, black-frame, silence and decode checks.
- Dashboard and local MCP server.

## Safe production workflow
1. Analyse the source folder.
2. Review the generated scenes/contact sheet.
3. Describe a small, representative scene batch with Qwen3.5 4B.
4. Generate documentary, adventure, emotional, luxury and fast-cut EDL proposals.
5. Approve an EDL before any NLE change.
6. Back up and duplicate the Resolve project; use one Resolve MCP write owner.
7. Generate approved ComfyUI assets, marking them as synthetic.
8. Finish in Resolve Color, Fusion and Fairlight.
9. Validate every export and manually review beginning, middle, end and transitions.

## Hardware scheduling
Only one large GPU workload at a time. Qwen vision, Wan generation, SDXL generation, Real-ESRGAN and Resolve GPU-heavy finishing should not run concurrently. Keep ComfyUI low-VRAM and use short test clips first.

## Existing Resolve MCP
The community davinci-resolve-mcp 5.2.11 repository is already installed locally. FRAME Studio does not claim that it has been registered in CoWork OS or connected to a live Resolve session. The new MCP config example is in FRAME_STUDIO_MCP_CONFIG.json.

## Non-destructive rules
Source media, existing projects, exports, LUTs and Ollama model files are preserved. Derived assets and reports are stored under this workspace. No source deletion, NLE project overwrite, cloud upload, paid API call or publishing is performed automatically.
