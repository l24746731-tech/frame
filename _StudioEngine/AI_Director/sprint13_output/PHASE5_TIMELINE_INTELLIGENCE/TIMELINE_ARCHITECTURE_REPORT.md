# PHASE 5A — Timeline Architecture Audit Report

**Date:** 2026-11-27  
**Branch:** sprint13-ai-director-intelligence  
**Status:** Complete  

---

## 1. Existing Timeline Capabilities (Reusable)

### 1.1 Timeline Data Model — `src/aidirector/timeline/model.py`

| Component | Description | Status |
|-----------|-------------|--------|
| `TimelineClip` | Pydantic model: index, segment_id, original_path, proxy_path, source_in, source_out, timeline_start, audio, transition, caption, subtitles, story_beat, reason | **EXISTS** |
| `Timeline` | Pydantic model: name, fps, width, height, clips, music. Properties: duration, is_portrait | **EXISTS** |
| `compile_timeline()` | Mechanical EditPlan → Timeline conversion. Canvas sizing, chronology, cursor advancement | **EXISTS** |

**Limitations:**
- Single video track only (V1) — no multitrack structure
- No audio tracks beyond BGM music
- No keyframe support
- No audio automation
- No validation results embedded in timeline model
- No track assignments for clips
- No frame-based timing internally (uses float seconds)

### 1.2 Export Formats

| Format | Module | Status | Tracks |
|--------|--------|--------|--------|
| CMX3600 EDL | `timeline/edl.py` | **EXISTS** | V1 only |
| FCPXML | `timeline/fcpxml.py` | **EXISTS** | V1 + connected titles + BGM |
| OpenTimelineIO | `timeline/otio.py` | **EXISTS** | V1 video + A1 music |

### 1.3 Validation

| Component | Module | Status |
|-----------|--------|--------|
| `validate_edit_plan()` | `timeline/validate.py` | **EXISTS** — validates EditPlan against MediaMemory |

**Limitations:**
- Validates EditPlan, not compiled Timeline
- No SOURCE_LIMITED reporting at timeline level
- No track conflict detection
- No gap/overlap detection between clips

### 1.4 Production Pipeline

| Component | Module | Status |
|-----------|--------|--------|
| `production_orchestrator.py` | DAG stages incl. `timeline_compilation` | **EXISTS** |
| `production_render.py` | FFmpeg rendering: shots, xfade, audio, master, QC, preview | **EXISTS** |
| `creative_planner.py` | PRODUCTION_PROFILES, create_production_plan() | **EXISTS** |

### 1.5 Director Schemas

| Schema | Module | Status |
|--------|--------|--------|
| EditPlan, EditClip, EditPlanIntent, EditPlanStory | `director/schemas.py` | **EXISTS** |
| ClipAudio, ClipTransition, SubtitleLine, ClipCaption, PlanMusic | `director/schemas.py` | **EXISTS** |

---

## 2. Gaps Requiring Phase 5 Implementation

| Gap | Description | Priority |
|-----|-------------|----------|
| Multitrack timeline | No video/audio track structure in Timeline model | HIGH |
| Frame-based timing | Float seconds internally; no frame/timecode conversion | HIGH |
| Creative Intelligence → Timeline pipeline | No converter from Phase 4 outputs (CreativeBrief, StoryIntelligence, ShotSelection, CinematicDirection, VisualStyle, Effects, SoundDesign) to EditPlan/Timeline | HIGH |
| Pacing engine | No pacing profiles (slow cinematic, documentary, montage, etc.) | HIGH |
| Transition engine | ClipTransition only supports cut/crossfade; no transition planning from Effects Director | HIGH |
| Title/graphics placement | No dedicated title/graphics engine using Visual Style Director | HIGH |
| Effects placement | No engine converting Effects Director recs to timeline effect instructions | HIGH |
| Audio timeline | No multitrack audio (music, ambience, SFX, VO) from Sound Design Director | HIGH |
| Timeline validation | validate_edit_plan doesn't validate compiled Timeline | HIGH |
| SOURCE_LIMITED | No SOURCE_LIMITED reporting at timeline level | HIGH |
| Timeline revisions | No integration with Creative Revision System | MEDIUM |
| Export format extensions | FCPXML/OTIO lack multitrack support | MEDIUM |

---

## 3. Interfaces Already Connected

| Connection | Status |
|------------|--------|
| EditPlan → Timeline (compile_timeline) | CONNECTED |
| Timeline → EDL/FCPXML/OTIO export | CONNECTED |
| EditPlan validation against MediaMemory | CONNECTED |
| Orchestrator `timeline_compilation` stage | CONNECTED (but executor placeholder) |

### Partially Connected

| Connection | Status | Missing |
|------------|--------|---------|
| Phase 4 Creative Intelligence → EditPlan | PARTIAL | No converter from StoryIntelligence/ShotSelection/CinematicDirection/VisualStyle/Effects/SoundDesign to EditPlan |
| Effects Director → Timeline transitions | PARTIAL | ClipTransition only supports cut/crossfade |
| Sound Design Director → Audio timeline | PARTIAL | PlanMusic only supports single BGM track |
| Visual Style Director → Titles/Graphics | PARTIAL | ClipCaption supports one caption per clip only |

### Not Connected

| Connection | Status |
|------------|--------|
| Story Intelligence → Shot placement decisions | NOT CONNECTED |
| Shot Selection → Source in/out calculation | NOT CONNECTED |
| Visual Style → Typography/graphics placement | NOT CONNECTED |
| Sound Design → Multitrack audio placement | NOT CONNECTED |
| Creative Revision → Timeline revision | NOT CONNECTED |
| Timeline validation results | NOT EMBEDDED in timeline model |

---

## 4. Recommended Phase 5 Architecture

```
Creative Intelligence Outputs (Phase 4)
        |
        v
CreativePlanToTimelineConverter (PHASE 5C)
        |
        v
ShotPlacementEngine (PHASE 5D) -> source in/out, pacing
        |
        v
TransitionEngine (PHASE 5E) -> transition placement
        |
        v
MultitrackTimelineBuilder (PHASE 5F) -> V1-V4, A1-A5
        |
        v
TitleGraphicsEffectPlacer (PHASE 5G) -> titles, graphics, effects
        |
        v
TimelineValidator (PHASE 5H) -> PASS/WARNING/FAIL/NOT_APPLICABLE
        |
        v
TimelineExporter (PHASE 5I) -> EDL, FCPXML, OTIO, JSON
        |
        v
RevisionIntegrator (PHASE 5J) -> targeted revisions
        |
        v
ProductionExecutorHandoff (PHASE 5K) -> validated handoff to orchestrator
```

---

## 5. Preserved Baseline

All existing modules remain unchanged:
- `timeline/model.py`, `timeline/compiler.py`, `timeline/edl.py`, `timeline/fcpxml.py`, `timeline/otio.py`, `timeline/validate.py`
- `director/schemas.py`
- `production_orchestrator.py`, `production_render.py`
- `creative_planner.py`

Phase 5 extends rather than replaces these systems.
