# Known Limitations - Phase 3 Asset Intelligence Engine

## Overview
This document outlines the known limitations of the Phase 3 implementation. These are intentional design decisions or areas for future improvement.

## Media Discovery Limitations
- **No symbolic link following**: `follow_symlinks=False` by default to prevent unsafe path traversal
- **Depth limiting**: `max_depth` parameter supported but not always used
- **Large directory performance**: Scans entire directory tree; no filtering by file size or recency
- **Unsupported format handling**: All non-standard extensions classified as "unsupported" without content inspection

## Metadata Extraction Limitations
- **FFprobe-only**: No vision model integration in Phase 3
- **No audio content analysis**: Technical metadata only (no speech detection, content classification)
- **Limited image support**: Basic format/metadata only; no EXIF, color profile, or dimension validation beyond FFprobe capabilities
- **Failure on non-media files**: Expected behavior; returns `analysis_status: failed` for non-supported files
- **No HDR/color space analysis**: Basic pixel format only; no wide gamut or HDR metadata

## Scene Detection Limitations
- **Basic FFprobe approach**: No actual frame differencing or ML-based detection
- **Whole-video fallback**: When scene detection cannot extract boundaries, returns entire video as single scene
- **No threshold tuning UI**: Default threshold of 25.0; user configuration supported but not exposed in UI
- **No keyframe selection optimization**: Simple interval-based extraction; no content-aware frame selection
- **Performance**: O(n) in video duration; not optimized for long-form content

## Frame Extraction Limitations
- **Fixed thumbnail size**: 320x240; not configurable per-asset
- **Limited frame count**: Max 50 frames per video (configurable via `MAX_KEY_FRAMES_TOTAL`)
- **No content-aware selection**: Interval-based, not scene-aware (unless scene detection enabled)
- **No thumbnail caching**: Each run re-extracts frames
- **File format**: JPEG only (quality q=2)

## Asset Catalogue Limitations
- **In-memory focus**: Catalogue built in memory; persistent storage via JSON
- **No delta synchronization**: Full rebuild recommended for significant changes
- **No concurrency support**: Single-threaded operations
- **Limited query functions**: Basic filtering by type and status only
- **No search/indexing**: Asset ID-based lookup only; no content search

## Model/Analysis Limitations
- **`model_analysis_available` always False**: Enforces transparency but means no semantic claims
- **No automatic model downloads**: Models must be available separately
- **No CLAP/audio-LLM integration**: Disabled unless explicitly configured
- **No semantic content description**: All fields purely technical
- **Graceful degradation**: Falls back to metadata-only when models unavailable (correct behavior)

## Integration Limitations
- **AI Director connection**: Data contracts defined but not fully connected to live AI Director pipeline
- **No progressive analysis**: Asset intelligence runs as complete batch, not progressive/stepwise
- **No real-time preview**: No live preview of extracted frames or contact sheets
- **Limited Premiere/DaVinci integration**: Standalone module; not integrated into NLE workflows

## Planned Improvements (Future Phases)
### Phase 4
- Disk caching for FFprobe results
- Parallel metadata extraction
- Progress tracking for large builds
- Enhanced incremental analysis

### Phase 5
- Vision model integration (Qwen3.5, CLAP)
- Semantic content description
- `model_analysis_available` flag condition setting
- AI Director pipeline connection

### Phase 6+
- Real-time preview of extracted media
- Premiere/DaVinci NLE integration
- Distributed processing for large libraries
- Advanced scene detection with ML models
- Frame thumbnail caching with TTL