"""AI Director integration for Sprint 11: Unified Production Engine.

Coordinates all specialist engines through the production orchestrator.
"""

from __future__ import annotations

import json
import logging
import math
import subprocess
from pathlib import Path
from typing import Any, Dict, List, Optional

log = logging.getLogger("director.sprint11")

from .production_orchestrator import ProductionOrchestrator, ProductionPlan, StageStatus
from .creative_planner import create_production_plan, ProductionPlanSpec, get_available_profiles
from .integration_layer import get_registry
from .media.intelligence import detect_scenes_ffmpeg, score_frame_technical, compute_quality_score
from . import production_render as render


# ---------------------------------------------------------------------------
# Director Sprint 11 — Unified Production
# ---------------------------------------------------------------------------

class UnifiedProductionDirector:
    """Unified AI Director for Sprint 11 production orchestration."""

    def __init__(self):
        self.orchestrator = ProductionOrchestrator()
        self.registry = get_registry()
        # Keep DAG executors and their in-memory render context available so a
        # caller can approve the final export and resume the same production.
        self._executors_by_project: Dict[str, Dict[str, Any]] = {}
        self._output_dirs: Dict[str, str] = {}

    def create_production(
        self,
        brief: str,
        profile: str = "cinematic_travel",
        footage_paths: Optional[List[str]] = None,
        output_dir: str = ".",
    ) -> Dict[str, Any]:
        """Create and execute a complete production from a creative brief.

        Args:
            brief: Creative instruction
            profile: Production profile
            footage_paths: List of footage file paths
            output_dir: Output directory

        Returns:
            Dict with production results
        """
        # Step 1: Create production plan
        plan_spec = create_production_plan(brief, profile=profile)

        # Step 2: Create orchestrator plan
        prod_plan = self.orchestrator.create_plan(
            project_id=plan_spec.project_id,
            title=plan_spec.title,
            objective=plan_spec.objective,
            creative_style=plan_spec.creative_style,
            target_duration=plan_spec.target_duration,
            aspect_ratio=plan_spec.aspect_ratio,
            resolution=plan_spec.resolution,
            fps=plan_spec.fps,
        )

        # Step 3: Determine available capabilities
        available = self.registry.get_available()
        log.info("Available adapters: %s", available)

        # Step 4: Build executors based on available adapters
        executors = self._build_executors(plan_spec, available, footage_paths, output_dir, brief=brief)

        # Store executor/context closures for the explicit approval/resume step.
        self._executors_by_project[plan_spec.project_id] = executors
        self._output_dirs[plan_spec.project_id] = str(Path(output_dir).expanduser().resolve())

        # Step 5: Execute plan
        result = self.orchestrator.execute_plan(plan_spec.project_id, executors)

        # Step 6: Get final status
        status = self.orchestrator.get_status(plan_spec.project_id)

        return {
            "project_id": plan_spec.project_id,
            "plan": plan_spec,
            "execution": result,
            "status": status,
            "available_adapters": available,
            "completion_status": result.get("status", "unknown"),
            "outputs": {k: v for stage in status.get("stages", []) for k, v in (stage.get("outputs") or {}).items()},
            "limitations": [
                "Shot selection and story mapping are technical/template driven; semantic VLM story understanding is not applied in this assembly pass.",
                "The built-in renderer is an FFmpeg SDR/H.264 assembly pipeline, not a replacement for a full Resolve colour-managed finishing or Blender VFX/CGI workflow.",
                "Requested effects outside the supported safe FFmpeg subset remain review-gated. Final publishing requires explicit approval after the preview/QC stages."
            ],
        }

    def _build_executors(
        self,
        plan_spec: ProductionPlanSpec,
        available: List[str],
        footage_paths: Optional[List[str]],
        output_dir: str,
        brief: Optional[str] = None,
    ) -> Dict[str, Any]:
        """Build a real source-to-preview pipeline with truthful capability gates.

        The early stages create the media manifest, shot shortlist, story map and
        EDL proposal. The downstream stages then reframe, optionally apply a
        supported VFX treatment, grade, add an opening title when requested,
        mix source audio, assemble an H.264 draft, fully decode/QC it, and make a
        lightweight review proxy. The final publish stage is approval-gated.
        """
        out = Path(output_dir).expanduser().resolve()
        out.mkdir(parents=True, exist_ok=True)
        inputs = [Path(p).expanduser().resolve() for p in (footage_paths or [])]
        context: Dict[str, Any] = {
            "assets": [], "asset_meta": {}, "shots": [], "selected_shots": [],
            "story": {}, "timeline": {}, "clips": [], "audio": None,
            "master": None, "qc": None, "preview": None,
        }
        brief_lower = str(plan_spec.objective).lower()
        # Keep the original user brief as a separate signal; objective can be rewritten by the planner.
        brief_text = str(brief or getattr(plan_spec, "objective", ""))
        width, height = tuple(map(int, plan_spec.resolution))
        fps = int(plan_spec.fps)

        def media_analysis_executor(stage):
            if not inputs:
                return {"status": "failed", "error": "No source footage paths were supplied."}
            if len(inputs) > 100:
                return {"status": "failed", "error": "A single production is limited to 100 source videos."}
            missing = [str(p) for p in inputs if not p.is_file()]
            if missing:
                return {"status": "failed", "error": "Source files are missing: " + "; ".join(missing[:10])}
            assets, asset_meta = [], {}
            for index, path in enumerate(inputs, 1):
                probe = subprocess.run(
                    ["ffprobe", "-v", "error", "-show_entries", "format=duration:stream=codec_type,width,height,avg_frame_rate,duration,codec_name", "-of", "json", str(path)],
                    capture_output=True, text=True, timeout=60, check=False,
                )
                if probe.returncode != 0:
                    return {"status": "failed", "error": f"FFprobe failed for {path.name}: {probe.stderr[-1000:]}"}
                data = json.loads(probe.stdout or "{}")
                video = next((x for x in data.get("streams", []) if x.get("codec_type") == "video"), None)
                if not video:
                    return {"status": "failed", "error": f"No video stream found in {path.name}."}
                duration = float(data.get("format", {}).get("duration") or video.get("duration") or 0)
                rate = str(video.get("avg_frame_rate") or "30/1")
                try:
                    num, den = rate.split("/", 1)
                    fps_source = float(num) / max(float(den), 1.0)
                except (ValueError, ZeroDivisionError):
                    fps_source = 30.0
                fps_source = fps_source if 1.0 <= fps_source <= 120.0 else 30.0
                if duration <= 0:
                    return {"status": "failed", "error": f"Could not determine positive duration for {path.name}."}
                scene_breaks = detect_scenes_ffmpeg(path, threshold=0.30)
                boundaries = [0.0]
                boundaries.extend(float(max(0, item.start_frame)) / fps_source for item in scene_breaks)
                boundaries = sorted({round(min(duration, max(0.0, t)), 3) for t in boundaries})
                if boundaries[-1] >= duration:
                    boundaries = boundaries[:-1]
                ranges = [(a, b) for a, b in zip(boundaries, boundaries[1:] + [duration]) if b - a >= 0.75]
                if not ranges:
                    ranges = [(0.0, duration)]
                if len(ranges) > 8:
                    positions = [round(i * (len(ranges) - 1) / 7) for i in range(8)]
                    ranges = [ranges[i] for i in sorted(set(positions))]
                for start_s, end_s in ranges:
                    midpoint = min(max(start_s + 0.05, (start_s + end_s) / 2), max(0.0, duration - 0.05))
                    try:
                        frame_quality = score_frame_technical(path, midpoint)
                        score, reasons, warnings = compute_quality_score(frame_quality)
                    except Exception as exc:
                        score, reasons, warnings = 0.0, [], [f"technical_score_unavailable: {exc}"]
                    context["shots"].append({
                        "source_path": str(path), "source_name": path.name,
                        "source_in": round(start_s, 3), "source_out": round(end_s, 3),
                        "duration": round(end_s - start_s, 3), "sample_timestamp": round(midpoint, 3),
                        "technical_score": score, "score_method": "opencv_laplacian_luma_clipping",
                        "score_reasons": reasons, "score_warnings": warnings,
                    })
                has_audio = any(x.get("codec_type") == "audio" for x in data.get("streams", []))
                meta = {
                    "path": str(path), "name": path.name, "duration": duration,
                    "width": int(video.get("width") or 0), "height": int(video.get("height") or 0),
                    "fps": round(fps_source, 3), "video_codec": video.get("codec_name"),
                    "has_audio": has_audio, "scene_break_count": len(scene_breaks), "candidate_shots": len(ranges),
                }
                assets.append(meta)
                asset_meta[str(path)] = meta
                stage.progress = index / len(inputs)
            context["assets"] = assets
            context["asset_meta"] = asset_meta
            report = {"project_id": plan_spec.project_id, "method": "ffprobe + FFmpeg scdet + OpenCV Laplacian/luma/clipping (no VLM)", "assets": assets, "candidate_shot_count": len(context["shots"])}
            target = out / "media_analysis.json"
            target.write_text(json.dumps(report, indent=2), encoding="utf-8")
            return {"status": "completed", "asset_count": len(assets), "candidate_shots": len(context["shots"]), "outputs": {"media_analysis": str(target)}}

        def shot_selection_executor(stage):
            if not context["shots"]:
                return {"status": "failed", "error": "Media analysis produced no candidate shots."}
            by_source: Dict[str, List[dict]] = {}
            for shot in context["shots"]:
                by_source.setdefault(shot["source_path"], []).append(shot)
            selected = []
            for source_shots in by_source.values():
                selected.append(sorted(source_shots, key=lambda x: x["technical_score"], reverse=True)[0])
            selected_ids = {id(x) for x in selected}
            remaining = sorted((x for x in context["shots"] if id(x) not in selected_ids), key=lambda x: x["technical_score"], reverse=True)
            selected.extend(remaining[:max(0, 24 - len(selected))])
            selected.sort(key=lambda x: (inputs.index(Path(x["source_path"])), x["source_in"]))
            context["selected_shots"] = selected
            target = out / "shot_selection.json"
            payload = {
                "selection_method": "coverage_first_then_technical_score",
                "limitations": ["No VLM semantic/story understanding was used.", "Ranking is based on sampled focus, luminance and clipping, not subject/story relevance."],
                "selected_count": len(selected), "shots": selected,
            }
            target.write_text(json.dumps(payload, indent=2), encoding="utf-8")
            return {"status": "completed", "selected_shots": len(selected), "outputs": {"shot_selection": str(target)}}

        def story_structure_executor(stage):
            selected = context.get("selected_shots", [])
            if not selected:
                return {"status": "failed", "error": "No shots are available to structure."}
            beats = ["opening", "establishing", "development", "highlight", "resolution"]
            story = []
            for idx, shot in enumerate(selected):
                slot = min(len(beats) - 1, math.floor(idx * len(beats) / max(1, len(selected))))
                story.append({**shot, "story_beat": beats[slot]})
            context["story"] = {"method": "profile_template_not_llm", "objective": plan_spec.objective, "creative_style": plan_spec.creative_style, "beats": story}
            target = out / "story_structure.json"
            target.write_text(json.dumps(context["story"], indent=2), encoding="utf-8")
            return {"status": "completed", "story_beats": len(story), "outputs": {"story_structure": str(target)}}

        def timeline_compilation_executor(stage):
            shots = context.get("story", {}).get("beats", [])
            if not shots:
                return {"status": "failed", "error": "Story structure is empty; cannot compile a timeline."}
            target_duration = float(plan_spec.target_duration)
            source_total = sum(float(x["duration"]) for x in shots)
            scale = min(1.0, target_duration / source_total) if source_total > 0 else 1.0
            clips, timeline_cursor = [], 0.0
            def tc(seconds: float) -> str:
                frames = max(0, int(round(seconds * fps)))
                hh, rem = divmod(frames, fps * 3600)
                mm, rem = divmod(rem, fps * 60)
                ss, ff = divmod(rem, fps)
                return f"{hh:02d}:{mm:02d}:{ss:02d}:{ff:02d}"
            lines = [f"TITLE: {plan_spec.title}", "FCM: NON-DROP FRAME", ""]
            for idx, shot in enumerate(shots, 1):
                duration = float(shot["duration"]) * scale
                source_in = float(shot["source_in"])
                source_out = source_in + duration
                clip = {
                    "index": idx, "source_path": shot["source_path"],
                    "source_in": round(source_in, 3), "source_out": round(source_out, 3),
                    "duration": round(duration, 3), "timeline_start": round(timeline_cursor, 3),
                    "timeline_end": round(timeline_cursor + duration, 3), "story_beat": shot["story_beat"],
                    "technical_score": shot["technical_score"],
                }
                clips.append(clip)
                reel = f"AX{idx:06d}"[:8]
                lines.extend([f"{idx:04d} {reel} V C {tc(source_in)} {tc(source_out)} {tc(timeline_cursor)} {tc(timeline_cursor + duration)}", f"* FROM CLIP NAME: {shot['source_path']}", ""])
                timeline_cursor += duration
            duration_status = "TARGET_MET" if timeline_cursor >= target_duration - 0.05 else "SOURCE_LIMITED"
            manifest = {
                "project_id": plan_spec.project_id, "title": plan_spec.title,
                "objective": plan_spec.objective, "fps": fps,
                "resolution": [width, height], "aspect_ratio": plan_spec.aspect_ratio,
                "target_duration": target_duration, "actual_duration": round(timeline_cursor, 3),
                "duration_status": duration_status,
                "limitations": ["EDL proposal only; this is not an NLE-native timeline yet.", "Shot ranking is technical-only; VLM semantic review is not included."],
                "clips": clips,
            }
            json_path, edl_path = out / "timeline_manifest.json", out / "timeline_proposal.edl"
            json_path.write_text(json.dumps(manifest, indent=2), encoding="utf-8")
            edl_path.write_text("\n".join(lines), encoding="utf-8")
            context["timeline"] = manifest
            context["timeline_shots"] = clips
            context["timeline_duration"] = timeline_cursor
            return {"status": "completed", "clip_count": len(clips), "actual_duration": round(timeline_cursor, 3), "duration_status": duration_status, "outputs": {"timeline_manifest": str(json_path), "edl_proposal": str(edl_path)}}

        def cinematography_executor(stage):
            clips = render.render_shots(
                context.get("timeline_shots", []), tuple(plan_spec.resolution), fps,
                out / "02_Cinematography" / "shots",
            )
            context["clips"] = clips
            manifest = out / "02_Cinematography" / "reframed_shots.json"
            manifest.parent.mkdir(parents=True, exist_ok=True)
            manifest.write_text(json.dumps({"count": len(clips), "target_resolution": [width, height], "fps": fps, "clips": clips}, indent=2), encoding="utf-8")
            return {"status": "completed", "clip_count": len(clips), "outputs": {"reframed_shots": str(manifest)}}

        def vfx_executor(stage):
            text = (brief_text + " " + str(plan_spec.creative_style)).lower()
            supported = {
                "vignette": "vignette=PI/5",
                "grain": "noise=alls=6:allf=t",
                "film grain": "noise=alls=6:allf=t",
                "sharpen": "unsharp=5:5:0.35:3:3:0.0",
                "denoise": "hqdn3d=1.5:1.5:3:3",
            }
            requested = [key for key in supported if key in text]
            unsupported = any(key in text for key in ("rotoscope", "green screen", "chroma key", "object removal", "particles", "light rays", "screen replacement", "3d render", "cgi", "tracking shot"))
            if unsupported:
                return {"status": "needs_review", "error": "The brief requests VFX/CGI operations that need the dedicated compositing/Blender production path; no substitute effect was silently applied."}
            if not requested:
                return {"status": "not_required", "message": "No explicit VFX treatment requested; source imagery is preserved."}
            # De-duplicate the two film-grain aliases.
            filters = list(dict.fromkeys(supported[key] for key in requested))
            clips = render.apply_video_filter(context["clips"], ",".join(filters), "vfx", out / "03_VFX" / "shots", fps)
            context["clips"] = clips
            report = out / "03_VFX" / "vfx_report.json"
            report.parent.mkdir(parents=True, exist_ok=True)
            report.write_text(json.dumps({"requested": requested, "filters": filters, "clips": len(clips)}, indent=2), encoding="utf-8")
            return {"status": "completed", "filters": filters, "outputs": {"vfx_report": str(report)}}

        def colour_executor(stage):
            style = (str(plan_spec.creative_style) + " " + brief_text).lower()
            if any(x in style for x in ("noir", "monochrome", "black and white")):
                grade = "eq=contrast=1.10:saturation=0.0:gamma=1.02"
            elif any(x in style for x in ("warm", "golden", "sunset", "nostalgic")):
                grade = "eq=contrast=1.05:saturation=1.07:gamma=1.01,colorbalance=rs=0.035:gs=0.008:bs=-0.035"
            elif any(x in style for x in ("cool", "blue", "night")):
                grade = "eq=contrast=1.06:saturation=1.04:gamma=1.0,colorbalance=rs=-0.025:gs=0.0:bs=0.035"
            elif any(x in style for x in ("adventure", "action", "energy")):
                grade = "eq=contrast=1.08:saturation=1.12:gamma=1.0"
            elif "vintage" in style or "film" in style:
                grade = "eq=contrast=1.04:saturation=0.88:gamma=1.03,colorbalance=rs=0.025:gs=0.006:bs=-0.025"
            else:
                grade = "eq=contrast=1.035:saturation=1.045:gamma=1.01"
            clips = render.apply_video_filter(context["clips"], grade, "graded", out / "04_Colour_Grade" / "shots", fps)
            context["clips"] = clips
            report = out / "04_Colour_Grade" / "grade_report.json"
            report.parent.mkdir(parents=True, exist_ok=True)
            report.write_text(json.dumps({"grade_filter": grade, "output_colour_space": "BT.709 SDR", "clips": len(clips)}, indent=2), encoding="utf-8")
            return {"status": "completed", "grade": grade, "outputs": {"grade_report": str(report)}}

        def motion_graphics_executor(stage):
            text = brief_text.lower()
            unsupported = any(term in text for term in ("lower third", "subtitles", "captions", "credits", "kinetic typography", "hud", "logo animation"))
            wants_title = any(term in text for term in ("opening title", "title sequence", "intro title", "add a title", "opening"))
            if unsupported:
                return {"status": "needs_review", "error": "The brief requests motion-graphics elements beyond the verified opening-title template; no placeholder graphics were rendered."}
            if not wants_title:
                return {"status": "not_required", "message": "No opening/title graphics requested."}
            clips = render.apply_opening_title(context["clips"], plan_spec.title, out / "05_Motion_Graphics", fps)
            context["clips"] = clips
            title_report = out / "05_Motion_Graphics" / "title_report.json"
            title_report.write_text(json.dumps({"title": plan_spec.title, "duration": 4.0, "rendered_on": "first shot only"}, indent=2), encoding="utf-8")
            return {"status": "completed", "outputs": {"title_report": str(title_report)}}

        def transitions_executor(stage):
            text = brief_text.lower()
            requested = any(term in text for term in ("transition", "cross dissolve", "dissolve", "fade to black", "wipe left", "wipe right", "zoom transition"))
            if not requested:
                return {"status": "not_required", "message": "Hard cuts retained; no stylized transitions requested."}
            if "whip" in text or "light leak" in text or "flash transition" in text:
                return {"status": "needs_review", "error": "Requested whip/light-leak/flash transition requires a bespoke compositing pass not enabled in this safe assembly path."}
            mapping = {
                "cross dissolve": "fade", "dissolve": "dissolve", "fade to black": "fadeblack",
                "wipe left": "wipeleft", "wipe right": "wiperight", "zoom transition": "zoomin",
                "transition": "fade",
            }
            chosen = next((value for key, value in mapping.items() if key in text), "fade")
            if len(context["clips"]) < 2:
                return {"status": "needs_review", "error": "A transition was requested but fewer than two shots were selected."}
            target = out / "06_Transitions" / "transitioned_sequence.mp4"
            target.parent.mkdir(parents=True, exist_ok=True)
            context["clips"] = render.apply_xfade(context["clips"], chosen, 0.5, target, fps)
            context["transition_applied"] = chosen
            context["transition_duration"] = float(context["clips"][0].get("transition_duration", 0.5))
            return {"status": "completed", "transition": chosen, "outputs": {"transitioned_sequence": str(target)}}

        def sound_design_executor(stage):
            target = out / "07_Sound" / "mastered_source_audio.wav"
            target.parent.mkdir(parents=True, exist_ok=True)
            result = render.render_audio(
                context.get("timeline_shots", []), context.get("asset_meta", {}), target,
                crossfade_duration=float(context.get("transition_duration", 0.0)),
            )
            if result is None:
                context["audio"] = None
                return {"status": "not_required", "message": "No source audio tracks were available; final assembly will be silent."}
            context["audio"] = result
            report = out / "07_Sound" / "sound_design_report.json"
            report.write_text(json.dumps(result, indent=2), encoding="utf-8")
            return {"status": "completed", "outputs": {"mastered_audio": str(target), "sound_report": str(report)}}

        def rendering_executor(stage):
            master = out / "06_Master" / "FRAME_Studio_Master_Draft.mp4"
            master.parent.mkdir(parents=True, exist_ok=True)
            audio = Path(context["audio"]["audio_path"]) if context.get("audio") else None
            result = render.assemble_master(context["clips"], master, audio)
            context["master"] = str(master)
            report = out / "06_Master" / "render_report.json"
            report.write_text(json.dumps(result, indent=2), encoding="utf-8")
            return {"status": "completed", "duration": result["duration"], "outputs": {"master_draft": str(master), "render_report": str(report)}}

        def quality_control_executor(stage):
            if not context.get("master"):
                return {"status": "failed", "error": "No master render is available for QC."}
            result = render.quality_check(Path(context["master"]), tuple(plan_spec.resolution), fps)
            context["qc"] = result
            report = out / "09_QC" / "quality_report.json"
            report.parent.mkdir(parents=True, exist_ok=True)
            report.write_text(json.dumps(result, indent=2), encoding="utf-8")
            return {"status": "completed", "qc_status": result["status"], "outputs": {"quality_report": str(report)}}

        def preview_executor(stage):
            if not context.get("master") or not context.get("qc") or context["qc"].get("status") != "passed":
                return {"status": "failed", "error": "A QC-passed master is required before preview."}
            preview_path = out / "07_Preview" / "FRAME_Studio_Review_Preview.mp4"
            preview_path.parent.mkdir(parents=True, exist_ok=True)
            result = render.render_preview(Path(context["master"]), preview_path, str(plan_spec.aspect_ratio))
            context["preview"] = result
            report = out / "07_Preview" / "preview_report.json"
            report.write_text(json.dumps(result, indent=2), encoding="utf-8")
            return {"status": "completed", "outputs": {"preview": str(preview_path), "preview_report": str(report)}}

        def export_executor(stage):
            if not context.get("qc") or context["qc"].get("status") != "passed" or not context.get("preview"):
                return {"status": "failed", "error": "Final publishing requires a QC-passed master and completed preview."}
            result = render.publish_approved_master(Path(context["master"]), out, plan_spec.title)
            report = out / "08_Deliverables" / "publish_manifest.json"
            report.write_text(json.dumps(result, indent=2), encoding="utf-8")
            return {"status": "completed", "outputs": {"final_deliverable": result["deliverable_path"], "publish_manifest": str(report)}}

        return {
            "media_analysis": media_analysis_executor,
            "shot_selection": shot_selection_executor,
            "story_structure": story_structure_executor,
            "timeline_compilation": timeline_compilation_executor,
            "cinematography": cinematography_executor,
            "vfx": vfx_executor,
            "colour_grading": colour_executor,
            "motion_graphics": motion_graphics_executor,
            "transitions": transitions_executor,
            "sound_design": sound_design_executor,
            "rendering": rendering_executor,
            "quality_control": quality_control_executor,
            "preview": preview_executor,
            "export": export_executor,
        }

    def resume_production(self, project_id: str, approve_export: bool = False) -> Dict[str, Any]:
        """Resume a review-ready project; final export requires explicit approval."""
        executors = self._executors_by_project.get(project_id)
        if executors is None:
            raise ValueError("This production is not present in the current director session; recreate it before resuming.")
        stage = self.orchestrator.get_stage(project_id, "export")
        if stage is not None and stage.status == StageStatus.WAITING_FOR_APPROVAL:
            if not approve_export:
                return {"status": "awaiting_approval", "project_id": project_id, "message": "Preview and QC are complete. Pass approve_export=True only after reviewing the preview."}
            if not self.orchestrator.approve_stage(project_id, "export"):
                raise RuntimeError("Could not approve the final export stage.")
        result = self.orchestrator.execute_plan(project_id, executors)
        return {"project_id": project_id, "execution": result, "status": self.orchestrator.get_status(project_id)}

    def get_status(self, project_id: str) -> Dict[str, Any]:
        """Get production status."""
        return self.orchestrator.get_status(project_id)

    def approve_stage(self, project_id: str, stage_name: str) -> bool:
        """Approve a stage."""
        return self.orchestrator.approve_stage(project_id, stage_name)

    def cancel(self):
        """Cancel the current production."""
        self.orchestrator.cancel()