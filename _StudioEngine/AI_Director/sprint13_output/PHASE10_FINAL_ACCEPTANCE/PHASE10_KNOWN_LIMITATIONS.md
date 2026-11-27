# Known Limitations — Phase 10 (Final)

## Environment
- cv2 (OpenCV) not installed — 2 test files cannot be collected (6 tests)
- librosa not installed — 1 test fails
- These are optional dependencies, not core requirements
- No dependencies installed to inflate pass counts

## DaVinci Resolve
- Edition remains UNKNOWN (conservative detection)
- No in-process scripting (native ABI risk)
- Only FCPXML/EDL/OTIO interchange available
- Manual Resolve import not verified

## ComfyUI
- Limited to SDXL Base 1.0 (8GB VRAM)
- No Flux or SD 1.5 models
- No automatic model downloading
- ComfyUI must be running for functionality

## Audio
- Only 1 of 15 source clips has audio
- Final Phase 9 video has no audio track
- Background music not available in test environment

## Source Media
- Test/demo clips (small file sizes, 9-43KB)
- No professional mountain journey footage
- All clips 1920x1080, 30fps, H.264

## Creative Quality
- Source material is synthetic test footage
- Visual quality limited by test clip encoding
- Creative assessment is automated, not human-reviewed
- Story constructed from available clips

## Performance
- No automated performance regression testing
- Memory leak detection manual only
- No stress testing under extreme load

## Security
- No penetration testing performed
- No automated vulnerability scanning
- Single-user environment (no multi-user auth)

## Testing
- Tests are environment-dependent
- Resolve/ComfyUI/Ollama must be running
- No load testing performed
- No CI/CD pipeline integration
