# SPRINT 13 — PHASE 2: ASSET INTELLIGENCE DESIGN

## Purpose

Design the Asset Intelligence subsystem that analyzes actual user-provided media (video, audio, images) and produces structured catalogues for the AI Director to make informed creative decisions. This is one of the most important Sprint 13 objectives.

## Core Design Principle

**Distinguish three levels of analysis capability:**

1. **Metadata extraction** — FFprobe-driven (always supported, always present)
2. **Actual visual/audio understanding** — When models available, explicitly documented
3. **Heuristic inference** — When no model available (clearly marked, not claimed as semantic understanding)

The system must never claim semantic understanding based only on metadata.

---

## 1. Analysis Workflow

```text
USER PROVIDES MEDIA FILES
        │
        ▼
STEP 1: FFPROBE METAEXTRACTION (ALWAYS)
        │
        ▼
STEP 2: SCENE DETECTION (PySceneDetect or FFmpeg-based)
        │
        ▼
STEP 3: KEY FRAME / CONTACT SHEET EXTRACTION
        │
        ▼
STEP 4: AUDIO ANALYSIS (FFmpeg audio inspection)
        │
        ▼
STEP 5: VISUAL ANALYSIS (WHEN MODEL AVAILABLE — EXPLICITLY DOCUMENTED)
        │
        ▼
STEP 6: ASSET ANALYSIS RESULTS → AssetCatalogue
        │
        ▼
STEP 7: VALIDATION & GAP IDENTIFICATION
```

---

## 2. FFprobe Metadata Extraction (Always Supported)

**Always attempted, results always included in AssetAnalysis.** Never fail the pipeline if FFprobe has limited output.

**Extracted metadata fields** (all Optional, None if unavailable):
- duration (seconds)
- resolution (width, height)
- fps (frames per second)
- codec (video codec string)
- audio_codec
- audio_channels
- audio_sample_rate (Hz)
- aspect_ratio

**FFprobe wrapper design:**
- Single function: `probe(path: Path) → dict[str, Any]`
- Always returns dict (never raises)
- Key fields mapped to AssetAnalysis
- Failures gracefully handled (empty dict or defaults)

**Existing code reference:** `production_render.py` already has `probe()` function — design compatible.

---

## 3. Scene Detection

**Algorithm:** PySceneDetect (python-scenedetect) or FFmpeg-based `detectscene`

**Always computed when video file has sufficient content.** If scene detection fails, `scene_count: 0` and `scenes: []`.

**Output format:**
```python
scenes: List[Dict[str, Any]]  # Each: {"start": float, "end": float, "score": Optional[float]}
scene_count: int  # Number of scenes detected
```

**Fallback when scene detection unavailable:**
- `scene_count: 0`
- `scenes: []`
- Heuristic note: "scene detection not available for this file format"

**Integration:** `asset_intelligence.py` — scene detection module.

---

## 4. Key Frame / Contact Sheet Extraction

**Purpose:** Visual verification of what the analysis captured.

**Key frames extracted:** 3-5 representative frames per asset, at:
- 10% into duration
- 25% into duration  
- 50% into duration
- 75% into duration
- 90% into duration (or at scene boundaries)

**Contact sheet:** Grid layout of key frames, saved as JPEG/PNG.

**File paths stored in:** `key_frame_paths: List[Path]` and `contact_sheet_path: Optional[Path]` in AssetAnalysis.

**Generation:** Optional — if GPU/compute available, otherwise skipped with `analysis_status: METADATA_ONLY`.

**Existing capability:** `production_render.py` already has contact sheet generation concepts — extend.

---

## 5. Audio Analysis

**Always performed when audio track present.** Uses FFmpeg audio inspection.

**Fields in AssetAnalysis:**
- `has_speech: bool` — Voice detection via FFmpeg silence + amplitude analysis
- `has_music: bool` — Music detection via frequency analysis
- `speech_duration: Optional[float]` — Seconds of detected speech
- `music_duration: Optional[float]` — Seconds of detected music
- `total_silence_ratio: float` — Ratio of silence (0.0 to 1.0) via FFmpeg `silencedetect`

**Detection methodology:**
- Speech: Non-silent periods with frequency range 80-300 Hz + amplitude threshold
- Music: Broad frequency content + harmonic pattern detection
- Silence: FFmpeg silence detection (default: -40 dB, 1 sec minimum)

**Always documented:** When audio analysis cannot be performed, fields default to False/0 and `heuristic_info` explains why.

---

## 6. Visual Analysis (When Model Available)

### 6.1 Transparency Protocol

**CRITICAL:** `model_analysis_available: bool` flag in AssetAnalysis and MediaAnalysisResult.

- **True:** Vision model was available and used. `model_summary` contains what model observed. `model_used` names the model.
- **False:** Only heuristic analysis performed. No semantic claims from metadata alone. `model_summary: None`.

### 6.2 Model Usage (When Available)

**Do not automatically download or assume models.** Only use models explicitly installed in the environment.

**Supported (if installed):**
- Qwen-VL (previously rejected — would need re-verification)
- Other multimodal models explicitly confirmed available

**Model summary format** (free text, what the model observed):
- "Video shows mountain landscape with winding road, sunny daylight conditions"
- "Urban street scene with buildings, traffic, pedestrian activity"
- "Indoor living room with couch, television, window light"

**Model summary always included when `model_analysis_available: True`.** When False, `model_summary: None` and no semantic claims made.

### 6.3 Heuristic Visual Characteristics (When No Model)

When `model_analysis_available: False`, these heuristic observations are still provided but clearly marked as not semantic understanding:

```python
visual_characteristics: Dict[str, Any] = field(default_factory=dict)
# Example entries (alwaysOptional, None if not determinable):
# "dominant_colors": List[Tuple[int, int, int]]  # RGB from histogram
# "is_indoor": Optional[bool]
# "is_outdoor": Optional[bool]
# "lighting_condition": Optional[str]  # "daylight", "indoor artificial", "sunset"
# "motion_activity": Optional[str]  # "high", "medium", "low", "static"
```

**Never claim:** "This scene contains a person", "This is a beach", "This is a city" — unless a model explicitly confirmed it.

**Heuristic notes stored in:** `heuristic_info: Dict[str, Any]` with key `"model_analysis_available": False`.

---

## 7. Asset Analysis Result Structure

### 7.1 AssetAnalysis Fields Summary

| Field | Description | Always Present | Model-Dependent |
|---|---|---|---|
| `asset_id` | Unique identifier | ✅ | ❌ |
| `filename` | Original filename | ✅ | ❌ |
| `file_path` | Reference path (original untouched) | ✅ | ❌ |
| `file_type` | video/audio/image | ✅ | ❌ |
| `duration` | FFprobe duration | ✅ | ⚠️ (None if FFprobe fails) |
| `resolution` | Width, height | ✅ | ⚠️ |
| `fps` | Frame rate | ✅ | ⚠️ |
| `codec` | Video codec | ✅ | ⚠️ |
| `scenes` | Scene boundaries | ✅ (possibly empty) | ❌ |
| `scene_count` | Number of scenes | ✅ | ❌ |
| `key_frame_paths` | Extracted frame paths | ✅ (possibly empty) | ⚠️ (generation cost) |
| `contact_sheet_path` | Contact sheet image | ✅ (possibly None) | ⚠️ |
| `has_speech` | Speech detected | ✅ (False if no audio) | ❌ |
| `has_music` | Music detected | ✅ (False if no audio) | ❌ |
| `speech_duration` | Speech seconds | ✅ (None if no audio) | ❌ |
| `music_duration` | Music seconds | ✅ (None if no audio) | ❌ |
| `total_silence_ratio` | Silence ratio 0-1 | ✅ (0.0 if no audio) | ❌ |
| `visual_characteristics` | Heuristic observations | ✅ (empty dict) | ❌ (model adds model_summary) |
| `model_used` | Model name | ✅ (None if heuristic) | ✅ (when model used) |
| `model_analysis_available` | Was model used? | ✅ | ✅ (critical flag) |
| `model_summary` | What model observed | ✅ (None if not used) | ✅ (when model_used) |
| `story_relevance` | How it fits story | ✅ (user-provided or AI-inferred with basis) | ❌ (not semantic) |
| `quality_assessment` | Technical quality | ✅ (heuristic) | ❌ |
| `analysis_confidence` | 0.0 to 1.0 | ✅ (heuristic-based) | ⬆️ (may increase with model) |
| `analysis_status` | Analysis level | ✅ (METADATA_ONLY/SCENE_DETECTION/FULL_ANALYSIS) | ⚠️ |
| `file_integrity` | File checks | ✅ (existence, size, readable) | ❌ |

### 7.2 Analysis Status Levels

| Status | Description |
|---|---|
| `METADATA_ONLY` | FFprobe only; no scene/audio/visual analysis |
| `SCENE_DETECTION` | FFprobe + scene boundaries + audio basics |
| `FULL_ANALYSIS` | All above + key frames + audio analysis + heuristic visuals |

**Progression:** System attempts FULL_ANALYSIS; falls back based on available compute/models.

---

## 8. Asset Catalogue Structure

### 8.1 AssetCatalogue Design

```python
@dataclass
class AssetCatalogue:
    assets: Dict[str, AssetAnalysis]  # asset_id → AssetAnalysis
    total_duration: Optional[float]  # Sum of valid durations
    common_resolution: Optional[tuple[int, int]]  # Most common
    common_fps: Optional[float]  # Most common
    analysis_complete: bool  # All assets through pipeline
```

### 8.2 Asset Reference Integrity

**Critical rules:**
1. `file_path` is a reference only — original file must remain untouched
2. No asset analysis modifies the source file
3. All paths are absolute or resolved at analysis time
4. Asset IDs are stable keys (not dependent on file order)
5. `file_integrity` checks that original files are still readable

### 8.3 Asset Type Handling

| Type | Analysis Focus |
|---|---|
| `video` | Full: FFprobe, scenes, key frames, audio, heuristic visuals |
| `audio` | Audio analysis: speech/music/silence; visual analysis N/A |
| `image` | FFprobe metadata + heuristic visual characteristics; no scene detection |

### 8.4 Invalid and Unsupported Files

**When file cannot be analyzed:**
- `file_integrity` documents the issue (e.g., "file_not_found", "unsupported_codec")
- `analysis_status: METADATA_ONLY` or `analysis_status: ERROR`
- `analysis_confidence: 0.0`
- `validation_errors` documented
- Asset still catalogued but marked as unanalyzable
- Pipeline continues with documented limitations

**Example:** Corrupt MP4 file — FFprobe returns partial metadata, scene detection skips, audio analysis may fail.

---

## 9. Heuristic vs Model-Generated Clear Marking

### 9.1 The Transparency Flag

Every analysis result includes: `model_analysis_available: bool`

**When True:**
- A vision/model was explicitly available and used
- `model_used: str` names the model
- `model_summary: str` documents what model observed
- System may make semantic claims supported by model output

**When False:**
- Only heuristic/inference based on metadata/FFmpeg
- NO semantic visual claims permitted
- `model_summary: None`
- `heuristic_info` documents what was computed from metadata

### 9.2 Heuristic Info Example

```python
heuristic_info: Dict[str, Any] = {
    "model_analysis_available": False,
    "ffprobe_successful": True,
    "scene_detection_applied": True,
    "audio_analysis_applied": True,
    "key_frame_extraction": True,
    "limitations": "No vision model available; heuristic observations only",
    "no_semantic_claims": True
}
```

### 9.3 Prohibited Practices (Explicitly)

- ❌ Claiming "this is a beach scene" without model confirmation
- ❌ Claiming "this video contains a person" without model confirmation
- ❌ Omitting `model_analysis_available: False` flag
- ❌ Providing `model_summary` when `model_analysis_available: False`
- ❌ Using metadata to imply semantic content (e.g., "high fps → action scene")

### 9.4 Allowed Practices

- ✅ Heuristic observations: "video has high frame rate" (metadata fact)
- ✅ "scene boundaries detected at 10.5s, 25.3s" (FFmpeg-based)
- ✅ "audio contains speech segments" (FFmpeg amplitude + frequency analysis)
- ✅ " dominant color histogram shows blue predominance" (FFprobe histogram)
- ✅ All explicitly flagged with `model_analysis_available: False`

---

## 10. Integration with Existing Systems

### 10.1 Production Render Compatibility

**Extend** existing `production_render.py` probe() function compatibility:

```python
# New asset intelligence probe function
def analyze_asset(path: Path) -> AssetAnalysis:
    """Full asset analysis using FFprobe + scene detection + audio + heuristics."""
    # 1. FFprobe metadata
    meta = probe(path)  # Existing function
    
    # 2. Scene detection
    scenes, scene_count = detect_scenes(path)  # New or existing
    
    # 3. Audio analysis
    has_speech, has_music, speech_dur, music_dur, silence_ratio = analyze_audio(path)
    
    # 4. Key frames / contact sheet
    key_frames, contact_sheet = extract_key_frames(path)  # Optional
    
    # 5. Heuristic visual characteristics
    visual_chars = heuristic_visual_analysis(path)  # From metadata
    
    # 6. Assemble AssetAnalysis
    analysis = AssetAnalysis(
        asset_id=path.name,
        filename=path.name,
        file_path=path,
        file_type=AssetType.VIDEO,
        duration=meta.get("duration"),
        resolution=meta.get("resolution"),
        fps=meta.get("fps"),
        codec=meta.get("codec"),
        scenes=scenes,
        scene_count=scene_count,
        key_frame_paths=key_frames,
        contact_sheet_path=contact_sheet,
        has_speech=has_speech,
        has_music=has_music,
        speech_duration=speech_dur,
        music_duration=music_dur,
        total_silence_ratio=silence_ratio,
        visual_characteristics=visual_chars,
        model_used=None,
        model_analysis_available=False,  # No model in this pipeline
        analysis_status=AnalysisStatus.SCENE_DETECTION,
        file_integrity={"ffprobe_successful": True},
    )
    
    return analysis
```

### 10.2 Director Sprint 11 Integration

**media_analysis_executor** in `director_sprint11.py` can be extended to use `asset_intelligence.py`:

```python
# In director_sprint11.py, media_analysis_executor could call:
from aidirector.resolve_capabilities import get_resolve_capabilities
from aidirector.asset_intelligence import analyze_asset

# Check Resolve capabilities first
caps = get_resolve_capabilities(edition="UNKNOWN")
if caps["capabilities"]["gpu_acceleration"]["edition_available"]:
    # Could potentially offload some analysis to Resolve Python API
    pass

# Always run local asset intelligence
asset_catalogue = analyze_all_assets(footage_paths)
```

### 10.3 Capability-Aware Analysis

**Sprint 12 capability registry integration:** Edition status affects what analysis depth is attempted:

- **FREE edition:** Metadata + scene detection + audio basics (limited compute)
- **STUDIO edition:** Full analysis including heuristic visual characteristics
- **UNKNOWN edition:** Conservative — metadata + scene detection only; model analysis explicitly noted as "not available"

---

## 11. Error Handling

### 10.1 File Cannot Be Read

```python
# Result: AssetAnalysis with all Optional fields as None/False/0
# analysis_status: METADATA_ONLY (or ERROR if completely unreadable)
# file_integrity: {"file_not_found": True, "ffprobe_successful": False}
# analysis_confidence: 0.0
```

### 10.2 FFprobe Returns Limited Metadata

- Use whatever FFprobe provides
- Remaining fields default to None/0
- `analysis_status` reflects what was achieved
- Document limitations in `heuristic_info`

### 10.3 Scene Detection Fails

- `scene_count: 0`, `scenes: []`
- Heuristic note in `heuristic_info`
- `analysis_status: METADATA_ONLY` (or SCENE_DETECTION if FFprobe succeeded)

### 10.4 Model Not Available

- `model_analysis_available: False`
- `model_summary: None`
- Continue with heuristic analysis
- Document in `heuristic_info`
- Do NOT fail the pipeline

### 10.4 Audio Analysis Fails (No Audio Track)

- `has_speech: False`, `has_music: False`
- `speech_duration: None`, `music_duration: None`
- `total_silence_ratio: 0.0`
- `analysis_status` still SCENE_DETECTION or FULL_ANALYSIS for video portion

---

## 12. Known Limitations (Asset Intelligence)

| Limitation | Severity | Mitigation |
|---|---|---|
| No vision model by default | Medium | Heuristic analysis always provided; model optional |
| False semantic claims prohibited | Critical | `model_analysis_available` flag enforces transparency |
| FFprobe limited by format | Low | Graceful fallback; never fail pipeline |
| Scene detection false positives/negatives | Low | Scores included; user can review contact sheets |
| Audio speech/music detection approximate | Medium | Ratios and presence/absence only; not precise transcription |
| Key frame extraction compute cost | Medium | Optional; contact sheets generated when compute available |
| Image analysis no scene detection | N/A | Images have `analysis_status: METADATA_ONLY` |
| Unsupported file formats | Low | `file_integrity` documents issue; asset still catalogued |

---

## 13. Asset Intelligence Deliverables

Created in `sprint13_output/PHASE2_ARCHITECTURE/`:

- ✅ `ASSET_INTELLIGENCE_DESIGN.md` — This document (complete)
- ⏳ Integration with `production_render.py` (Phase 3)
- ⏳ `analyze_asset()` function implementation (Phase 3)
- ⏳ Scene detection module (Phase 3)
- ⏳ Audio analysis module (Phase 3)
- ⏳ Asset catalogue builder (Phase 3)

**Phase 2 complete when:**
- ✅ Analysis workflow designed (this document)
- ✅ Three-level analysis capability designed (metadata/model/heuristic)
- ✅ `model_analysis_available` transparency protocol designed
- ✅ Heuristic vs model clearly marked in all outputs
- ✅ Asset catalogue structure designed
- ✅ Integration points with existing systems identified
- ✅ Error handling designed for all failure modes
- ✅ Known limitations documented
- ✅ Deliverables tracked in sprint13_output/