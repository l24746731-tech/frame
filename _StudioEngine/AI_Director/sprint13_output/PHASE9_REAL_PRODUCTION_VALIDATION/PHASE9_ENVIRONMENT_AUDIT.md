# Phase 9A — Environment Audit

## DaVinci Resolve
- Installed: Yes (v19.1.3.7)
- Running: Yes
- Edition: UNKNOWN (conservative detection)
- Scripting: Not safe to import in-process (native ABI risk)
- Interchange: FCPXML 1.8, CMX 3600 EDL, OTIO

## FFmpeg
- Installed: Yes (v9.0.2)
- NVENC: Available (RTX 5070)
- Codecs: H.264, AAC, MP3
- Filters: xfade, drawtext, eq, colorbalance, scale, fps

## ComfyUI
- Installed: Yes (v0.45.0)
- Running: Yes (localhost:8188)
- GPU: RTX 5070 (8.52 GB VRAM)
- Model: SDXL Base 1.0 (6.46 GB)
- Real generation: Verified (512x512 PNG)

## Ollama
- Running: Yes
- Models: qwen3.5:4b (vision), qwen3.5:9b (director), nexus-2b-think

## Resources
- RAM: 24.8 GB total, 3.4 GB available
- Disk: 207.3 GB free
- GPU VRAM: 8.52 GB total, ~1.3 GB free at idle

## Source Media
- 15 video clips in sprint9_output/
- All 1920x1080, 30fps, H.264
- 1 clip with audio (sprint9_demo.mp4)
- Total duration: ~82 seconds
- Test/demo clips (small file sizes)
