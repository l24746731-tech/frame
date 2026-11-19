"""Blender 3D Worker for FRAME Studio.

Automates Blender 5.3.0 background rendering for 3D animated scenes,
spatial topographic cartography, kinetic 3D typography, and camera moves.
"""

from __future__ import annotations

import asyncio
import json
import logging
import os
import shutil
import subprocess
import tempfile
from pathlib import Path
from typing import Any, Dict, Optional

from ..gpu_manager import GPUResourceManager

log = logging.getLogger("studio.blender_worker")

BLENDER_EXE = Path(r"C:\Program Files\Blender Foundation\Blender 5.3\blender.exe")
FFMPEG = Path(r"C:\Users\AMITH REDDY YANALA\AppData\Local\Microsoft\WinGet\Links\ffmpeg.exe")


class Blender3DWorker:
    """Controls headless Blender 5.3 background rendering under GPU management."""

    def __init__(
        self,
        output_dir: Optional[Path] = None,
    ) -> None:
        self.output_dir = output_dir or Path(r"C:\davinci ai\_VideoProductionStudio\Morning\05_VFX_and_Generative\Blender_Renders")
        self.output_dir.mkdir(parents=True, exist_ok=True)
        self.gpu_mgr = GPUResourceManager()

    async def render_3d_shot(
        self,
        title: str = "THE LONG WAY HOME",
        subtitle: str = "EXPEDITION / ARCHIVE",
        duration: float = 5.0,
        fps: int = 24,
        accent: str = "teal",
        job_id: str = "blender_shot",
        timeout: float = 180.0,
    ) -> Path:
        """Render a 3D animated sequence using Blender 5.3 background execution."""
        total_frames = int(duration * fps)
        target_video = self.output_dir / f"blender_{job_id}.mp4"

        async with self.gpu_mgr.acquire_lease("blender_3d", job_id, required_vram_mb=3072):
            with tempfile.TemporaryDirectory(prefix="blender_render_") as tmpdir:
                tmp_path = Path(tmpdir)
                frames_dir = tmp_path / "frames"
                frames_dir.mkdir(parents=True, exist_ok=True)

                script_content = self._generate_blender_script(
                    title=title,
                    subtitle=subtitle,
                    frames_dir=frames_dir,
                    total_frames=total_frames,
                    fps=fps,
                    accent=accent,
                )

                script_path = tmp_path / "render_scene.py"
                script_path.write_text(script_content, encoding="utf-8")

                cmd = [
                    str(BLENDER_EXE),
                    "-b",  # background mode
                    "--python-exit-code", "1",
                    "-P", str(script_path),
                ]

                log.info("Launching Blender 5.3 background render for '%s' (%d frames)...", title, total_frames)
                proc = await asyncio.create_subprocess_exec(
                    *cmd,
                    stdout=asyncio.subprocess.PIPE,
                    stderr=asyncio.subprocess.PIPE,
                )
                stdout, stderr = await asyncio.wait_for(proc.communicate(), timeout=timeout)
                if proc.returncode != 0:
                    err_msg = stderr.decode(errors="replace")
                    raise RuntimeError(f"Blender render failed (code {proc.returncode}): {err_msg}")

                # Assemble rendered PNG frames into final high-bitrate MP4
                pattern = str(frames_dir / "frame_%04d.png")
                enc_cmd = [
                    str(FFMPEG), "-y",
                    "-framerate", str(fps),
                    "-i", pattern,
                    "-c:v", "libx264", "-preset", "fast", "-crf", "18",
                    "-pix_fmt", "yuv420p",
                    str(target_video),
                ]
                subprocess.check_call(enc_cmd, stdout=subprocess.DEVNULL, stderr=subprocess.DEVNULL)
                log.info("Successfully encoded Blender 3D video master: %s", target_video)

        return target_video

    def _generate_blender_script(
        self,
        title: str,
        subtitle: str,
        frames_dir: Path,
        total_frames: int,
        fps: int,
        accent: str,
    ) -> str:
        """Construct standalone Python script for Blender 5.3 procedural 3D scene."""
        clean_frames_dir = str(frames_dir / "frame_").replace("\\", "/")
        accent_rgb = "(0.04, 0.46, 0.44)" if accent == "teal" else "(0.74, 0.36, 0.13)"

        return f"""
import bpy
import math
import os

# Clean existing scene
bpy.ops.object.select_all(action='SELECT')
bpy.ops.object.delete(use_global=False)

scene = bpy.context.scene
scene.render.engine = 'BLENDER_EEVEE'
scene.render.resolution_x = 1920
scene.render.resolution_y = 1080
scene.render.resolution_percentage = 100
scene.render.fps = {fps}
scene.frame_start = 1
scene.frame_end = {total_frames}

scene.render.image_settings.file_format = 'PNG'
scene.render.image_settings.color_mode = 'RGB'
scene.render.filepath = '{clean_frames_dir}'

# World
world = bpy.data.worlds.new("Night World") if not bpy.data.worlds else bpy.data.worlds[0]
scene.world = world
world.use_nodes = True
world.node_tree.nodes["Background"].inputs["Color"].default_value = (0.003, 0.015, 0.020, 1)
world.node_tree.nodes["Background"].inputs["Strength"].default_value = 0.5

def make_emissive(name, color, strength):
    mat = bpy.data.materials.new(name)
    mat.use_nodes = True
    nt = mat.node_tree
    nt.nodes.clear()
    outn = nt.nodes.new("ShaderNodeOutputMaterial")
    em = nt.nodes.new("ShaderNodeEmission")
    em.inputs["Color"].default_value = (*color, 1)
    em.inputs["Strength"].default_value = strength
    nt.links.new(em.outputs["Emission"], outn.inputs["Surface"])
    return mat

bg_mat = make_emissive("BG", (0.005, 0.028, 0.035), 1.0)
contour_mat = make_emissive("Contour", {accent_rgb}, 1.4)
title_mat = make_emissive("Title", (0.92, 0.95, 0.92), 1.6)
sub_mat = make_emissive("Sub", {accent_rgb}, 1.3)

# Background ground plane
bpy.ops.mesh.primitive_plane_add(size=50, location=(0, 0, -1.0))
plane = bpy.context.object
plane.data.materials.append(bg_mat)

# 3D Animated Topographic Contours
for ring in range(20):
    curve = bpy.data.curves.new(f"Contour_{{ring:02d}}", "CURVE")
    curve.dimensions = '3D'
    curve.bevel_depth = 0.012 if ring % 3 == 0 else 0.008
    curve.bevel_resolution = 2
    spline = curve.splines.new('POLY')
    N = 120
    spline.points.add(N - 1)
    
    radius = 2.0 + ring * 0.35
    phase = ring * 0.45
    for i in range(N):
        t = 2.0 * math.pi * i / (N - 1)
        wobble = 1.0 + 0.05 * math.sin(3 * t + phase) + 0.025 * math.sin(7 * t - phase)
        x = radius * math.cos(t) * wobble
        y = radius * 0.55 * math.sin(t) * wobble + 0.25 * math.sin(2 * t + phase)
        spline.points[i].co = (x, y, -0.1 + 0.004 * ring, 1)
        
    obj = bpy.data.objects.new(f"Contour_{{ring:02d}}", curve)
    scene.collection.objects.link(obj)
    obj.data.materials.append(contour_mat)
    
    # Kinetic animation: subtle expansion drift
    obj.scale = (0.92, 0.92, 1.0)
    obj.keyframe_insert(data_path="scale", frame=1)
    obj.scale = (1.04, 1.04, 1.0)
    obj.keyframe_insert(data_path="scale", frame={total_frames})

# Camera
cam_data = bpy.data.cameras.new("OrthoCam")
cam_obj = bpy.data.objects.new("OrthoCam", cam_data)
scene.collection.objects.link(cam_obj)
cam_obj.location = (0, 0, 18)
cam_obj.rotation_euler = (0, 0, 0)
cam_data.type = 'ORTHO'
cam_data.ortho_scale = 18.0
scene.camera = cam_obj

cam_data.ortho_scale = 19.5
cam_data.keyframe_insert(data_path="ortho_scale", frame=1)
cam_data.ortho_scale = 16.5
cam_data.keyframe_insert(data_path="ortho_scale", frame={total_frames})

# 3D Typography
def add_text_obj(text, size, loc, mat):
    cu = bpy.data.curves.new(text, 'FONT')
    cu.body = text
    cu.size = size
    cu.align_x = 'CENTER'
    cu.align_y = 'CENTER'
    cu.space_character = 1.08
    ob = bpy.data.objects.new(text, cu)
    scene.collection.objects.link(ob)
    ob.location = loc
    ob.data.materials.append(mat)
    ob.scale = (0.94, 0.94, 0.94)
    ob.keyframe_insert(data_path="scale", frame=1)
    ob.scale = (1.0, 1.0, 1.0)
    ob.keyframe_insert(data_path="scale", frame=max(1, int({total_frames} * 0.4)))
    return ob

add_text_obj("{title}", 0.82, (0, 0.35, 0.5), title_mat)
add_text_obj("{subtitle}", 0.30, (0, -0.55, 0.5), sub_mat)

# Render frames
bpy.ops.render.render(animation=True)
"""
