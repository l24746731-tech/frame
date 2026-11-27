# Known Limitations — Phase 5

## Export Limitations

1. **EDL/FCPXML/OTIO require S11 module**: Available via `src/aidirector/timeline/`. Import path must include `src/` in PYTHONPATH.
2. **Multitrack flattening**: EDL/FCPXML/OTIO only support single track (V1). Multitrack structure is preserved in JSON only.
3. **No actual Resolve round-trip testing**: Exports are generated but not tested against installed Resolve.

## Serialization Limitations

1. **EffectPlacement objects**: Serialized via `model_dump()` in export functions. Direct JSON serialization of pydantic models requires conversion.
2. **Audio placements**: May be dicts or AudioPlacement objects depending on pipeline stage.

## Validation Limitations

1. **Source duration check**: Source duration is estimated from source_out - source_in, not from actual media probing.
2. **Frame accuracy**: Frame calculations use floating-point seconds, converted to frames via `round()`.

## Architecture Limitations

1. **No actual rendered video**: Timelines are data structures for NLE consumption, not rendered media.
2. **SOURCE_LIMITED**: Insufficient footage reports duration limitation but does not auto-correct.
3. **Branch isolation**: Phase 5 is on `sprint13-ai-director-intelligence` branch, not merged to main.
