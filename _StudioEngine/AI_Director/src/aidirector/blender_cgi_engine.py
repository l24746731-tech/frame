"""Blender headless CGI integration for FRAME Studio.

All Blender API calls execute inside Blender's own Python runtime. This module
never imports bpy into the AI Director host interpreter.
"""

from __future__ import annotations

import json
import logging
import os
import re
import shutil
import subprocess
import tempfile
from datetime import datetime
from pathlib import Path
from typing import Any, Dict, List, Optional, Tuple

log = logging.getLogger("blender.cgi")

ENGINE_ROOT = Path(r"C:\davinci ai\_VideoProductionStudio\_StudioEngine")
WORKSPACE = ENGINE_ROOT / "workspace" / "blender"
SCENES_DIR = WORKSPACE / "scenes"
RENDERS_DIR = WORKSPACE / "renders"
ACTIVE_SCENE_POINTER = WORKSPACE / "active_scene.txt"

BLENDER_CANDIDATES = (
    os.environ.get("FRAME_STUDIO_BLENDER", ""),
    r"C:\Tools\Obscura\VideoProductionStudio\tools\blender-5.2.4-lts\blender-5.2.4-windows-x64\blender.exe",
    r"C:\Program Files\Blender Foundation\Blender 5.2\blender.exe",
    r"C:\Program Files\Blender Foundation\Blender 4.0\blender.exe",
)
BLENDER_PATH = next(
    (candidate for candidate in BLENDER_CANDIDATES if candidate and Path(candidate).is_file()),
    shutil.which("blender"),
)
BLENDER_CMD = BLENDER_PATH or "blender"
LAST_SCENE_FILE: Optional[Path] = None


def _ensure_workspace() -> None:
    SCENES_DIR.mkdir(parents=True, exist_ok=True)
    RENDERS_DIR.mkdir(parents=True, exist_ok=True)


def _active_scene_path() -> Optional[Path]:
    global LAST_SCENE_FILE
    if LAST_SCENE_FILE and LAST_SCENE_FILE.is_file():
        return LAST_SCENE_FILE
    try:
        value = ACTIVE_SCENE_POINTER.read_text(encoding="utf-8").strip()
        candidate = Path(value).resolve()
        candidate.relative_to(WORKSPACE.resolve())
        if candidate.is_file() and candidate.suffix.lower() == ".blend":
            LAST_SCENE_FILE = candidate
            return candidate
    except (OSError, ValueError):
        pass
    return None


def _remember_scene(path: Path) -> None:
    global LAST_SCENE_FILE
    resolved = path.resolve()
    resolved.relative_to(WORKSPACE.resolve())
    LAST_SCENE_FILE = resolved
    ACTIVE_SCENE_POINTER.write_text(str(resolved), encoding="utf-8")


def _safe_slug(value: str, fallback: str = "scene") -> str:
    slug = re.sub(r"[^A-Za-z0-9_-]+", "_", str(value)).strip("_")
    return (slug[:64] or fallback)


def _blend_executable() -> Optional[str]:
    if BLENDER_PATH and Path(BLENDER_PATH).is_file():
        return str(BLENDER_PATH)
    return shutil.which("blender")


def blender_version_check() -> Dict[str, Any]:
    """Return the actual installed Blender executable and version."""
    executable = _blend_executable()
    if not executable:
        return {"available": False, "executable": None, "version": None,
                "error": "Blender executable was not found."}
    try:
        result = subprocess.run(
            [executable, "--version"],
            capture_output=True,
            text=True,
            encoding="utf-8",
            errors="replace",
            timeout=20,
            check=False,
        )
        output = result.stdout or result.stderr
        first_line = output.splitlines()[0].strip() if output.splitlines() else ""
        match = re.search(r"Blender\s+(\d+)\.(\d+)(?:\.(\d+))?", first_line)
        if result.returncode != 0 or not match:
            return {"available": False, "executable": executable, "version": None,
                    "error": (result.stderr or output)[-2000:]}
        version = {
            "major": int(match.group(1)),
            "minor": int(match.group(2)),
            "patch": int(match.group(3) or 0),
            "string": first_line,
        }
        return {"available": True, "executable": executable, "version": version}
    except (OSError, subprocess.SubprocessError) as exc:
        return {"available": False, "executable": executable, "version": None,
                "error": str(exc)}


def blender_execute_script(
    script_content: str,
    frame_range: Tuple[int, int] = (1, 1),
    *,
    blend_file: Optional[str | Path] = None,
    timeout: int = 600,
) -> Dict[str, Any]:
    """Execute a Python script in Blender's background process.

    The script runs against the currently active scene when available. This
    helper does not implicitly render; render_scene owns rendering explicitly.
    """
    executable = _blend_executable()
    if not executable:
        return {"status": "error", "error": "Blender executable was not found."}

    _ensure_workspace()
    script_path: Optional[Path] = None
    try:
        with tempfile.NamedTemporaryFile(
            mode="w",
            encoding="utf-8",
            suffix=".py",
            prefix="frame_studio_",
            dir=str(WORKSPACE),
            delete=False,
        ) as stream:
            stream.write(script_content)
            script_path = Path(stream.name)

        command = [executable, "--background"]
        source_blend = Path(blend_file).resolve() if blend_file else _active_scene_path()
        if source_blend and source_blend.is_file():
            source_blend.relative_to(WORKSPACE.resolve())
            command.append(str(source_blend))
        # Blender otherwise may return exit code 0 even when the embedded
        # Python script raises an exception. Make script failures observable.
        command.extend(["--python-exit-code", "1", "--python", str(script_path)])

        env = os.environ.copy()
        env.setdefault("PYTHONUTF8", "1")
        result = subprocess.run(
            command,
            cwd=str(WORKSPACE),
            env=env,
            capture_output=True,
            text=True,
            encoding="utf-8",
            errors="replace",
            timeout=max(15, int(timeout)),
            check=False,
        )
        output = result.stdout[-12000:]
        error = result.stderr[-12000:]
        status = "success" if result.returncode == 0 else "failed"
        return {
            "status": status,
            "output": output,
            "error": error if result.returncode else "",
            "returncode": result.returncode,
            "executable": executable,
            "blend_file": str(source_blend) if source_blend else None,
            "frame_range": [int(frame_range[0]), int(frame_range[1])],
        }
    except (OSError, ValueError, subprocess.SubprocessError) as exc:
        return {"status": "error", "error": str(exc), "returncode": None}
    finally:
        if script_path and script_path.exists():
            try:
                script_path.unlink()
            except OSError:
                log.warning("Could not remove temporary Blender script %s", script_path)


def create_procedural_scene(
    scene_name: str,
    object_count: int = 10,
    object_types: Optional[List[str]] = None,
    floor_size: Tuple[float, float] = (10, 10),
) -> Dict[str, Any]:
    """Create and save a self-contained procedural Blender scene."""
    if object_types is None:
        object_types = ["cube", "sphere", "cylinder"]
    allowed = {"cube", "sphere", "cylinder", "cone"}
    types = [str(item).lower() for item in object_types]
    if not types or any(item not in allowed for item in types):
        return {"status": "error", "message": "object_types must contain cube, sphere, cylinder or cone."}
    count = max(0, min(200, int(object_count)))
    width, depth = float(floor_size[0]), float(floor_size[1])
    if width <= 0 or depth <= 0:
        return {"status": "error", "message": "floor_size dimensions must be positive."}

    _ensure_workspace()
    slug = _safe_slug(scene_name)
    stamp = datetime.now().strftime("%Y%m%d_%H%M%S_%f")
    blend_path = (SCENES_DIR / f"{slug}_{stamp}.blend").resolve()
    blend_json = json.dumps(str(blend_path))
    types_json = json.dumps(types)
    name_json = json.dumps(str(scene_name))
    script = f"""
import bpy, json, math, random
from mathutils import Vector
scene_name = {name_json}
object_types = {types_json}
object_count = {count}
floor_width, floor_depth = {width!r}, {depth!r}
bpy.ops.object.select_all(action='SELECT')
bpy.ops.object.delete(use_global=False)
bpy.ops.mesh.primitive_plane_add(size=1, location=(0, 0, 0))
floor = bpy.context.object
floor.name = 'FRAME_Floor'
floor.scale = (floor_width, floor_depth, 1.0)
floor_material = bpy.data.materials.new('FRAME_Floor_Material')
floor_material.diffuse_color = (0.025, 0.035, 0.05, 1.0)
floor_material.use_nodes = True
floor.data.materials.append(floor_material)
for i in range(object_count):
    kind = object_types[i % len(object_types)]
    x = random.uniform(-floor_width * 0.4, floor_width * 0.4)
    y = random.uniform(-floor_depth * 0.4, floor_depth * 0.4)
    z = random.uniform(0.8, 2.2)
    size = random.uniform(0.55, 1.25)
    if kind == 'cube':
        bpy.ops.mesh.primitive_cube_add(size=size, location=(x, y, z))
    elif kind == 'sphere':
        bpy.ops.mesh.primitive_uv_sphere_add(radius=size, location=(x, y, z))
    elif kind == 'cylinder':
        bpy.ops.mesh.primitive_cylinder_add(radius=size * 0.65, depth=size * 1.8, location=(x, y, z))
    else:
        bpy.ops.mesh.primitive_cone_add(radius1=size, radius2=0.0, depth=size * 1.8, location=(x, y, z))
    obj = bpy.context.object
    obj.name = f"{{scene_name}}_obj_{{i:03d}}"
    obj.data.materials.clear()
    mat = bpy.data.materials.new(name=f"FRAME_Mat_{{i:03d}}")
    mat.diffuse_color = (random.uniform(0.15, 0.9), random.uniform(0.15, 0.9), random.uniform(0.15, 0.9), 1.0)
    mat.use_nodes = True
    shader = mat.node_tree.nodes.get('Principled BSDF')
    if shader:
        shader.inputs['Base Color'].default_value = mat.diffuse_color
        shader.inputs['Roughness'].default_value = random.uniform(0.28, 0.72)
        shader.inputs['Metallic'].default_value = random.uniform(0.0, 0.35)
    obj.data.materials.append(mat)
    if obj.type == 'MESH':
        for poly in obj.data.polygons:
            poly.use_smooth = (kind == 'sphere')
camera_data = bpy.data.cameras.new('FRAME_Camera')
camera = bpy.data.objects.new('FRAME_Camera', camera_data)
bpy.context.collection.objects.link(camera)
camera.location = (floor_width * 0.8, -floor_depth * 1.0, max(floor_width, floor_depth) * 0.8)
direction = Vector((0, 0, 0.8)) - camera.location
camera.rotation_euler = direction.to_track_quat('-Z', 'Y').to_euler()
camera.data.lens = 42
bpy.context.scene.camera = camera
light_data = bpy.data.lights.new('FRAME_Key_Light', type='AREA')
light_data.energy = 1800
light_data.shape = 'DISK'
light_data.size = max(floor_width, floor_depth) * 0.45
light = bpy.data.objects.new('FRAME_Key_Light', light_data)
bpy.context.collection.objects.link(light)
light.location = (0, -floor_depth * 0.25, max(floor_width, floor_depth))
light.rotation_euler = (math.radians(25), 0, math.radians(-15))
scene = bpy.context.scene
scene.render.engine = 'BLENDER_EEVEE'
scene.render.resolution_x = 1280
scene.render.resolution_y = 720
scene.render.resolution_percentage = 100
scene.render.image_settings.file_format = 'PNG'
bpy.ops.wm.save_as_mainfile(filepath={blend_json})
print('FRAME_SCENE_SAVED=' + {blend_json})
"""
    result = blender_execute_script(script, timeout=300)
    if result.get("status") == "success" and blend_path.is_file():
        _remember_scene(blend_path)
        return {
            "status": "success",
            "scene_name": scene_name,
            "object_count": count,
            "blend_file": str(blend_path),
            "blender": blender_version_check().get("version", {}).get("string"),
            "output": result.get("output", "")[-3000:],
        }
    return {
        "status": "error",
        "message": result.get("error") or "Blender did not create the scene file.",
        "returncode": result.get("returncode"),
        "output": result.get("output", "")[-5000:],
        "error": result.get("error", "")[-5000:],
    }


def animate_camera(
    path_points: List[Tuple[float, float, float]],
    duration: float = 5.0,
    fps: float = 30.0,
    camera_name: str = "FRAME_Camera",
) -> Dict[str, Any]:
    """Keyframe a camera path in the current FRAME Studio scene."""
    if len(path_points) < 2:
        return {"status": "error", "message": "At least two camera path points are required."}
    duration = float(duration)
    fps = float(fps)
    if duration <= 0 or not 1 <= fps <= 120:
        return {"status": "error", "message": "duration must be positive and fps must be between 1 and 120."}
    _ensure_workspace()
    scene_path = _active_scene_path()
    if not scene_path:
        return {"status": "error", "message": "Create or select a Blender scene before animating the camera."}
    points = [[float(v) for v in point] for point in path_points]
    if any(len(point) != 3 for point in points):
        return {"status": "error", "message": "Every camera path point must contain x, y and z."}
    script = f"""
import bpy
from mathutils import Vector
camera = bpy.data.objects.get({json.dumps(camera_name)})
if camera is None or camera.type != 'CAMERA':
    raise RuntimeError('Camera not found or object is not a camera: ' + {json.dumps(camera_name)})
points = {json.dumps(points)}
fps = {fps!r}
frames = max(2, round({duration!r} * fps))
camera.animation_data_clear()
for index, point in enumerate(points):
    frame = 1 if len(points) == 1 else 1 + round(index * (frames - 1) / (len(points) - 1))
    camera.location = Vector(point)
    camera.keyframe_insert(data_path='location', frame=frame)
scene = bpy.context.scene
scene.render.fps = round(fps)
scene.frame_start = 1
scene.frame_end = frames
bpy.ops.wm.save_as_mainfile(filepath={json.dumps(str(scene_path))})
print('FRAME_CAMERA_ANIMATED frames=' + str(frames))
"""
    result = blender_execute_script(script, blend_file=scene_path, timeout=300)
    return {
        "status": "success" if result.get("status") == "success" else "error",
        "camera_name": camera_name,
        "path_points": len(points),
        "duration": duration,
        "fps": fps,
        "total_frames": max(2, round(duration * fps)),
        "blend_file": str(scene_path),
        "message": result.get("error", ""),
    }


def create_3d_text(
    text: str,
    font_name: str = "OpenSans",
    extrude: float = 0.3,
    bevel_depth: float = 0.05,
    size: float = 2.0,
    location: Tuple[float, float, float] = (0, 0, 0),
) -> Dict[str, Any]:
    """Add editable 3D typography to the current scene."""
    _ensure_workspace()
    scene_path = _active_scene_path()
    if not scene_path:
        return {"status": "error", "message": "Create a Blender scene before adding 3D text."}
    body = str(text)
    if not body.strip() or len(body) > 4000:
        return {"status": "error", "message": "Text must contain 1-4000 characters."}
    if size <= 0 or extrude < 0 or bevel_depth < 0:
        return {"status": "error", "message": "Text size must be positive and bevel/extrusion cannot be negative."}
    script = f"""
import bpy
curve = bpy.data.curves.new('FRAME_3D_Text_Curve', type='FONT')
curve.body = {json.dumps(body)}
curve.size = {float(size)!r}
curve.extrude = {float(extrude)!r}
curve.bevel_depth = {float(bevel_depth)!r}
obj = bpy.data.objects.new('FRAME_3D_Text', curve)
bpy.context.collection.objects.link(obj)
obj.location = {tuple(float(v) for v in location)!r}
obj.data.align_x = 'CENTER'
obj.data.align_y = 'CENTER'
material = bpy.data.materials.new('FRAME_Title_Material')
material.diffuse_color = (0.92, 0.82, 0.58, 1.0)
material.use_nodes = True
shader = material.node_tree.nodes.get('Principled BSDF')
if shader:
    shader.inputs['Base Color'].default_value = material.diffuse_color
    shader.inputs['Metallic'].default_value = 0.18
    shader.inputs['Roughness'].default_value = 0.32
curve.materials.append(material)
bpy.ops.wm.save_as_mainfile(filepath={json.dumps(str(scene_path))})
print('FRAME_TEXT_CREATED=' + obj.name)
"""
    result = blender_execute_script(script, blend_file=scene_path, timeout=300)
    return {"status": result.get("status", "error"), "text": body,
            "object_name": "FRAME_3D_Text", "blend_file": str(scene_path),
            "error": result.get("error", "")}


def create_material(
    name: str,
    base_color: Tuple[float, float, float] = (0.8, 0.8, 0.8),
    metallic: float = 0.0,
    roughness: float = 0.5,
    transparency: float = 0.0,
) -> Dict[str, Any]:
    """Create a PBR material and assign it to all mesh objects in the scene."""
    _ensure_workspace()
    scene_path = _active_scene_path()
    if not scene_path:
        return {"status": "error", "message": "Create a Blender scene before adding a material."}
    rgb = tuple(max(0.0, min(1.0, float(c))) for c in base_color)
    if len(rgb) != 3:
        return {"status": "error", "message": "base_color must contain 3 RGB values."}
    metallic = max(0.0, min(1.0, float(metallic)))
    roughness = max(0.0, min(1.0, float(roughness)))
    transparency = max(0.0, min(1.0, float(transparency)))
    script = f"""
import bpy
name = {json.dumps(str(name))}
mat = bpy.data.materials.get(name) or bpy.data.materials.new(name=name)
mat.use_nodes = True
mat.diffuse_color = {(*rgb, 1.0 - transparency)!r}
shader = mat.node_tree.nodes.get('Principled BSDF')
if shader:
    shader.inputs['Base Color'].default_value = mat.diffuse_color
    shader.inputs['Metallic'].default_value = {metallic!r}
    shader.inputs['Roughness'].default_value = {roughness!r}
    if 'Alpha' in shader.inputs:
        shader.inputs['Alpha'].default_value = {1.0 - transparency!r}
for obj in bpy.data.objects:
    if obj.type == 'MESH':
        if obj.data.materials:
            obj.data.materials[0] = mat
        else:
            obj.data.materials.append(mat)
bpy.ops.wm.save_as_mainfile(filepath={json.dumps(str(scene_path))})
print('FRAME_MATERIAL_CREATED=' + name)
"""
    result = blender_execute_script(script, blend_file=scene_path, timeout=300)
    return {"status": result.get("status", "error"), "material_name": str(name),
            "base_color": rgb, "metallic": metallic, "roughness": roughness,
            "transparency": transparency, "blend_file": str(scene_path),
            "error": result.get("error", "")}


def render_scene(
    output_path: str = "//render.png",
    resolution: Tuple[int, int] = (1920, 1080),
    engine: str = "EEVEE",
    frames: int = 1,
    frame_start: int = 1,
) -> Dict[str, Any]:
    """Render the current scene to a PNG still or an MP4 animation."""
    _ensure_workspace()
    scene_path = _active_scene_path()
    if not scene_path:
        return {"status": "error", "message": "Create a Blender scene before rendering."}
    width, height = int(resolution[0]), int(resolution[1])
    frames = max(1, min(36000, int(frames)))
    if not 16 <= width <= 7680 or not 16 <= height <= 4320:
        return {"status": "error", "message": "Render resolution is outside the supported safety range."}

    raw_output = str(output_path)
    if raw_output.startswith("//"):
        out_path = (RENDERS_DIR / raw_output[2:]).resolve()
    else:
        out_path = Path(raw_output).resolve()
    try:
        out_path.relative_to(WORKSPACE.resolve())
    except ValueError:
        return {"status": "error", "message": "Blender render output must stay inside the FRAME Studio Blender workspace."}
    out_path.parent.mkdir(parents=True, exist_ok=True)
    if out_path.exists():
        stamp = datetime.now().strftime("%Y%m%d_%H%M%S_%f")
        out_path = out_path.with_name(f"{out_path.stem}_{stamp}{out_path.suffix}")
    animation = frames > 1
    if animation and out_path.suffix.lower() not in {".mp4", ".mkv"}:
        out_path = out_path.with_suffix(".mp4")
    if not animation and out_path.suffix.lower() not in {".png", ".jpg", ".jpeg", ".tif", ".tiff"}:
        out_path = out_path.with_suffix(".png")

    selected_engine = "CYCLES" if engine.upper() == "CYCLES" else "BLENDER_EEVEE"
    script = f"""
import bpy
scene = bpy.context.scene
scene.render.engine = {json.dumps(selected_engine)}
scene.render.resolution_x = {width}
scene.render.resolution_y = {height}
scene.render.resolution_percentage = 100
scene.frame_start = {int(frame_start)}
scene.frame_end = {int(frame_start) + frames - 1}
scene.render.filepath = {json.dumps(str(out_path))}
if {json.dumps(selected_engine)} == 'CYCLES':
    scene.cycles.samples = 48
    scene.cycles.use_denoising = True
if {animation!r}:
    scene.render.image_settings.file_format = 'FFMPEG'
    scene.render.ffmpeg.format = 'MPEG4'
    scene.render.ffmpeg.codec = 'H264'
    bpy.ops.render.render(animation=True)
else:
    scene.render.image_settings.file_format = 'PNG'
    bpy.ops.render.render(write_still=True)
bpy.ops.wm.save_as_mainfile(filepath={json.dumps(str(scene_path))})
print('FRAME_RENDER_COMPLETE=' + scene.render.filepath)
"""
    result = blender_execute_script(script, blend_file=scene_path, timeout=3600 if animation else 1200)
    created = out_path.is_file() or (animation and any(out_path.parent.glob(out_path.stem + "*")))
    return {
        "status": "success" if result.get("status") == "success" and created else "failed",
        "output_path": str(out_path),
        "resolution": f"{width}x{height}",
        "engine": selected_engine,
        "frames": frames,
        "output_file_exists": created,
        "error": result.get("error", ""),
    }


def blender_cgi_pipeline(
    operation_sequence: List[Dict[str, Any]],
    output_dir: str = "//blender_output",
) -> Dict[str, Any]:
    """Execute supported scene creation, text, material, camera and render steps."""
    _ensure_workspace()
    results: Dict[str, Any] = {
        "operations_executed": 0,
        "operations_succeeded": 0,
        "operations_failed": 0,
        "operation_results": [],
        "render_results": [],
        "status": "starting",
    }
    for index, operation in enumerate(operation_sequence):
        op_type = str(operation.get("type", "")).lower()
        params = operation.get("params") or operation
        try:
            if op_type == "create_scene":
                result = create_procedural_scene(
                    scene_name=params.get("scene_name", f"scene_{index}"),
                    object_count=params.get("object_count", 10),
                    object_types=params.get("object_types", ["cube", "sphere"]),
                    floor_size=tuple(params.get("floor_size", (10, 10))),
                )
            elif op_type == "create_text":
                result = create_3d_text(
                    text=params.get("text", "TITLE"),
                    font_name=params.get("font_name", "OpenSans"),
                    extrude=params.get("extrude", 0.3),
                    bevel_depth=params.get("bevel_depth", 0.05),
                    size=params.get("size", 2.0),
                    location=tuple(params.get("location", (0, 0, 0))),
                )
            elif op_type == "create_material":
                result = create_material(
                    name=params.get("material_name", f"mat_{index}"),
                    base_color=tuple(params.get("base_color", (0.8, 0.8, 0.8))),
                    metallic=params.get("metallic", 0.0),
                    roughness=params.get("roughness", 0.5),
                    transparency=params.get("transparency", 0.0),
                )
            elif op_type == "animate_camera":
                result = animate_camera(
                    path_points=params.get("path_points", [(0, -10, 6), (2, -8, 5)]),
                    duration=params.get("duration", 5.0),
                    fps=params.get("fps", 30.0),
                    camera_name=params.get("camera_name", "FRAME_Camera"),
                )
            elif op_type == "render":
                filename = str(params.get("filename", f"render_{index}.png"))
                requested = Path(filename)
                if not requested.is_absolute():
                    requested = RENDERS_DIR / requested
                result = render_scene(
                    output_path=str(requested),
                    resolution=tuple(params.get("resolution", (1920, 1080))),
                    engine=params.get("engine", "EEVEE"),
                    frames=params.get("frames", 1),
                    frame_start=params.get("frame_start", 1),
                )
                results["render_results"].append(result)
            else:
                result = {"status": "error", "message": f"Unsupported Blender operation: {op_type}"}
        except Exception as exc:
            result = {"status": "error", "message": f"{type(exc).__name__}: {exc}"}

        results["operations_executed"] += 1
        results["operation_results"].append({"index": index, "type": op_type, **result})
        if result.get("status") == "success":
            results["operations_succeeded"] += 1
        else:
            results["operations_failed"] += 1

    if results["operations_failed"] == 0:
        results["status"] = "completed"
    elif results["operations_succeeded"] > 0:
        results["status"] = "partial"
    else:
        results["status"] = "failed"
    return results
