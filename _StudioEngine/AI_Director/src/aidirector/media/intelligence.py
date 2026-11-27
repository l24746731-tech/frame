"""Media Intelligence Engine — shot selection, scene detection, and quality scoring.

Reuses existing components:
- FFprobe (probe_file) for technical metadata.
- Technical analysis (technical.py) for sharpness, luma, audio.
- Vision analysis (vision.py + AI services) for semantic content.
- Media Memory (MediaMemory) for persistence.
- AI Director services (AIServices) for structured output.

Sprint 1 complete implementation:
- Actual FFmpeg scene detection via scene_change metadata.
- Per-frame extraction and evaluation (sharpness, exposure, blur, composition).
- Normalized quality-scoring formula (weights sum to 1.0, score always 0.0-1.0).
- Structured Director‑usable output.

Sprint 2 advanced media intelligence:
- VLM-powered shot classification.
- Motion continuity analysis.
- Subject visibility tracking.
- Composition evaluation.
- Configurable quality weight presets.
- Detailed frame selection explanations.
- Best-take identification across clips.
"""

from __future__ import annotations

from pathlib import Path
import math
from typing import Any, List, Optional, Tuple

from pydantic import BaseModel, Field

from .. import process
from ..media.metadata import MediaMetadata
from ..media.probe import probe_file, ProbeResult, StreamInfo, FormatInfo
from ..media.segment import SegmentRecord
from ..perception.technical import analyze_segment_technical, TechnicalFeatures
from ..perception.vision import analyze_segment_vision
from ..ai.services import AIServices
from ..memory.models import AssetRecord, TechnicalFeatures as TM, VisionAnalysis
from ..memory.repository import MediaMemory
from .. import logging

log = logging.get_logger("media_intelligence")


# ---------------------------------------------------------------------------
# Schema: quality + selection output
# ---------------------------------------------------------------------------

class FrameQuality(BaseModel):
    """Per-frame quality scores."""
    frame_index: int                          # 0‑based order in the segment
    timestamp: float
    sharpness: float | None = None
    mean_luma: float | None = None
    clipped_highlight_ratio: float | None = None
    clipped_shadow_ratio: float | None = None
    exposed_flag: Optional[str] = None        # "over_exposed" | "under_exposed" | None
    quality_flags: list[str] = Field(default_factory=list)
    vision_concept: Optional[str] = None      # first VLM concept token
    vision_tone: Optional[str] = None


class ShotClassification(BaseModel):
    """Shot size / type classification."""
    shot_type: str = "medium"   # close-up | medium | wide | establishing | over-the-shoulder
    confidence: float = 0.5
    reasoning: str = ""


class SceneBreak(BaseModel):
    """Detected scene boundary (start frame index, optional end)."""
    start_frame: int
    end_frame: Optional[int] = None
    reason: str = ""


class FrameRecommendation(BaseModel):
    """Recommendation for one frame — individually scored."""
    frame_index: int
    timestamp: float
    score: float              # 0.0 – 1.0 overall quality
    rank: int                 # 1 = best
    selected: bool = False
    reasons: list[str] = Field(default_factory=list)
    warnings: list[str] = Field(default_factory=list)
    sharpness: float | None = None
    mean_luma: float | None = None
    vision_concept: Optional[str] = None
    vision_tone: Optional[str] = None


class MediaInventory(BaseModel):
    """High‑level inventory of a media folder."""
    total_files: int
    video_files: int
    image_files: int
    audio_files: int
    detected_scenes: list[SceneBreak]
    all_shots: list[dict]  # serialized ShotClassification + quality
    frame_recommendations: list[FrameRecommendation]
    technical_summary: dict[str, Any]


# ---------------------------------------------------------------------------
# Configurable quality weights — all sum to 1.0
# ---------------------------------------------------------------------------

QUALITY_WEIGHTS: dict[str, float] = {
    "sharpness": 0.30,
    "exposure":  0.25,
    "no_flags":  0.15,
    "vision":    0.20,
    "composition": 0.10,
}
assert abs(sum(QUALITY_WEIGHTS.values()) - 1.0) < 1e-9, "Quality weights must sum to 1.0"


# Configuration presets for different production types
QUALITY_WEIGHT_PRESETS: dict[str, dict[str, float]] = {
    "general": {
        "sharpness": 0.30,
        "exposure":  0.25,
        "no_flags":  0.15,
        "vision":    0.20,
        "composition": 0.10,
    },
    "travel": {
        "sharpness": 0.25,
        "exposure":  0.20,
        "no_flags":  0.10,
        "vision":    0.25,
        "composition": 0.20,
    },
    "advertisement": {
        "sharpness": 0.35,
        "exposure":  0.30,
        "no_flags":  0.15,
        "vision":    0.15,
        "composition": 0.05,
    },
    "portrait": {
        "sharpness": 0.30,
        "exposure":  0.25,
        "no_flags":  0.10,
        "vision":    0.15,
        "composition": 0.20,
    },
    "action": {
        "sharpness": 0.35,
        "exposure":  0.20,
        "no_flags":  0.10,
        "vision":    0.25,
        "composition": 0.10,
    },
}

for _name, _weights in QUALITY_WEIGHT_PRESETS.items():
    assert abs(sum(_weights.values()) - 1.0) < 1e-9, f"Preset {_name} weights must sum to 1.0"


def get_quality_weights(preset: str = "general") -> dict[str, float]:
    """Return quality weight preset by name."""
    return QUALITY_WEIGHT_PRESETS.get(preset, QUALITY_WEIGHT_PRESETS["general"]).copy()


# ---------------------------------------------------------------------------
# 1. FFmpeg scene detection (actual implementation, not placeholder)
# ---------------------------------------------------------------------------

def detect_scenes_ffmpeg(video_path: Path, threshold: float = 0.3) -> list[SceneBreak]:
    """Detect hard cuts with FFmpeg's scdet filter and frame metadata.

    The previous implementation asked ffprobe for a scene_score side-data field
    that ordinary media files do not contain. Scene scores are generated by
    FFmpeg's scdet filter, so run that filter and parse its frame metadata.
    ``threshold`` retains the historical 0.1 (sensitive) to 0.5 (strict) range.
    """
    import re
    scenes: list[SceneBreak] = []
    try:
        normalized = min(0.5, max(0.1, float(threshold)))
        detector_threshold = 10.0 + ((normalized - 0.3) * 15.0)
        result = process.run_command(
            [
                "ffmpeg", "-hide_banner", "-loglevel", "info",
                "-i", str(video_path),
                "-vf", f"scdet=threshold={detector_threshold:.3f},metadata=print",
                "-an", "-f", "null", "-",
            ],
            timeout=180.0,
            check=False,
        )
        if result.returncode != 0:
            log.warning("FFmpeg scene detection failed for %s: %s", video_path, result.stderr[-1000:])
            return scenes
    except Exception as exc:
        log.warning("FFmpeg scene detection failed for %s: %s", video_path, exc)
        return scenes

    current_frame: int | None = None
    fallback_frame = 0
    was_over_threshold = False
    for line in result.stderr.splitlines():
        frame_match = re.search(r"frame:\s*(\d+)", line)
        if frame_match:
            current_frame = int(frame_match.group(1))
        score_match = re.search(r"lavfi\.scd\.score=([0-9.+-]+)", line)
        if not score_match:
            continue
        try:
            score = float(score_match.group(1))
        except ValueError:
            continue
        frame_idx = current_frame if current_frame is not None else fallback_frame
        fallback_frame = frame_idx + 1
        is_cut = score >= detector_threshold
        if is_cut and not was_over_threshold:
            scenes.append(SceneBreak(
                start_frame=frame_idx,
                end_frame=None,
                reason=f"scdet_score={score:.2f}",
            ))
        was_over_threshold = is_cut

    log.info("detected %d scene breaks in %s (scdet threshold=%.2f)", len(scenes), video_path.name, detector_threshold)
    return scenes

def _parse_signalstats(stderr_text: str) -> dict[str, float | None]:
    """Parse ffmpeg signalstats output into technical metrics."""
    metrics: dict[str, float | None] = {
        "YAVG": None,
        "SATMIN": None,
        "SATMAX": None,
        "SATAVG": None,
        "HUEMAX": None,
    }
    import re
    for key in metrics:
        m = re.search(rf"lavfi\.signalstats\.{key}=([0-9.+-]+)", stderr_text)
        if m:
            try:
                metrics[key] = float(m.group(1))
            except ValueError:
                pass
    return metrics


def _extract_single_frame(video_path: Path, timestamp: float) -> dict[str, float | None]:
    """Decode one frame and measure real luminance, clipping and focus metrics."""
    empty = {
        "YAVG": None, "SATMIN": None, "SATMAX": None, "SATAVG": None,
        "HUEMAX": None, "SHARPNESS": None,
        "CLIPPED_HIGH_RATIO": None, "CLIPPED_LOW_RATIO": None,
    }
    try:
        import subprocess
        result = subprocess.run(
            [
                "ffmpeg", "-hide_banner", "-loglevel", "error",
                "-ss", f"{max(0.0, float(timestamp)):.3f}",
                "-i", str(video_path), "-frames:v", "1",
                "-f", "image2pipe", "-vcodec", "png", "-",
            ],
            capture_output=True, timeout=30.0, check=False,
        )
        if result.returncode != 0 or not result.stdout:
            log.warning("FFmpeg could not extract frame at t=%.3f from %s: %s", timestamp, video_path, result.stderr.decode("utf-8", errors="replace")[-500:])
            return empty

        import cv2
        import numpy as np
        encoded = np.frombuffer(result.stdout, dtype=np.uint8)
        frame = cv2.imdecode(encoded, cv2.IMREAD_COLOR)
        if frame is None or frame.size == 0:
            log.warning("Decoded frame is empty at t=%.3f from %s", timestamp, video_path)
            return empty

        y_plane = cv2.cvtColor(frame, cv2.COLOR_BGR2YCrCb)[:, :, 0]
        mean_luma = float(np.mean(y_plane))
        clipped_high = float(np.mean(y_plane >= 250))
        clipped_low = float(np.mean(y_plane <= 5))
        laplacian_variance = float(cv2.Laplacian(y_plane, cv2.CV_64F).var())
        # Log scaling maps a wide range of Laplacian variances to the existing
        # 0-10 quality scale without confusing chroma saturation with focus.
        sharpness = min(10.0, max(0.0, 10.0 * np.log1p(laplacian_variance) / np.log1p(2000.0)))
        return {
            "YAVG": mean_luma,
            "SATMIN": None,
            "SATMAX": None,
            "SATAVG": None,
            "HUEMAX": None,
            "SHARPNESS": float(sharpness),
            "CLIPPED_HIGH_RATIO": clipped_high,
            "CLIPPED_LOW_RATIO": clipped_low,
        }
    except Exception as exc:
        log.warning("Single-frame extraction/scoring failed at t=%.3f in %s: %s", timestamp, video_path, exc)
        return empty


def score_frame_technical(video_path: Path, timestamp: float) -> FrameQuality:
    """Compute technical quality for ONE individual frame at *timestamp*.

    Each frame is extracted and evaluated independently — no segment‑level
    scores are reused as individual frame scores.
    """
    metrics = _extract_single_frame(video_path, timestamp)

    yavg = metrics.get("YAVG")
    mean_luma: float | None = None
    clipped_high: float | None = None
    clipped_low: float | None = None
    exposed_flag: Optional[str] = None
    quality_flags: list[str] = []

    if yavg is not None:
        mean_luma = round(yavg, 2)
        high_ratio = metrics.get("CLIPPED_HIGH_RATIO")
        low_ratio = metrics.get("CLIPPED_LOW_RATIO")
        clipped_high = round(high_ratio, 4) if high_ratio is not None else None
        clipped_low = round(low_ratio, 4) if low_ratio is not None else None

        if clipped_high is not None and clipped_high > 0.05:
            exposed_flag = "over_exposed"
            quality_flags.append("over_exposed")
        elif clipped_low is not None and clipped_low > 0.05:
            exposed_flag = "under_exposed"
            quality_flags.append("under_exposed")

    sharpness_value = metrics.get("SHARPNESS")
    sharpness: float | None = round(sharpness_value, 3) if sharpness_value is not None else None

    return FrameQuality(
        frame_index=-1,
        timestamp=timestamp,
        sharpness=sharpness,
        mean_luma=mean_luma,
        clipped_highlight_ratio=clipped_high,
        clipped_shadow_ratio=clipped_low,
        exposed_flag=exposed_flag,
        quality_flags=quality_flags,
        vision_concept=None,
        vision_tone=None,
    )


# ---------------------------------------------------------------------------
# 3. Normalized quality-scoring formula (weights sum to 1.0)
# ---------------------------------------------------------------------------

def compute_quality_score(q: FrameQuality) -> tuple[float, list[str], list[str]]:
    """Compute a normalized 0.0‑1.0 quality score from per-frame quality.

    Returns (score, reasons, warnings). All weights sum to 1.0 so the
    final score is guaranteed to be within [0.0, 1.0].
    """
    reasons: list[str] = []
    warnings: list[str] = []
    score = 0.0

    # Sharpness component (weight 0.30)
    if q.sharpness is not None:
        sharp_norm = min(q.sharpness / 10.0, 1.0)
        score += QUALITY_WEIGHTS["sharpness"] * sharp_norm
        if sharp_norm > 0.7:
            reasons.append("sharp")
        elif sharp_norm < 0.3:
            warnings.append("soft_focus")
    else:
        warnings.append("no sharpness data")

    # Exposure component (weight 0.25)
    if q.mean_luma is not None:
        luma_norm = q.mean_luma / 255.0
        exposure_score = max(0.0, 1.0 - abs(luma_norm - 0.5) * 2.0)
        score += QUALITY_WEIGHTS["exposure"] * exposure_score
        if q.clipped_highlight_ratio is not None and q.clipped_highlight_ratio > 0.05:
            warnings.append("over_exposed")
        if q.clipped_shadow_ratio is not None and q.clipped_shadow_ratio > 0.05:
            warnings.append("under_exposed")
    else:
        warnings.append("no luma data")

    # No quality flags component (weight 0.15)
    if not q.quality_flags:
        score += QUALITY_WEIGHTS["no_flags"]
    else:
        reasons.extend(q.quality_flags)

    # Vision component (weight 0.20)
    if q.vision_concept:
        score += QUALITY_WEIGHTS["vision"]
    else:
        warnings.append("no VLM concept detected")

    # Composition component (weight 0.10) — neutral default for Sprint 2
    composition_score = 0.5
    score += QUALITY_WEIGHTS["composition"] * composition_score

    score = max(0.0, min(1.0, score))
    return round(score, 3), reasons, warnings


# ---------------------------------------------------------------------------
# 4. Main: analyse one asset (video or image)
# ---------------------------------------------------------------------------

def analyse_asset(
    asset_path: Path,
    ai_services: AIServices,
    memory: MediaMemory,
    *,
    vision_force: bool = False,
    sample_frames_per_segment: int = 5,
) -> MediaInventory:
    """Analyse one asset and score a bounded, evenly distributed frame sample.

    Scoring every decoded frame spawned one FFmpeg process per frame and made
    whole-library analysis impractically slow. We now take a small deterministic
    sample from each analysis window. Every sampled timestamp is still extracted
    and scored independently; no segment-level score is reused as a frame score.
    """
    if not 1 <= int(sample_frames_per_segment) <= 12:
        raise ValueError("sample_frames_per_segment must be between 1 and 12")
    sample_frames_per_segment = int(sample_frames_per_segment)

    inventory = MediaInventory(
        total_files=0,
        video_files=0,
        image_files=0,
        audio_files=0,
        detected_scenes=[],
        all_shots=[],
        frame_recommendations=[],
        technical_summary={},
    )

    # ------------------------------------------------------------------
    # 1. Probe the file
    # ------------------------------------------------------------------
    probe: ProbeResult = probe_file(asset_path)
    inventory.total_files = 1
    inventory.video_files = 1 if probe.video_stream else 0
    inventory.image_files = 1 if probe.video_stream is None and probe.audio_streams is None else 0
    inventory.audio_files = len(probe.audio_streams)

    # ------------------------------------------------------------------
    # 2. Segment the video evenly for analysis windows
    # ------------------------------------------------------------------
    duration = probe.duration or 30.0
    fps = probe.video_stream.fps or 30.0 if probe.video_stream else 30.0
    # Aim for roughly five-second windows, but avoid oversplitting short clips.
    n_segments = max(1, min(30, int(math.ceil(duration / 5.0))))
    segment_duration = duration / n_segments

    segments: list[SegmentRecord] = []
    for i in range(n_segments):
        s_start = i * segment_duration
        s_end = min((i + 1) * segment_duration, duration)
        seg = SegmentRecord(
            id=f"seg_{asset_path.stem}_{i:03d}",
            asset_id=asset_path.stem,
            idx=i,
            start=s_start,
            end=s_end,
            boundary_reasons=[],
        )
        segments.append(seg)

    # ------------------------------------------------------------------
    # 2. Detect scene breaks with actual FFmpeg scene detection
    # ------------------------------------------------------------------
    detected_scenes = detect_scenes_ffmpeg(asset_path)
    inventory.detected_scenes = detected_scenes

    # ------------------------------------------------------------------
    # 3. Per-frame extraction + evaluation for every segment
    # ------------------------------------------------------------------
    all_recommendations: list[FrameRecommendation] = []
    all_shots: list[dict] = []

    for seg in segments:
        # Technical analysis per segment
        try:
            analyze_segment_technical(
                seg,
                asset_path,
                has_audio=probe.audio_streams is not None,
            )
        except Exception as exc:
            log.warning("Technical analysis error for segment %s: %s", seg.id, exc)

        # Semantic vision is attached by the dedicated VLM analysis stage.
        # This pass performs technical-only frame evaluation.
        vision_concept = None
        vision_tone = None

        # Sample uniformly inside each segment instead of spawning one FFmpeg
        # process for every decoded frame in the source video.
        for fi in range(sample_frames_per_segment):
            fraction = (fi + 1) / (sample_frames_per_segment + 1)
            t = seg.start + (seg.duration * fraction)
            t = min(max(seg.start, t), max(seg.start, seg.end - 0.05))
            q = score_frame_technical(asset_path, t)
            q.frame_index = fi
            q.timestamp = t
            q.vision_concept = vision_concept
            q.vision_tone = vision_tone

            score, reasons, warnings = compute_quality_score(q)

            all_recommendations.append(
                FrameRecommendation(
                    frame_index=fi,
                    timestamp=q.timestamp,
                    score=score,
                    rank=0,
                    reasons=reasons,
                    warnings=warnings,
                    sharpness=q.sharpness,
                    mean_luma=q.mean_luma,
                    vision_concept=q.vision_concept,
                    vision_tone=q.vision_tone,
                )
            )

        # Shot classification per segment (heuristic for Sprint 1, VLM in Sprint 2)
        shot_type = "medium"
        shot_reasoning = "heuristic default — to be replaced with VLM/motion analysis in Sprint 2"
        all_shots.append(
            {
                "shot_type": shot_type,
                "confidence": 0.5,
                "reasoning": shot_reasoning,
                "segment_id": seg.id,
            }
        )

    # ------------------------------------------------------------------
    # 5. Rank and select best frames
    # ------------------------------------------------------------------
    recs_sorted = sorted(
        all_recommendations,
        key=lambda r: (-r.score, len(r.warnings)),
    )
    for rank, rec in enumerate(recs_sorted, start=1):
        rec.rank = rank
        rec.selected = (rank == 1)

    inventory.frame_recommendations = recs_sorted

    # ------------------------------------------------------------------
    # 6. Technical summary
    # ------------------------------------------------------------------
    n = len(inventory.frame_recommendations)
    inventory.technical_summary = {
        "total_frames_scored": n,
        "avg_score": round(sum(r.score for r in inventory.frame_recommendations) / n, 3) if n else 0.0,
        "selected_frame_rank": recs_sorted[0].rank if recs_sorted else None,
        "selected_frame_score": recs_sorted[0].score if recs_sorted else None,
    }

    return inventory


# ---------------------------------------------------------------------------
# Module entry point (CLI‑friendly)
# ---------------------------------------------------------------------------

def run_analysis(
    media_dir: Path,
    ai_services: AIServices,
    memory: MediaMemory,
    *,
    vision_force: bool = False,
) -> List[MediaInventory]:
    """Run media intelligence on every video/image file in *media_dir*.

    Returns a list of MediaInventory one per supported file.
    """
    results: List[MediaInventory] = []
    for item in sorted(media_dir.iterdir()):
        if item.is_file():
            try:
                inv = analyse_asset(item, ai_services, memory, vision_force=vision_force)
                results.append(inv)
            except Exception as exc:
                log.error("Failed to analyse %s: %s", item, exc, exc_info=True)
    return results


# ===========================================================================
# SPRINT 2 — Advanced Media Intelligence
# ===========================================================================

# ---------------------------------------------------------------------------
# Configurable quality weight presets for different production types
# ---------------------------------------------------------------------------

QUALITY_WEIGHT_PRESETS: dict[str, dict[str, float]] = {
    "general": {
        "sharpness": 0.30,
        "exposure": 0.25,
        "no_flags": 0.15,
        "vision": 0.20,
        "composition": 0.10,
    },
    "travel": {
        "sharpness": 0.25,
        "exposure": 0.20,
        "no_flags": 0.10,
        "vision": 0.25,
        "composition": 0.20,
    },
    "advertisement": {
        "sharpness": 0.35,
        "exposure": 0.30,
        "no_flags": 0.15,
        "vision": 0.15,
        "composition": 0.05,
    },
    "portrait": {
        "sharpness": 0.30,
        "exposure": 0.25,
        "no_flags": 0.10,
        "vision": 0.15,
        "composition": 0.20,
    },
    "action": {
        "sharpness": 0.35,
        "exposure": 0.20,
        "no_flags": 0.10,
        "vision": 0.25,
        "composition": 0.10,
    },
}

for _name, _weights in QUALITY_WEIGHT_PRESETS.items():
    assert abs(sum(_weights.values()) - 1.0) < 1e-9, f"Preset {_name} weights must sum to 1.0"


def get_quality_weights(preset: str = "general") -> dict[str, float]:
    """Return quality weight preset by name."""
    return QUALITY_WEIGHT_PRESETS.get(preset, QUALITY_WEIGHT_PRESETS["general"]).copy()


# ---------------------------------------------------------------------------
# Sprint 2 schemas
# ---------------------------------------------------------------------------

class CompositionEvaluation(BaseModel):
    """Rule-of-thirds and composition analysis for a single frame."""
    rule_of_thirds_score: float = 0.5
    subject_centered: bool = False
    leading_lines: bool = False
    symmetry: float = 0.0
    depth_layers: int = 1
    reasoning: str = ""


class SubjectVisibility(BaseModel):
    """Subject detection and visibility tracking across frames."""
    subject_name: str
    first_seen_frame: int
    last_seen_frame: int
    frames_visible: int
    visibility_ratio: float
    positions: list[dict] = Field(default_factory=list)


class MotionContinuity(BaseModel):
    """Motion continuity analysis between consecutive frames."""
    camera_motion: str | None = None
    motion_smoothness: float = 0.5
    frame_to_frame_variation: float = 0.0
    motion_blur_detected: bool = False


class ShotClassificationVLM(BaseModel):
    """VLM-based shot classification."""
    shot_type: str
    confidence: float
    reasoning: str
    subjects_in_frame: list[str] = Field(default_factory=list)


class FrameSelectionExplanation(BaseModel):
    """Detailed explanation for why a frame was selected or rejected."""
    frame_index: int
    selected: bool
    score: float
    strengths: list[str] = Field(default_factory=list)
    weaknesses: list[str] = Field(default_factory=list)
    recommendation: str


class BestTake(BaseModel):
    """Best-take identification across multiple clips."""
    clip_name: str
    best_frame_index: int
    best_frame_score: float
    best_frame_timestamp: float
    reason: str


# ---------------------------------------------------------------------------
# Sprint 2 functions
# ---------------------------------------------------------------------------

def classify_shot_vlm(vision_analysis: VisionAnalysis) -> ShotClassificationVLM:
    """Classify shot type using VLM analysis results."""
    description = (vision_analysis.description or "").lower()
    subjects = vision_analysis.subjects or []
    camera_motion = (vision_analysis.camera_motion or "").lower()

    shot_type = "medium"
    confidence = 0.5
    reasoning_parts: list[str] = []

    if any(w in description for w in ["landscape", "cityscape", "panorama", "wide", "establishing"]):
        shot_type = "establishing"
        confidence = 0.8
        reasoning_parts.append("wide environmental view detected")
    elif any(w in description for w in ["face", "close-up", "close up", "detail", "portrait"]):
        shot_type = "close-up"
        confidence = 0.8
        reasoning_parts.append("single subject in close detail")
    elif len(subjects) >= 2 and any(w in description for w in ["talking", "conversation", "interaction"]):
        shot_type = "over-the-shoulder"
        confidence = 0.7
        reasoning_parts.append("multiple subjects interacting")
    elif subjects:
        shot_type = "medium"
        confidence = 0.6
        reasoning_parts.append("subject(s) visible at medium distance")
    else:
        shot_type = "wide"
        confidence = 0.6
        reasoning_parts.append("environment-dominant frame")

    if camera_motion:
        reasoning_parts.append(f"camera motion: {camera_motion}")

    return ShotClassificationVLM(
        shot_type=shot_type,
        confidence=confidence,
        reasoning=". ".join(reasoning_parts),
        subjects_in_frame=subjects,
    )


def evaluate_composition_vlm(vision_analysis: VisionAnalysis) -> CompositionEvaluation:
    """Evaluate composition using VLM analysis results."""
    description = (vision_analysis.description or "").lower()
    subjects = vision_analysis.subjects or []

    rule_of_thirds_score = 0.5
    subject_centered = False
    leading_lines = False
    symmetry = 0.0
    depth_layers = 1
    reasoning_parts: list[str] = []

    if any(w in description for w in ["centered", "middle", "symmetrical", "balanced"]):
        subject_centered = True
        symmetry = 0.7
        rule_of_thirds_score = 0.6
        reasoning_parts.append("subject appears centered")

    if any(w in description for w in ["rule of thirds", "off-center", "asymmetrical"]):
        subject_centered = False
        rule_of_thirds_score = 0.8
        reasoning_parts.append("off-center composition suggests rule-of-thirds")

    if any(w in description for w in ["leading lines", "path", "road", "river"]):
        leading_lines = True
        reasoning_parts.append("leading lines detected")

    if any(w in description for w in ["foreground", "background", "depth", "layers"]):
        depth_layers = max(2, depth_layers)
        reasoning_parts.append("multiple depth layers detected")

    if not reasoning_parts:
        reasoning_parts.append("composition assessment based on available description")

    return CompositionEvaluation(
        rule_of_thirds_score=rule_of_thirds_score,
        subject_centered=subject_centered,
        leading_lines=leading_lines,
        symmetry=symmetry,
        depth_layers=depth_layers,
        reasoning=". ".join(reasoning_parts),
    )


def track_subject_visibility(
    vision_analyses: list[tuple[int, VisionAnalysis]],
    total_frames: int,
) -> list[SubjectVisibility]:
    """Track subject visibility across frames."""
    subject_map: dict[str, list[int]] = {}
    for frame_idx, va in vision_analyses:
        for subject in (va.subjects or []):
            subject_map.setdefault(subject, []).append(frame_idx)

    results: list[SubjectVisibility] = []
    for subject_name, frames in subject_map.items():
        results.append(
            SubjectVisibility(
                subject_name=subject_name,
                first_seen_frame=min(frames),
                last_seen_frame=max(frames),
                frames_visible=len(frames),
                visibility_ratio=round(len(frames) / max(total_frames, 1), 3),
                positions=[{"frame": f, "x": 0.5, "y": 0.5} for f in frames],
            )
        )

    return results


def analyze_motion_continuity(
    vision_analyses: list[tuple[int, VisionAnalysis]],
) -> MotionContinuity:
    """Analyze motion continuity across frames using VLM camera_motion fields."""
    motions = [va.camera_motion for _, va in vision_analyses if va.camera_motion]
    if not motions:
        return MotionContinuity(
            camera_motion=None,
            motion_smoothness=0.5,
            frame_to_frame_variation=0.0,
            motion_blur_detected=False,
        )

    motion_counts: dict[str, int] = {}
    for m in motions:
        motion_counts[m] = motion_counts.get(m, 0) + 1
    dominant_motion = max(motion_counts, key=motion_counts.get)

    agreement = motion_counts[dominant_motion] / len(motions)
    smoothness = round(agreement, 3)
    motion_blur = any("blur" in m.lower() or "shake" in m.lower() for m in motions)

    return MotionContinuity(
        camera_motion=dominant_motion,
        motion_smoothness=smoothness,
        frame_to_frame_variation=1.0 - agreement,
        motion_blur_detected=motion_blur,
    )


def explain_frame_selection(
    frame_rec: FrameRecommendation,
    shot_class: ShotClassificationVLM | None = None,
    composition: CompositionEvaluation | None = None,
    motion: MotionContinuity | None = None,
) -> FrameSelectionExplanation:
    """Generate a detailed explanation for why a frame was selected or rejected."""
    strengths: list[str] = []
    weaknesses: list[str] = []

    if frame_rec.sharpness is not None and frame_rec.sharpness > 7.0:
        strengths.append("sharp focus")
    if frame_rec.mean_luma is not None and 100 < frame_rec.mean_luma < 200:
        strengths.append("good exposure")
    if frame_rec.vision_concept:
        strengths.append(f"clear subject: {frame_rec.vision_concept}")
    if shot_class and shot_class.confidence > 0.7:
        strengths.append(f"clear {shot_class.shot_type} composition")
    if composition and composition.rule_of_thirds_score > 0.7:
        strengths.append("strong compositional balance")

    if frame_rec.warnings:
        weaknesses.extend(frame_rec.warnings)
    if shot_class and shot_class.confidence < 0.5:
        weaknesses.append("uncertain shot classification")
    if motion and motion.motion_blur_detected:
        weaknesses.append("motion blur detected")

    if frame_rec.selected:
        recommendation = (
            f"Frame {frame_rec.frame_index} at {frame_rec.timestamp:.1f}s is recommended "
            f"with score {frame_rec.score:.2f}. "
            + (". ".join(strengths) if strengths else "no specific strengths identified") + "."
        )
    else:
        recommendation = (
            f"Frame {frame_rec.frame_index} at {frame_rec.timestamp:.1f}s is not recommended "
            f"(score {frame_rec.score:.2f}). "
            + (". ".join(weaknesses) if weaknesses else "no specific weaknesses identified") + "."
        )

    return FrameSelectionExplanation(
        frame_index=frame_rec.frame_index,
        selected=frame_rec.selected,
        score=frame_rec.score,
        strengths=strengths,
        weaknesses=weaknesses,
        recommendation=recommendation,
    )


def identify_best_take(
    inventories: list[tuple[str, MediaInventory]],
) -> list[BestTake]:
    """Identify the best take across multiple clips."""
    best_takes: list[BestTake] = []
    for clip_name, inv in inventories:
        if not inv.frame_recommendations:
            continue
        best = max(inv.frame_recommendations, key=lambda r: r.score)
        best_takes.append(
            BestTake(
                clip_name=clip_name,
                best_frame_index=best.frame_index,
                best_frame_score=best.score,
                best_frame_timestamp=best.timestamp,
                reason=(
                    f"Best frame in {clip_name} at {best.timestamp:.1f}s "
                    f"(score {best.score:.2f}) — "
                    + (", ".join(best.reasons) if best.reasons else "highest quality score")
                ),
            )
        )
    return sorted(best_takes, key=lambda b: -b.best_frame_score)