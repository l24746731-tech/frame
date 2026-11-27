#!/usr/bin/env python3
"""Visual Understanding Engine for FRAME Studio.

Connects Phase 3 Asset Intelligence to actual vision-model analysis.

Analyzes representative frames from video assets using verified multimodal models.

Every semantic description includes analysis provenance and confidence scores.

Where visual analysis is unavailable, reports NOT_ANALYZED rather than inventing
descriptions.

Key design principles:
- Model transparency: model_analysis_available flag always set correctly
- No semantic claims from metadata alone
- Graceful degradation when models unavailable
- Provenance tracking for all analysis results
"""

from __future__ import annotations

import json
import logging
import os
import subprocess
from dataclasses import dataclass, field
from enum import Enum
from typing import Any, Dict, List, Optional

import asyncio

log = logging.getLogger("visual.understanding")


class AnalysisStatus(Enum):
    """Status of visual analysis."""
    ANALYZED = "analyzed"
    NOT_ANALYZED = "not_analyzed"
    FAILED = "failed"
    UNSUPPORTED = "unsupported"


def _normalize_mood(mood) -> str:
    """Normalize mood to a string, handling list[str] from VLM output."""
    if mood is None:
        return ""
    if isinstance(mood, str):
        return mood
    if isinstance(mood, list):
        return " ".join(mood) if mood else ""
    return str(mood)


def _normalize_description(description) -> str:
    """Normalize description to a string."""
    if description is None:
        return ""
    if isinstance(description, str):
        return description
    if isinstance(description, list):
        return " ".join(description) if description else ""
    return str(description) if description else ""


@dataclass
class VisualAnalysis:
    """Structured visual analysis result for a video segment/frame."""
    scene_id: str = ""
    """Identifier of the scene/segment."""
    asset_id: str = ""
    """Identifier of the asset being analyzed."""
    timestamp: float = 0.0
    """Timestamp in seconds into the video."""

    # Described content
    description: str = ""
    """1-3 sentence factual description of what is visible."""

    subjects: List[str] = field(default_factory=list)
    """Main visible subjects (people, objects, places)."""

    actions: List[str] = field(default_factory=list)
    """What is happening in the segment."""

    mood: str = ""
    """Atmosphere words (e.g. calm, lively, rainy, warm)."""

    camera_motion: str = "unknown"
    """one of static/pan/tilt/handheld/walking/gimbal/unknown"""

    notable_events: List[str] = field(default_factory=list)
    """Anything noteworthy for an editor (arrival, food served, ...)."""

    story_roles: List[str] = field(default_factory=list)
    """Possible roles in a story (establishing, detail, transition, action, ending, b-roll)."""

    narrative_values: str = ""
    """Why this segment could matter in a travel/vlog story."""

    # Technical classification
    shot_type: str = ""
    """Establishing shot, Wide shot, Medium shot, Close-up, Detail shot,
    Static shot, Moving shot, Scenic shot, Action shot."""

    # Lighting and visual qualities
    lighting: str = ""
    """Natural daylight, artificial, golden hour, etc."""

    dominant_colours: List[str] = field(default_factory=list)
    """Dominant colours in the frame."""

    visual_mood: str = ""
    """Overall visual mood atmosphere."""

    # Analysis provenance
    analysis_method: str = ""
    """How the analysis was performed (vision_model, ffprobe, etc.)."""

    model_used: str = ""
    """Which vision model was used."""

    model_analysis_available: bool = False
    """Whether a vision model was actually used (critical transparency flag)."""

    confidence: float = 0.0
    """Confidence score for the analysis (0.0 to 1.0)."""

    # Timestamps and references
    frame_references: List[float] = field(default_factory=list)
    """Timestamps of representative frames used."""

    analysis_provenance: List[Dict[str, Any]] = field(default_factory=list)
    """List of analysis steps performed, tools used, timestamps."""


class VisualAnalysisEngine:
    """Engine for analyzing video frames using vision models."""

    def __init__(self,
                 enable_model_analysis: bool = True,
                 vision_model: str = None,
                 working_dir: str = None):
        """Initialize the visual understanding engine.

        Args:
            enable_model_analysis: Whether to attempt model-based analysis.
            vision_model: Specific model to use (None = use configured default).
            working_dir: Directory for derived files (thumbs, analysis cache).
        """
        self.enable_model_analysis = enable_model_analysis
        self.vision_model = vision_model
        self.working_dir = working_dir or os.path.join(
            os.path.expanduser("~"), "FRAME_Studio", "visual_analysis"
        )
        os.makedirs(self.working_dir, exist_ok=True)
        os.makedirs(os.path.join(self.working_dir, "_extracted_frames"), exist_ok=True)
        os.makedirs(os.path.join(self.working_dir, "_analysis_cache"), exist_ok=True)

        # Track model availability
        self.vision_available = False
        self.model_name = "none"

    async def analyze_frame(self,
                          file_path: str,
                          timestamp: float,
                          scene_id: str = "scene_001",
                          asset_id: str = "asset_001") -> Optional[VisualAnalysis]:
        """Analyze a single frame at the given timestamp.

        Args:
            file_path: Absolute path to the video file.
            timestamp: Time in seconds into the video.
            scene_id: Identifier for the scene/segment.
            asset_id: Identifier for the asset.

        Returns:
            VisualAnalysis result or None if analysis unavailable.
        """
        if not self.enable_model_analysis:
            return self._get_not_analyzed(
                scene_id, asset_id, timestamp, "Model analysis disabled"
            )

        # Always attempt to acquire the vision provider
        if not self.vision_available or self.model_name == "none":
            try:
                await self._acquire_vision_provider()
            except Exception:
                pass

        if not self.vision_available:
            return self._get_not_analyzed(
                scene_id, asset_id, timestamp, "Vision model not available"
            )

        try:
            # Extract a frame at the timestamp
            frame_path = self._extract_frame(file_path, timestamp)
            if not frame_path or not os.path.exists(frame_path):
                return self._get_not_analyzed(
                    scene_id, asset_id, timestamp, "Frame extraction failed"
                )

            # Run vision model analysis
            analysis = await self._run_vision_analysis(frame_path, scene_id, asset_id, timestamp)

            # Clean up extracted frame if not caching
            if not self._should_cache_frame():
                try:
                    os.unlink(frame_path)
                except Exception:
                    pass

            return analysis

        except Exception as e:
            log.warning("Visual analysis failed for %s at %s: %s", file_path, timestamp, e)
            # Don't permanently disable the model on transient errors
            return self._get_not_analyzed(
                scene_id, asset_id, timestamp, f"Analysis error: {str(e)[:100]}"
            )

    async def analyze_segment(self,
                            file_path: str,
                            start_ts: float,
                            end_ts: float,
                            scene_id: str = "scene_001",
                            asset_id: str = "asset_001") -> Optional[VisualAnalysis]:
        """Analyze a video segment using multiple representative frames.

        Args:
            file_path: Absolute path to the video file.
            start_ts: Start time in seconds.
            end_ts: End time in seconds.
            scene_id: Identifier for the scene/segment.
            asset_id: Identifier for the asset.

        Returns:
            VisualAnalysis result or None if analysis unavailable.
        """
        if not self.enable_model_analysis:
            return self._get_not_analyzed(
                scene_id, asset_id, start_ts, "Model analysis disabled"
            )

        if not self.vision_available or self.model_name == "none":
            try:
                await self._acquire_vision_provider()
            except Exception:
                pass

        if not self.vision_available:
            return self._get_not_analyzed(
                scene_id, asset_id, start_ts, "Vision model not available"
            )

        if end_ts <= start_ts:
            return self._get_not_analyzed(
                scene_id, asset_id, start_ts, "Invalid segment: end <= start"
            )

        try:
            # Extract multiple representative frames from the segment
            num_frames = 3  # Fixed: 3 representative frames
            frame_interval = (end_ts - start_ts) / (num_frames - 1) if num_frames > 1 else 0

            frame_timestamps = [
                start_ts + i * frame_interval
                for i in range(num_frames)
            ]

            # Analyze each frame
            frame_analyses = []
            for i, ts in enumerate(frame_timestamps):
                frame_path = self._extract_frame(file_path, ts)
                if frame_path and os.path.exists(frame_path):
                    analysis = await self._run_vision_analysis(
                        frame_path, scene_id, asset_id, ts, frame_index=i
                    )
                    if analysis:
                        analysis.frame_references.append(ts)
                        frame_analyses.append(analysis)

                # Clean up intermediate frames
                if not self._should_cache_frame():
                    try:
                        os.unlink(frame_path)
                    except Exception:
                        pass

            if not frame_analyses:
                return self._get_not_analyzed(
                    scene_id, asset_id, start_ts, "No frames could be analyzed"
                )

            # Combine analyses from multiple frames
            combined = self._combine_analyses(frame_analyses, scene_id, asset_id, start_ts)
            combined.frame_references = frame_timestamps

            return combined

        except Exception as e:
            log.warning("Segment analysis failed for %s: %s", file_path, e)
            return self._get_not_analyzed(
                scene_id, asset_id, start_ts, f"Segment analysis error: {str(e)[:100]}"
            )

    def _extract_frame(self, file_path: str, timestamp: float) -> Optional[str]:
        """Extract a frame at the given timestamp from a video file.

        Args:
            file_path: Absolute path to the video file.
            timestamp: Time in seconds.

        Returns:
            Path to the extracted frame image, or None on failure.
        """
        frame_filename = f"frame_ts{timestamp:.2f}.jpg"
        frame_dir = os.path.join(self.working_dir, "_extracted_frames")
        os.makedirs(frame_dir, exist_ok=True)
        frame_path = os.path.join(frame_dir, frame_filename)

        try:
            result = subprocess.run(
                [
                    "ffmpeg", "-i", file_path,
                    "-ss", str(timestamp),
                    "-vframes", "1",
                    "-vf", "scale=320:240",
                    "-q:v", "2",
                    "-y",
                    frame_path,
                ],
                capture_output=True,
                text=True,
                timeout=30,
            )

            if result.returncode == 0 and os.path.exists(frame_path):
                return frame_path
            else:
                log.debug(
                    "Frame extraction failed for %s at %s: stderr=%s",
                    file_path, timestamp, result.stderr[:200]
                )
                return None

        except Exception as e:
            log.warning("Frame extraction exception for %s at %s: %s", file_path, timestamp, e)
            return None

    async def _run_vision_analysis(self, frame_path: str, scene_id: str,
                                   asset_id: str, timestamp: float,
                                   frame_index: int = 0) -> Optional[VisualAnalysis]:
        """Run the vision model analysis on a frame.

        Args:
            frame_path: Path to the extracted frame image.
            scene_id: Identifier for the scene/segment.
            asset_id: Identifier for the asset.
            timestamp: Timestamp of the frame.
            frame_index: Which frame this is (for multi-frame analysis).

        Returns:
            VisualAnalysis result.
        """
        from src.aidirector.ai.services import AIServices
        from src.aidirector.ai.runtime import ModelRuntimeManager
        from src.aidirector.config import load_config
        from src.aidirector.ai.schemas import ImageInput, VisionAnalysis, VisionContext
        from pathlib import Path

        config = load_config()

        # Create runtime and acquire vision provider
        runtime = ModelRuntimeManager(models=config.models)

        try:
            # Check if vision is available
            provider_name = runtime.provider_label("vision")
            log.info("Vision provider: %s", provider_name)

            # Mark vision as available
            self.vision_available = True
            self.model_name = provider_name.split(":", 1)[-1] if ":" in provider_name else provider_name

            # Prepare the image input
            images = [ImageInput(path=Path(frame_path), timestamp=float(timestamp))]

            # Create context
            context = VisionContext(
                segment_id=scene_id,
                asset_name=asset_id,
                recorded_at=None,
                duration=None,
                transcript_excerpt=None,
            )

            # Acquire the vision provider and analyze
            ai_services = AIServices(runtime)
            analysis = await ai_services.understand_segment(images, context)

            # Convert to our VisualAnalysis format
            # Handle the VLM output format: mood is list[str], description is str
            raw_mood = getattr(analysis, 'mood', '') or ''
            raw_description = getattr(analysis, 'description', '') or ''

            va = VisualAnalysis(
                scene_id=scene_id,
                asset_id=asset_id,
                timestamp=timestamp,
                description=_normalize_description(raw_description),
                subjects=getattr(analysis, 'subjects', []) or [],
                actions=getattr(analysis, 'actions', []) or [],
                mood=_normalize_mood(raw_mood),  # Now properly normalized to string
                camera_motion=_normalize_mood(getattr(analysis, 'camera_motion', 'unknown') or 'unknown'),
                notable_events=getattr(analysis, 'notable_events', []) or [],
                story_roles=getattr(analysis, 'story_roles', []) or [],
                narrative_values=_normalize_description(getattr(analysis, 'narrative_values', '') or ''),
                shot_type="",
                lighting="",
                dominant_colours=[],
                visual_mood="",
                analysis_method="vision_model",
                model_used=self.model_name,
                model_analysis_available=True,
                confidence=getattr(analysis, 'confidence', 0.8) if hasattr(analysis, 'confidence') else 0.8,
                analysis_provenance=[
                    {
                        "step": "vision_model_analysis",
                        "tool": "qwen3.5-vl",
                        "model_used": self.model_name,
                        "model_analysis_available": True,
                        "timestamp": __import__("time").time(),
                    }
                ],
            )

            # Classify shot type based on analysis
            va.shot_type = self._classify_shot_type(analysis) if analysis else ""
            va.lighting = self._classify_lighting(analysis) if analysis else ""
            va.dominant_colours = self._extract_dominant_colours(frame_path) if analysis else []
            va.visual_mood = self._derive_visual_mood(analysis) if analysis else ""

            return va

        except Exception as e:
            log.warning("Vision analysis error: %s", e)
            # DONT set vision_available = False here - it's a transient error
            # Just return None and let the caller handle it
            return None
        # Note: we keep the vision provider loaded for the session;
        # do NOT call release_all() here as it would evict the model.

    @staticmethod
    def _classify_shot_type(analysis) -> str:
        """Classify the shot type from vision analysis."""
        if not analysis:
            return ""

        description = _normalize_description(getattr(analysis, 'description', '') or '')
        subjects = getattr(analysis, 'subjects', []) or []

        desc_lower = description.lower()

        # Wide shot indicators
        if any(kw in desc_lower for kw in ["landscape", "wide view", "entire scene", "full view"]):
            return "Wide shot"
        if len(subjects) > 0 and any("landscape" in s.lower() or "environment" in s.lower() for s in subjects):
            return "Wide shot"

        # Establishing shot indicators
        if any(kw in desc_lower for kw in ["opening", "introduction", "beginning", "sets the scene"]):
            return "Establishing shot"

        # Close-up indicators
        if any(kw in desc_lower for kw in ["close-up", "close up", "tight shot", "detail"]):
            return "Close-up"

        # Medium shot (default if nothing else matches)
        return "Medium shot"

    @staticmethod
    def _classify_lighting(analysis) -> str:
        """Classify the lighting from vision analysis."""
        if not analysis:
            return ""

        description = _normalize_description(getattr(analysis, 'description', '') or '')
        mood = _normalize_mood(getattr(analysis, 'mood', '') or '')
        desc_lower = description.lower()
        mood_lower = mood.lower()

        if any(kw in desc_lower for kw in ["sunlight", "daylight", "outdoors", "bright"]):
            return "Natural daylight"
        if any(kw in desc_lower for kw in ["indoor", "inside", "lamps", "artificial"]):
            return "Artificial lighting"
        if any(kw in desc_lower for kw in ["golden hour", "sunset", "sunrise"]):
            return "Golden hour"
        if any(kw in desc_lower for kw in ["night", "dark", "nighttime"]):
            return "Nighttime"
        if any(kw in mood_lower for kw in ["warm", "golden", "sunny"]):
            return "Warm lighting"
        if any(kw in mood_lower for kw in ["cool", "blue", "noir"]):
            return "Cool lighting"

        return "Unknown lighting"

    @staticmethod
    def _extract_dominant_colours(frame_path: str) -> List[str]:
        """Extract dominant colours from a frame image.

        Args:
            frame_path: Path to the frame image.

        Returns:
            List of dominant colour names.
        """
        try:
            result = subprocess.run(
                [
                    "python3", "-c",
                    f'import json\nfrom PIL import Image\n'
                    f'img = Image.open("{frame_path}")\n'
                    f'w, h = img.size\n'
                    f'pixels = list(img.getdata())[:500]\n'
                    f'rgb_vals = []\n'
                    f'for p in pixels:\n'
                    f'    if isinstance(p, tuple) and len(p) >= 3:\n'
                    f'        rgb_vals.append(p[:3])\n'
                    f'    elif isinstance(p, int):\n'
                    f'        pass  # grayscale\n'
                    f'if rgb_vals:\n'
                    f'    avg_r = sum(r for r, g, b in rgb_vals) // len(rgb_vals)\n'
                    f'    avg_g = sum(g for r, g, b in rgb_vals) // len(rgb_vals)\n'
                    f'    avg_b = sum(b for r, g, b in rgb_vals) // len(rgb_vals)\n'
                    f'    print(json.dumps({"avg_r": avg_r, "avg_g": avg_g, "avg_b": avg_b}))\n'
                    f'else:\n'
                    f'    print(json.dumps({"avg_r": 128, "avg_g": 128, "avg_b": 128}))'
                ],
                capture_output=True,
                text=True,
                timeout=15,
            )

            if result.returncode == 0:
                colour_data = json.loads(result.stdout)
                avg_r = colour_data.get("avg_r", 128)
                avg_g = colour_data.get("avg_g", 128)
                avg_b = colour_data.get("avg_b", 128)

                # Map RGB to named colours (simplified)
                colours = []
                if avg_r > 200 and avg_g < 100 and avg_b < 100:
                    colours.append("red")
                elif avg_g > 200 and avg_r < 100 and avg_b < 100:
                    colours.append("green")
                elif avg_b > 200 and avg_r < 100 and avg_g < 100:
                    colours.append("blue")
                elif avg_r > 150 and avg_g > 150 and avg_b < 100:
                    colours.append("yellow")
                elif avg_r > 150 and avg_g < 50 and avg_b < 50:
                    colours.append("orange")
                elif avg_r > 180 and avg_g > 180 and avg_b > 180:
                    colours.append("white")
                elif avg_r < 50 and avg_g < 50 and avg_b < 50:
                    colours.append("black")
                else:
                    colours.append(f"rgb({avg_r},{avg_g},{avg_b})")

                return colours

        except Exception:
            pass

        return []

    @staticmethod
    def _derive_visual_mood(analysis) -> str:
        """Derive the visual mood from analysis results."""
        if not analysis:
            return ""

        mood = _normalize_mood(getattr(analysis, 'mood', '') or '')
        description = _normalize_description(getattr(analysis, 'description', '') or '')

        mood_lower = mood.lower()
        desc_lower = description.lower()

        # Combine mood from model and description
        combined = " ".join([mood, description])

        if any(kw in combined for kw in ["calm", "peaceful", "serene", "quiet"]):
            return "calm"
        if any(kw in combined for kw in ["lively", "energetic", "exciting"]):
            return "energetic"
        if any(kw in combined for kw in ["rainy", "stormy", "gloomy"]):
            return "gloomy"
        if any(kw in combined for kw in ["warm", "golden", "sunny"]):
            return "warm"
        if any(kw in combined for kw in ["cool", "blue", "crisp"]):
            return "cool"
        if any(kw in combined for kw in ["dramatic", "intense", "tense"]):
            return "dramatic"

        return "unknown"

    @staticmethod
    def _combine_analyses(analyses: list, scene_id: str, asset_id: str,
                         start_ts: float) -> VisualAnalysis:
        """Combine multiple frame analyses into a segment-level analysis."""
        if not analyses:
            return VisualAnalysis._get_not_analyzed_static(
                scene_id, asset_id, start_ts, "No analyses to combine"
            )

        # Use the first analysis as base, merge information from others
        base = analyses[0]

        # Merge subjects (union)
        all_subjects = set(base.subjects)
        for a in analyses[1:]:
            all_subjects.update(a.subjects)

        # Merge actions (union)
        all_actions = set(base.actions)
        for a in analyses[1:]:
            all_actions.update(a.actions)

        # Use the most common mood
        all_moods = [a.mood for a in analyses if a.mood]
        merged_mood = max(set(all_moods), key=all_moods.count) if all_moods else ""

        # Merge notable events (union)
        all_events = set(base.notable_events)
        for a in analyses[1:]:
            all_events.update(a.notable_events)

        # Merge story roles (union)
        all_story_roles = set(base.story_roles)
        for a in analyses[1:]:
            all_story_roles.update(a.story_roles)

        # Create combined analysis
        combined = VisualAnalysis(
            scene_id=scene_id,
            asset_id=asset_id,
            timestamp=start_ts,
            description=base.description or "",
            subjects=list(all_subjects),
            actions=list(all_actions),
            mood=merged_mood or base.mood,
            camera_motion=base.camera_motion,
            notable_events=list(all_events),
            story_roles=list(all_story_roles),
            narrative_values=base.narrative_values or "",
            shot_type=base.shot_type or "",
            lighting=base.lighting or "",
            dominant_colours=base.dominant_colours,
            visual_mood=merged_mood or base.visual_mood or "",
            analysis_method=base.analysis_method,
            model_used=base.model_used,
            model_analysis_available=base.model_analysis_available,
            confidence=max(a.confidence for a in analyses),
            frame_references=base.frame_references,
            analysis_provenance=base.analysis_provenance,
        )

        return combined

    @staticmethod
    def _get_not_analyzed_static(scene_id: str, asset_id: str, timestamp: float,
                                  reason: str) -> VisualAnalysis:
        """Return a NOT_ANALYZED result (static method)."""
        return VisualAnalysis(
            scene_id=scene_id,
            asset_id=asset_id,
            timestamp=timestamp,
            description="",
            subjects=[],
            actions=[],
            mood="",
            camera_motion="unknown",
            notable_events=[],
            story_roles=[],
            narrative_values="",
            shot_type="",
            lighting="",
            dominant_colours=[],
            visual_mood="",
            analysis_method="not_analyzed",
            model_used="none",
            model_analysis_available=False,
            confidence=0.0,
            analysis_provenance=[
                {
                    "step": "not_analyzed",
                    "reason": reason,
                    "timestamp": __import__("time").time(),
                }
            ],
        )

    def _should_cache_frame(self) -> bool:
        """Whether to cache the extracted frame for reuse."""
        # Cache frames by default; can be disabled for one-shot analysis
        return True

    def _get_not_analyzed(self, scene_id: str, asset_id: str, timestamp: float,
                          reason: str) -> VisualAnalysis:
        """Return a NOT_ANALYZED result."""
        return VisualAnalysis(
            scene_id=scene_id,
            asset_id=asset_id,
            timestamp=timestamp,
            description="",
            subjects=[],
            actions=[],
            mood="",
            camera_motion="unknown",
            notable_events=[],
            story_roles=[],
            narrative_values="",
            shot_type="",
            lighting="",
            dominant_colours=[],
            visual_mood="",
            analysis_method="not_analyzed",
            model_used="none",
            model_analysis_available=False,
            confidence=0.0,
            analysis_provenance=[
                {
                    "step": "not_analyzed",
                    "reason": reason,
                    "timestamp": __import__("time").time(),
                }
            ],
        )

    async def _acquire_vision_provider(self):
        """Acquire the vision provider, loading it if necessary."""
        from src.aidirector.ai.runtime import ModelRuntimeManager
        from src.aidirector.config import load_config

        config = load_config()
        runtime = ModelRuntimeManager(models=config.models)
        try:
            provider = await runtime.acquire('vision')
            model_name = getattr(provider, 'name', 'unknown')
            # Store provider reference for the session
            self._vision_provider = provider
            self.vision_available = True
            self.model_name = model_name
            log.info("Vision provider acquired: %s", model_name)
        except Exception as e:
            log.warning("Failed to acquire vision provider: %s", e)
            self.vision_available = False
            self.model_name = "none"
            return None


# Example usage
if __name__ == "__main__":
    import asyncio

    async def main():
        engine = VisualAnalysisEngine(enable_model_analysis=True)

        test_video = r"C:\davinci ai\_VideoProductionStudio\_StudioEngine\AI_Director\sprint9_output\clip_0.mp4"

        # Test analyze_frame
        print("=== TEST: analyze_frame ===")
        result = await engine.analyze_frame(test_video, 1.0)
        if result:
            print(f"model_analysis_available: {result.model_analysis_available}")
            print(f"description: {result.description[:80] if result.description else 'N/A'}")
            print(f"shot_type: {result.shot_type}")
            print(f"lighting: {result.lighting}")
            print(f"visual_mood: {result.visual_mood}")
            print(f"analysis_method: {result.analysis_method}")
            print(f"model_used: {result.model_used}")
            print(f"mood: {result.mood}")
        else:
            print("Analysis returned None")

        # Test analyze_segment
        print()
        print("=== TEST: analyze_segment ===")
        result2 = await engine.analyze_segment(test_video, 0.0, 2.0)
        if result2:
            print(f"model_analysis_available: {result2.model_analysis_available}")
            print(f"description: {result2.description[:80] if result2.description else 'N/A'}")
            print(f"shot_type: {result2.shot_type}")
            print(f"lighting: {result2.lighting}")
            print(f"visual_mood: {result2.visual_mood}")
            print(f"analysis_method: {result2.analysis_method}")
            print(f"model_used: {result2.model_used}")
            print(f"frame_references: {result2.frame_references}")
            print(f"analysis provenance: {result2.analysis_provenance}")
        else:
            print("Segment analysis returned None")

        print()
        print("=== VISUAL ENGINE TESTS COMPLETE ===")

    asyncio.run(main())