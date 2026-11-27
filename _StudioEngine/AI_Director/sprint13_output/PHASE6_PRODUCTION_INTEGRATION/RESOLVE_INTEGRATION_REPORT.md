# Resolve Integration Report — Phase 6

## Status: VERIFIED (Interchange Only)

### Available
- Resolve is installed and running (v19.1.3.7)
- FCPXML 1.8 export available
- CMX 3600 EDL export available
- OTIO export available

### Not Available (Safe Mode)
- In-process scripting (native ABI risk)
- Direct timeline manipulation via Python
- Fusion compositions
- Fairlight audio

### Approach
- Use FCPXML/EDL/OTIO interchange for Resolve import
- User imports exported files into Resolve manually
- No in-process scripting attempted (safety first)

### Evidence
- `src/aidirector/studio/resolve_integration.py` — existing integration
- `resolve_capabilities.py` — capability registry
- `resolve_edition.py` — conservative edition detection (returns UNKNOWN)
