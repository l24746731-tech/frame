#!/usr/bin/env python3
"""PHASE 5G — Titles, Graphics and Visual Effects Placement.

Places titles, graphics, and visual effects on the timeline based on
Visual Style Director and Effects Director recommendations.

Does NOT invent location names or personal details — uses only content
from the creative brief and director outputs.
"""

from __future__ import annotations

from typing import Any

from timeline_contracts import (
    EffectPlacement,
    ExtendedTimeline,
    TimelineClipPlacement,
    EFFECT_STATUS_PLANNED,
)


class TitlesGraphicsEffectsPlacer:
    """Places titles, graphics, and visual effects on the timeline."""

    def __init__(self, fps: float = 30.0, resolution: tuple[int, int] = (1920, 1080)):
        self.fps = fps
        self.resolution = resolution
        self.safe_frame_margin = 0.05  # 5% safe frame margin

    def place_titles(
        self,
        timeline: ExtendedTimeline,
        visual_style: dict[str, Any],
        creative_brief: dict[str, Any],
        placements: list[TimelineClipPlacement],
    ) -> ExtendedTimeline:
        """Place opening titles, lower thirds, and end credits.

        Args:
            timeline: The timeline to update.
            visual_style: Visual Style Director output (typography settings).
            creative_brief: Creative brief (may contain titles).
            placements: Clip placements for positioning context.

        Returns:
            Updated timeline with titles placed.
        """
        titles: list[dict[str, Any]] = []

        # Extract typography settings
        typography = visual_style.get("typography", {}) if isinstance(visual_style, dict) else {}
        font_family = typography.get("font_family", "serif")
        font_size = typography.get("font_size", 48)
        font_color = typography.get("font_color", "#FFFFFF")
        alignment = typography.get("alignment", "center")
        margin = typography.get("margin", 25.0)

        # Opening title
        brief_titles = creative_brief.get("titles", "") if isinstance(creative_brief, dict) else ""
        opening_content = brief_titles[:80] if brief_titles else "Opening"

        if placements:
            first = placements[0]
            titles.append(self._create_title(
                title_id="title_opening",
                content=opening_content,
                track_id="V3",
                timeline_start=0.0,
                duration=min(3.0, first.duration),
                entry_animation="fade",
                exit_animation="fade",
                position="center",
                scale=1.0,
                font_family=font_family,
                font_size=font_size,
                font_color=font_color,
                alignment=alignment,
                margin=margin,
                safe_frame=True,
                reason="Opening title from creative brief",
            ))

        # Lower thirds for clips with captions
        for p in placements:
            if p.caption_text:
                titles.append(self._create_title(
                    title_id=f"lower_third_{p.clip_index}",
                    content=p.caption_text[:80],
                    track_id="V3",
                    timeline_start=p.timeline_start,
                    duration=p.caption_duration,
                    entry_animation="slide_up",
                    exit_animation="slide_down",
                    position="bottom_left",
                    scale=1.0,
                    font_family=font_family,
                    font_size=max(24, font_size - 12),
                    font_color=font_color,
                    alignment="left",
                    margin=margin,
                    safe_frame=True,
                    reason=f"Lower third for {p.segment_id}",
                ))

        # End credits
        if placements and brief_titles:
            last = placements[-1]
            titles.append(self._create_title(
                title_id="title_end",
                content=brief_titles[:80],
                track_id="V3",
                timeline_start=max(0.0, last.timeline_end - 3.0),
                duration=3.0,
                entry_animation="fade",
                exit_animation="fade",
                position="center",
                scale=1.0,
                font_family=font_family,
                font_size=font_size,
                font_color=font_color,
                alignment=alignment,
                margin=margin,
                safe_frame=True,
                reason="End credits",
            ))

        timeline.titles = titles
        return timeline

    def place_graphics(
        self,
        timeline: ExtendedTimeline,
        visual_style: dict[str, Any],
        placements: list[TimelineClipPlacement],
    ) -> ExtendedTimeline:
        """Place graphics overlays (lower thirds, logos, etc.).

        Graphics are placed on V2/V3 tracks and checked for safe frame
        compliance.
        """
        graphics: list[dict[str, Any]] = []
        graphics_settings = visual_style.get("graphics", {}) if isinstance(visual_style, dict) else {}

        # Lower third graphics
        if graphics_settings.get("lower_third", True):
            for p in placements:
                if p.caption_text:
                    graphics.append({
                        "graphic_id": f"graphic_lower_third_{p.clip_index}",
                        "graphic_type": "lower_third",
                        "track_id": "V2",
                        "timeline_start": p.timeline_start,
                        "duration": p.caption_duration,
                        "position": "bottom_left",
                        "safe_frame": True,
                        "content": p.caption_text[:80],
                        "reason": f"Lower third graphic for {p.segment_id}",
                    })

        # End credits graphics
        if graphics_settings.get("end_credits", True) and placements:
            last = placements[-1]
            graphics.append({
                "graphic_id": "graphic_end_credits",
                "graphic_type": "end_credits",
                "track_id": "V3",
                "timeline_start": max(0.0, last.timeline_end - 3.0),
                "duration": 3.0,
                "position": "center",
                "safe_frame": True,
                "content": "End Credits",
                "reason": "End credits graphic",
            })

        # Logo placeholder
        if graphics_settings.get("logo_placeholder", True):
            graphics.append({
                "graphic_id": "graphic_logo",
                "graphic_type": "logo",
                "track_id": "V2",
                "timeline_start": 0.0,
                "duration": timeline.duration,
                "position": "top_right",
                "safe_frame": True,
                "content": "[Logo]",
                "reason": "Channel logo placeholder",
            })

        # Add graphics to timeline (extend titles list or separate)
        timeline.titles.extend(graphics)
        return timeline

    def place_effects(
        self,
        timeline: ExtendedTimeline,
        effects_plan: dict[str, Any],
        placements: list[TimelineClipPlacement],
    ) -> ExtendedTimeline:
        """Convert Effects Director recommendations into timeline effect
        placements with capability-aware execution instructions.

        Args:
            timeline: The timeline to update.
            effects_plan: Effects Director output.
            placements: Clip placements for targeting.

        Returns:
            Updated timeline with effects placed.
        """
        effects: list[EffectPlacement] = []

        if not isinstance(effects_plan, dict):
            return timeline

        # Extract effect lists from effects plan
        light_leaks = effects_plan.get("light_leaks", [])
        lens_flares = effects_plan.get("lens_flares", [])
        cinematic_overlays = effects_plan.get("cinematic_overlays", [])
        motion_blur = effects_plan.get("motion_blur", {})
        parallax = effects_plan.get("parallax", {})

        # Apply light leak to first clip
        if light_leaks and placements:
            first = placements[0]
            for i, ll in enumerate(light_leaks[:1]):
                effects.append(EffectPlacement(
                    effect_id=f"light_leak_{first.clip_index}_{i}",
                    effect_type="light_leak",
                    target_type="clip",
                    target_id=str(first.clip_index),
                    start_frame=round(first.timeline_start * self.fps),
                    end_frame=round((first.timeline_start + min(2.0, first.duration)) * self.fps),
                    parameters={
                        "intensity": ll.get("intensity", 0.3),
                        "color": ll.get("color", "warm"),
                        "position": ll.get("position", "center"),
                        "duration": ll.get("duration", 2.0),
                        "fade_in": ll.get("fade_in", 0.5),
                        "fade_out": ll.get("fade_out", 0.5),
                    },
                    required_capability="overlay_blend",
                    execution_method="blend_overlay_filter",
                    fallback="none",
                    processing_cost="low",
                    status=EFFECT_STATUS_PLANNED,
                ))

        # Apply lens flare
        if lens_flares and placements:
            target_idx = min(1, len(placements) - 1)
            target = placements[target_idx]
            for i, lf in enumerate(lens_flares[:1]):
                effects.append(EffectPlacement(
                    effect_id=f"lens_flare_{target.clip_index}_{i}",
                    effect_type="lens_flare",
                    target_type="clip",
                    target_id=str(target.clip_index),
                    start_frame=round(target.timeline_start * self.fps),
                    end_frame=round(target.timeline_end * self.fps),
                    parameters={
                        "intensity": lf.get("intensity", 0.3),
                        "position": lf.get("position", "highlight"),
                        "type": lf.get("type", "optical"),
                        "color": lf.get("color", "white"),
                        "zoom": lf.get("zoom", 1.0),
                    },
                    required_capability="optical_flare",
                    execution_method="lens_flare_filter",
                    fallback="none",
                    processing_cost="medium",
                    status=EFFECT_STATUS_PLANNED,
                ))

        # Apply cinematic overlay to last clip
        if cinematic_overlays and placements:
            last = placements[-1]
            for i, co in enumerate(cinematic_overlays[:1]):
                effects.append(EffectPlacement(
                    effect_id=f"cinematic_overlay_{last.clip_index}_{i}",
                    effect_type=co.get("overlay_type", "vintage"),
                    target_type="clip",
                    target_id=str(last.clip_index),
                    start_frame=round(last.timeline_start * self.fps),
                    end_frame=round(last.timeline_end * self.fps),
                    parameters={
                        "intensity": co.get("intensity", 0.2),
                        "color": co.get("color", "sepia"),
                        "opacity": co.get("opacity", 0.4),
                        "duration": co.get("duration", -1),
                        "start_time": co.get("start_time", 0.0),
                    },
                    required_capability="color_overlay",
                    execution_method="blend_overlay_filter",
                    fallback="none",
                    processing_cost="low",
                    status=EFFECT_STATUS_PLANNED,
                ))

        # Apply motion blur to all clips
        if motion_blur and placements:
            for p in placements:
                effects.append(EffectPlacement(
                    effect_id=f"motion_blur_{p.clip_index}",
                    effect_type="motion_blur",
                    target_type="clip",
                    target_id=str(p.clip_index),
                    start_frame=round(p.timeline_start * self.fps),
                    end_frame=round(p.timeline_end * self.fps),
                    parameters={
                        "shutter_angle": motion_blur.get("shutter_angle", 180.0),
                        "blur_length": motion_blur.get("blur_length", 1.0),
                        "direction": motion_blur.get("direction", "forward"),
                        "quality": motion_blur.get("quality", "high"),
                    },
                    required_capability="motion_blur",
                    execution_method="motion_blur_filter",
                    fallback="none",
                    processing_cost="medium",
                    status=EFFECT_STATUS_PLANNED,
                ))

        # Apply parallax to all clips
        if parallax and placements:
            for p in placements:
                effects.append(EffectPlacement(
                    effect_id=f"parallax_{p.clip_index}",
                    effect_type="parallax",
                    target_type="clip",
                    target_id=str(p.clip_index),
                    start_frame=round(p.timeline_start * self.fps),
                    end_frame=round(p.timeline_end * self.fps),
                    parameters={
                        "depth_factor": parallax.get("depth_factor", 1.0),
                        "horizontal_speed": parallax.get("horizontal_speed", 1.0),
                        "vertical_speed": parallax.get("vertical_speed", 1.0),
                        "center_x": parallax.get("center_x", 0.5),
                        "center_y": parallax.get("center_y", 0.5),
                    },
                    required_capability="parallax_composite",
                    execution_method="parallax_filter",
                    fallback="none",
                    processing_cost="high",
                    status=EFFECT_STATUS_PLANNED,
                ))

        # Merge with existing effects
        existing = timeline.effects or []
        timeline.effects = existing + effects
        return timeline

    def validate_safe_frame(
        self,
        titles: list[dict[str, Any]],
        resolution: tuple[int, int] = (1920, 1080),
    ) -> list[dict[str, Any]]:
        """Validate that titles and graphics remain within the safe frame.

        Returns a list of validation result dicts.
        """
        results: list[dict[str, Any]] = []
        width, height = resolution
        margin_x = width * self.safe_frame_margin
        margin_y = height * self.safe_frame_margin

        for title in titles:
            position = title.get("position", "center")
            content_len = len(title.get("content", ""))
            font_size = title.get("font_size", 48)

            # Estimate text width (rough approximation)
            estimated_width = content_len * font_size * 0.6
            estimated_height = font_size * 1.2

            status = "PASS"
            explanation = ""
            suggested = ""

            if position in ("center", "top_center", "bottom_center"):
                # Centered titles need horizontal space
                if estimated_width > width - 2 * margin_x:
                    status = "WARNING"
                    explanation = f"Title '{title.get('content', '')[:30]}' may exceed safe frame width"
                    suggested = "Reduce font size or shorten text"
            elif position in ("bottom_left", "top_left"):
                if estimated_width > width - margin_x:
                    status = "WARNING"
                    explanation = f"Left-aligned title may exceed safe frame"
                    suggested = "Reduce font size or move to center"
            elif position in ("bottom_right", "top_right"):
                if estimated_width > width - margin_x:
                    status = "WARNING"
                    explanation = f"Right-aligned title may exceed safe frame"
                    suggested = "Reduce font size or move to center"

            results.append({
                "title_id": title.get("title_id", title.get("graphic_id", "unknown")),
                "check": "safe_frame",
                "status": status,
                "evidence": f"Position: {position}, estimated width: {estimated_width:.0f}px, safe width: {width - 2 * margin_x:.0f}px",
                "explanation": explanation or "Title within safe frame",
                "suggested_correction": suggested,
            })

        return results

    def _create_title(
        self,
        title_id: str,
        content: str,
        track_id: str,
        timeline_start: float,
        duration: float,
        entry_animation: str,
        exit_animation: str,
        position: str,
        scale: float,
        font_family: str,
        font_size: int,
        font_color: str,
        alignment: str = "center",
        margin: float = 25.0,
        safe_frame: bool = True,
        reason: str = "",
    ) -> dict[str, Any]:
        """Create a title dictionary."""
        return {
            "title_id": title_id,
            "content": content,
            "track_id": track_id,
            "timeline_start": timeline_start,
            "duration": duration,
            "entry_animation": entry_animation,
            "exit_animation": exit_animation,
            "position": position,
            "scale": scale,
            "font_family": font_family,
            "font_size": font_size,
            "font_color": font_color,
            "alignment": alignment,
            "margin": margin,
            "safe_frame": safe_frame,
            "reason": reason,
        }


def create_titles_graphics_effects_placer(
    fps: float = 30.0,
    resolution: tuple[int, int] = (1920, 1080),
) -> TitlesGraphicsEffectsPlacer:
    """Factory function for creating a titles/graphics/effects placer."""
    return TitlesGraphicsEffectsPlacer(fps=fps, resolution=resolution)
