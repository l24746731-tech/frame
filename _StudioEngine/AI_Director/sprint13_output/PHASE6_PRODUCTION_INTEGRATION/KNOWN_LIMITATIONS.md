# Known Limitations — Phase 6

## ComfyUI
- ComfyUI is NOT installed on this system
- AI image generation not available
- All ComfyUI tasks marked as unsupported

## DaVinci Resolve
- In-process scripting NOT safe (native ABI risk)
- Only FCPXML/EDL/OTIO interchange available
- Edition detection returns UNKNOWN (conservative)
- No Studio-only features assumed available

## FFmpeg
- Hardware encoding requires NVENC-capable GPU
- CPU fallback always available
- Complex transitions may require manual Resolve refinement

## General
- No actual rendered video in this audit phase
- Preview generation requires FFmpeg execution
- Timeline is data structure, not rendered media
- User approval mandatory before final export
