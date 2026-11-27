# Export Compatibility Report — Phase 5

## Supported Formats

| Format | Status | Notes |
|--------|--------|-------|
| JSON (Internal) | ✅ Fully Supported | Complete timeline with all metadata, frame-accurate |
| EDL (CMX3600) | ✅ Supported | Via S11 timeline adapter, V1 clips only |
| FCPXML | ✅ Supported | Via S11 timeline adapter, V1 clips only |
| OTIO | ✅ Supported | Via S11 timeline adapter, V1 clips only |

## Frame Accuracy

All exports preserve frame-based timing internally. Conversion to/from seconds and timecode is supported.

## Track Information

- JSON: Full multitrack structure (V1-V4, A1-A5)
- EDL: Single track (V1 only, EDL limitation)
- FCPXML: Single track (V1 only)
- OTIO: Single track (V1 only)

## Source References

All exports preserve source file paths, source_in/source_out times, and segment IDs.

## Known Limitations

1. EDL/FCPXML/OTIO require S11 timeline module (available via `src/aidirector/timeline/`)
2. Multitrack structure is flattened to single track for EDL/FCPXML/OTIO (format limitation)
3. Effect parameters are preserved in JSON only
4. No actual Resolve round-trip testing performed
