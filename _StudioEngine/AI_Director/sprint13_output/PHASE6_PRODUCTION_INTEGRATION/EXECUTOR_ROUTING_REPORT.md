# Executor Routing Report — Phase 6

## Routing Strategy

Capability-aware routing selects the most appropriate executor for each operation:

### DaVinci Resolve
- FCPXML/EDL/OTIO interchange (no in-process scripting)
- Timeline import for manual refinement
- Colour grading (Studio edition only, currently UNKNOWN)

### FFmpeg
- Media trimming, concatenation, transcoding
- Audio mixing, fades, volume automation
- Transitions (xfade filter)
- Colour adjustments (eq, colorbalance filters)
- Title rendering (drawtext filter)
- Subtitle burning
- Overlay composition
- Hardware encoding (NVENC) with CPU fallback

### ComfyUI
- NOT AVAILABLE — no AI image generation
- All ComfyUI tasks marked as unsupported

## Routing Rules

1. Never send operation to unavailable executor
2. Prefer FFmpeg for all media operations (always available)
3. Use Resolve interchange for NLE handoff
4. Skip ComfyUI tasks with documented limitation
5. Record fallback decisions
