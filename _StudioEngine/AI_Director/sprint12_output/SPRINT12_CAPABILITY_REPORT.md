# SPRINT 12 — CAPABILITY REPORT

## Capability Registry Overview

The Capability Registry introduces systematic discovery and validation of Resolve available features, separated by edition type. This replaces ad-hoc capability checks with a structured, evidence-based approach.

## Base Capability Definitions

| Capability | Category | Description | Notes |
|-----------|----------|-------------|-------|
| `transcode` | general | Transcode video between formats/codecs | Requires `ffmpeg` |
| `metadata_inspect` | general | Inspect media metadata (duration, codec, resolution) | Requires `ffprobe` |
| `audio_extract` | general | Extract audio track from video | Requires `ffmpeg` |
| `thumbnail_generate` | general | Generate a thumbnail frame from video | Requires `ffmpeg` |
| `free_edition` | free_edition | Free edition specific operations | Meta-capability |
| `fusion` | studio_edition | Fusion node-based compositing | Fusion presence ≠ Studio licensing |
| `fairlight` | studio_edition | Fairlight audio post-production tools | Studio edition includes full integration |
| `multi_user` | studio_edition | Collaborative project features | Studio edition feature |
| `gpu_acceleration` | hardware_dep | GPU-accelerated decoding/encoding | Requires GPU (`nvidia-smi`) |
| `ai_denoise` | ai_assisted | AI-based noise reduction | Experimental; separate model required |
| `ai_segmentation` | ai_assisted | AI-based scene/shot segmentation | Experimental; not in core pipeline |

## Edition-to-Capability Mapping

### FREE Edition Available Capabilities
| Capability | Available |
|-----------|-----------|
| `transcode` | ✅ |
| `metadata_inspect` | ✅ |
| `audio_extract` | ✅ |
| `thumbnail_generate` | ✅ |
| `fusion` | ❌ |
| `fairlight` | ❌ |
| `multi_user` | ❌ |
| `gpu_acceleration` | ? (hardware-dependent) |
| `ai_denoise` | ⚠ experimental |
| `ai_segmentation` | ⚠ experimental |

### STUDIO Edition Available Capabilities
| Capability | Available |
|-----------|-----------|
| `transcode` | ✅ |
| `metadata_inspect` | ✅ |
| `audio_extract` | ✅ |
| `thumbnail_generate` | ✅ |
| `fusion` | ✅ (but see limitation note) |
| `fairlight` | ✅ |
| `multi_user` | ✅ |
| `gpu_acceleration` | ? (hardware-dependent) |
| `ai_denoise` | ⚠ experimental |
| `ai_segmentation` | ⚠ experimental |

### UNKNOWN Edition Available Capabilities
| Capability | Available |
|-----------|-----------|
| `transcode` | ✅ |
| `metadata_inspect` | ✅ |
| `audio_extract` | ✅ |
| `thumbnail_generate` | ✅ |
| `fusion` | ❌ |
| `fairlight` | ❌ |
| `multi_user` | ❌ |
| `gpu_acceleration` | ? (hardware-dependent) |
| `ai_denoise` | ⚠ experimental |
| `ai_segmentation` | ⚠ experimental |

## Capability Registry API Usage

### `get_resolve_capabilities(edition=None, version=None)`

Returns a complete capability map for the specified edition.

```python
from aidirector.resolve_capabilities import get_resolve_capabilities

# Get STUDIO edition capabilities
caps = get_resolve_capabilities(edition="STUDIO")

# Check if a specific capability is available
print(caps["capabilities"]["fusion"]["edition_available"])  # True

# Get full report
report = get_resolve_capabilities()  # uses default UNKNOWN edition
```

### `check_capability(capability_name, edition=None)`

Returns a result dict with availability evidence:

```python
from aidirector.resolve_capabilities import check_capability

result = check_capability("fusion", edition="STUDIO")
# result == {
#     "available": True,
#     "edition_restricted": False,
#     "evidence": "Capability 'fusion' is available for STUDIO edition."
# }

result = check_capability("fusion", edition="FREE")
# result == {
#     "available": False,
#     "edition_restricted": True,
#     "evidence": "Capability 'fusion' requires STUDIO edition; current edition is FREE."
# }
```

### `validate_production_requirements(plan, edition=None)`

Validates that a production plan's requirements are met against the edition's capabilities:

```python
from aidirector.resolve_capabilities import validate_production_requirements

plan = {"resolution": [1920, 1080], "fps": 30}
result = validate_production_requirements(plan, edition="STUDIO")
# result == {
#     "valid": True,
#     "issues": [],  # no issues
#     "recommendations": []  # no recommendations
# }
```

### Edition-Aware Availability

The registry automatically handles edition restrictions:

```python
from aidirector.resolve_capabilities import get_resolve_capabilities, check_capability

# FREE edition — fusion not available
caps = get_resolve_capabilities(edition="FREE")
print(caps["capabilities"]["fusion"]["edition_available"])  # False

result = check_capability("fusion", edition="FREE")
# result == {
#     "available": False,
#     "edition_restricted": True,
#     "evidence": "Capability 'fusion' requires STUDIO edition; current edition is FREE."
# }

# STUDIO edition — fusion available
caps = get_resolve_capabilities(edition="STUDIO")
print(caps["capabilities"]["fusion"]["edition_available"])  # True

result = check_capability("fusion", edition="STUDIO")
# result == {
#     "available": True,
#     "edition_restricted": False,
#     "evidence": "Capability 'fusion' is available for STUDIO edition."
# }
```

### Production Plan Validation

The `validate_production_requirements()` method checks both edition availability and technical constraints:

```python
from aidirector.resolve_capabilities import validate_production_requirements

# Valid plan — within limits
plan = {"resolution": [1920, 1080], "fps": 30}
result = validate_production_requirements(plan, edition="STUDIO")
# result["valid"] == True
# result["issues"] == []

# Invalid plan — resolution too high
plan = {"resolution": [5000, 5000], "fps": 30}
result = validate_production_requirements(plan, edition="STUDIO")
# result["valid"] == False
# result["issues"] == [
#     {"capability": "resolution", "issue": "Resolution 5000x5000 may be too high for H.264 encoding", "severity": "warning"}
# ]
```

### GPU Detection

The registry includes hardware GPU detection:

```python
registry = CapabilityRegistry(edition="STUDIO")
has_gpu = registry._has_gpu()
# Returns True if nvidia-smi is available and functional
# Returns False if not available or on error
```

This is used by `check_capability()` for capabilities marked with `requires_gpu: True` (currently `gpu_acceleration`).

### Capability Weights and Priorities

When multiple capabilities are checked, the registry maintains:

- **Edition availability** — primary determinant (FREE/STUDIO/UNKNOWN)
- **Hardware requirements** — secondary check (GPU presence)
- **AI capabilities** — marked experimental, never `available: True` without model installation
- **Unknown capabilities** — return `available: False` with clear evidence

### Capability Caching

Results are cached per `CapabilityRegistry` instance to avoid redundant checks:

```python
registry = CapabilityRegistry(edition="STUDIO")

# First check — computes and caches
result1 = registry.check_capability("fusion")

# Second check — returns cached result
result2 = registry.check_capability("fusion")
# result1 == result2 (same dict object, or equal content)
```

The cache key is the capability name, and the cache is cleared when the registry edition changes.

### Capability Expansion

New capabilities can be added by:

1. Adding an entry to `BASE_CAPABILITIES` dict
2. Adding the capability name to the appropriate `EDITION_CAPABILITY_MAP` list
3. Optionally adding `requires_gpu` flag if hardware-dependent

No other code changes required — the system is designed for extensibility.

### Capability Reporting

When `get_resolve_capabilities()` is called, the returned dict includes:

```json
{
  "edition": "STUDIO",
  "version": null,
  "capabilities": {
    "transcode": {
      "description": "Transcode video between formats/codecs",
      "category": "general",
      "edition_available": true,
      "edition": "STUDIO",
      "note": null,
      "requires_gpu": false,
      "requires": ["ffmpeg"]
    },
    "fusion": {
      "description": "Fusion node-based compositing",
      "category": "studio_edition",
      "edition_available": true,
      "edition": "STUDIO",
      "note": "Fusion module presence does NOT guarantee Studio licensing; see resolve_edition detection limitations.",
      "requires_gpu": false
    },
    ...
  },
  "validation": {
    "valid": true,
    "issues": [],
    "recommendations": []
  }
}
```

## Usage Examples

### Example 1: Preflight Check Before Production

```python
from aidirector.resolve_capabilities import get_resolve_capabilities, validate_production_requirements

# Get capabilities for detected edition
caps = get_resolve_capabilities(edition="UNKNOWN")  # or auto-detected

# Validate a production plan
plan = {
    "resolution": [1920, 1080],
    "fps": 30,
    "target_duration": 60.0
}

validation = validate_production_requirements(plan, edition="UNKNOWN")
print(f"Valid: {validation['valid']}")  # True
print(f"Issues: {len(validation['issues'])}")  # 0
print(f"Recommendations: {validation['recommendations']}")  # []
```

### Example 2: Check Specific Capability Before Execution

```python
from aidirector.resolve_capabilities import check_capability

# Can we use fusion compositing?
result = check_capability("fusion", edition="STUDIO")
if result["available"]:
    # Proceed with fusion-based compositing
    pass
else:
    # Use alternative approach (e.g., standard cuts/transitions)
    print(f"Reason: {result['evidence']}")
```

### Example 3: Production Plan with Capability Awareness

```python
from aidirector.resolve_capabilities import get_resolve_capabilities, validate_production_requirements

# Determine edition from Resolve detection
# (In practice, this would come from detect_resolve_edition())

edition = "STUDIO"  # or "FREE" or "UNKNOWN"

caps = get_resolve_capabilities(edition=edition)

# Validate a full production plan
plan = {
    "resolution": [1920, 1080],
    "fps": 30,
    "target_duration": 60.0,
    "has_fusion": True,
    "has_fairlight": True
}

validation = validate_production_requirements(plan, edition=edition)
print(f"Plan valid: {validation['valid']}")
print(f" Issues: {len(validation['issues'])}")
print(f" Recommendations: {validation['recommendations']}")
```

## Capability Registry Limits

### Known Limitations

1. **Registry-Dependent:** Windows-only `Edition` key detection; macOS/Linux always `UNKNOWN` for edition
2. **Fusion ≠ Studio:** Explicitly noted — Fusion module presence does not guarantee Studio licensing
3. **No AI Model Verification:** `ai_denoise` and `ai_segmentation` marked experimental — availability doesn't imply model is installed
4. **GPU Detection:** `nvidia-smi` required for `gpu_acceleration`; absent on systems without NVIDIA GPU or driver
5. **Single-Instance:** Designed for per-check invocation; caching available but not persistent across sessions
6. **No AI/VLM Integration:** Qwen-VL or other vision models not integrated into capability system
7. **Version Information:** Optional `version` parameter accepted but not used for capability determination

### Planned Enhancements (Future)

- macOS/Linux registry or metadata detection
- AI model availability checking
- Additional hardware accelerator detection (AMD/Intel GPUs)
- Persistent caching across sessions
- Integration with Resolve Python script API (when available)
- Web-based capability dashboard

## Sprint 12 Capability Report Summary

The Capability Registry successfully introduces:
- ✅ Structured edition-aware capability discovery
- ✅ `FREE`/`STUDIO`/`UNKNOWN` classification integration
- ✅ Hardware GPU detection
- ✅ Production plan validation
- ✅ Graceful handling of unknown/unavailable features
- ✅ Extensible design for future capability additions
- ✅ No breaking changes to existing APIs
- ✅ Comprehensive evidence and reasoning for all decisions

**Sprint 12 Capability Report: ACCEPTED** ✅