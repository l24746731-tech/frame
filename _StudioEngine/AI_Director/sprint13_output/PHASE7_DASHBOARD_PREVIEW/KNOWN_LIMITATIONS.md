# Known Limitations — Phase 7

## Dashboard
- Existing vanilla HTML/CSS/JS architecture (no React/Vue)
- Dashboard is a single-page application
- Limited to browser-based rendering

## Preview Player
- Requires backend media serving (no direct filesystem access)
- Large files may require proxy/segmented delivery
- No native video editing (inspection only)

## ComfyUI
- ComfyUI must be running for ComfyUI Studio panel
- No automatic model downloading
- VRAM limited to 8GB (SDXL only, no SD 1.5 or Flux)

## Performance
- Large asset libraries may cause slow initial load
- Thumbnail generation is synchronous
- No offline mode for dashboard

## Security
- ComfyUI backend not exposed to arbitrary clients
- Media paths validated server-side
- No authentication on local dashboard (single-user)
