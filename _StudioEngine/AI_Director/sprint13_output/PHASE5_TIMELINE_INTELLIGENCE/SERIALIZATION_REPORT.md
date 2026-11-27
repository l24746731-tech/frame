# Serialization Report — Phase 5

## Strategy

All timeline objects use pydantic BaseModels with consistent serialization:

- `model_dump()` for dict conversion
- `model_dump_json()` for JSON string conversion
- `model_validate()` for deserialization

## EffectPlacement Serialization

EffectPlacement objects are serialized via `model_dump()` in export functions:

```python
"effects": [e.model_dump() if hasattr(e, "model_dump") else e for e in timeline.effects]
```

## AudioPlacement Serialization

AudioPlacement objects are serialized via `model_dump()` or passed as dicts.

## Round-trip Support

- Timeline JSON export → JSON parse → Timeline reconstruction supported
- EffectPlacement parameters, status, and timing preserved
- Audio placement track_id, audio_type, source_path preserved

## Validation

All serialized output passes JSON validation (`json.loads()` succeeds).
No unserializable objects remain in the output.
