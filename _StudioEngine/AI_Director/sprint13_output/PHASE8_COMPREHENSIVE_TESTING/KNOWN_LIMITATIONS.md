# Known Limitations — Phase 8

## Environment
- cv2 (OpenCV) not installed — 2 test files cannot be collected
- librosa not installed — 1 test fails
- These are optional dependencies, not core requirements

## Testing
- No actual Resolve round-trip testing (interchange only)
- No actual rendered video in test suite (FFmpeg commands verified)
- ComfyUI limited to SDXL (8GB VRAM)
- No load testing performed

## Performance
- No automated performance regression testing
- Memory leak detection manual only
- No stress testing under extreme load

## Security
- No penetration testing performed
- No automated vulnerability scanning
- Single-user environment (no multi-user auth)

## Integration
- ComfyUI must be running for ComfyUI tests
- Ollama must be running for AI Director tests
- Resolve must be running for Resolve tests
- Tests are environment-dependent
