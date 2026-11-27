"""Unified Integration Layer for FRAME Studio.

Provides a consistent application-adapter interface for all supported applications:
- Blender 5.3
- DaVinci Resolve
- FFmpeg
- ComfyUI
- OpenCV

Each adapter exposes:
- Health check
- Availability
- Capabilities
- Execute operation
- Execution status
- Retrieve output
- Error details
- Resource requirements

Uses a central integration registry for dynamic discovery.
"""

from __future__ import annotations

import logging
import os
import subprocess
import time
from abc import ABC, abstractmethod
from dataclasses import dataclass, field
from typing import Any, Dict, List, Optional, Tuple

log = logging.getLogger("integration.layer")


# ---------------------------------------------------------------------------
# Data classes
# ---------------------------------------------------------------------------

@dataclass
class AdapterHealth:
    """Health check result for an adapter."""
    available: bool
    version: str = ""
    status: str = "unknown"  # "healthy", "degraded", "unavailable"
    message: str = ""
    last_check: float = 0.0


@dataclass
class AdapterCapabilities:
    """Capabilities of an application adapter."""
    name: str
    operations: List[str] = field(default_factory=list)
    input_formats: List[str] = field(default_factory=list)
    output_formats: List[str] = field(default_factory=list)
    resource_requirements: Dict[str, Any] = field(default_factory=dict)
    supports_gpu: bool = False
    supports_cpu: bool = True


@dataclass
class ExecutionResult:
    """Result of an adapter execution."""
    success: bool
    operation: str
    output_path: Optional[str] = None
    output_data: Optional[Any] = None
    error: Optional[str] = None
    processing_time: float = 0.0
    resource_usage: Dict[str, Any] = field(default_factory=dict)
    metadata: Dict[str, Any] = field(default_factory=dict)


# ---------------------------------------------------------------------------
# Base Adapter
# ---------------------------------------------------------------------------

class ApplicationAdapter(ABC):
    """Base class for application adapters."""

    def __init__(self, name: str):
        self.name = name
        self._available = None
        self._health = None
        self._capabilities = None

    @abstractmethod
    def health_check(self) -> AdapterHealth:
        """Check if the application is available and healthy."""
        pass

    @abstractmethod
    def get_capabilities(self) -> AdapterCapabilities:
        """Get the capabilities of this application."""
        pass

    @abstractmethod
    def execute(self, operation: str, params: Dict[str, Any]) -> ExecutionResult:
        """Execute an operation."""
        pass

    def is_available(self) -> bool:
        """Check if the application is available."""
        if self._available is None:
            health = self.health_check()
            self._available = health.available
        return self._available

    def get_status(self) -> str:
        """Get the current status."""
        health = self.health_check()
        return health.status


# ---------------------------------------------------------------------------
# Blender Adapter
# ---------------------------------------------------------------------------

class BlenderAdapter(ApplicationAdapter):
    """Adapter for Blender 5.3."""

    def __init__(self):
        super().__init__("blender")
        self.executable = self._find_executable()

    def _find_executable(self) -> str:
        """Find Blender executable."""
        paths = [
            r"C:\Program Files\Blender Foundation\Blender 5.3\blender.exe",
            r"C:\Program Files\Blender Foundation\Blender 4.0\blender.exe",
            r"C:\Program Files\Blender Foundation\Blender 3.6\blender.exe",
        ]
        for p in paths:
            if os.path.exists(p):
                return p
        # Try which/where
        try:
            result = subprocess.run(["where", "blender"], capture_output=True, text=True, timeout=5)
            if result.returncode == 0:
                return result.stdout.strip().split("\n")[0]
        except Exception:
            pass
        return ""

    def health_check(self) -> AdapterHealth:
        if not self.executable:
            return AdapterHealth(available=False, status="unavailable", message="Blender executable not found")

        try:
            result = subprocess.run(
                [self.executable, "--version"],
                capture_output=True, text=True, timeout=10
            )
            if result.returncode == 0:
                version_line = result.stdout.strip().split("\n")[0]
                return AdapterHealth(
                    available=True,
                    version=version_line,
                    status="healthy",
                    message="Blender is available",
                    last_check=time.time()
                )
            else:
                return AdapterHealth(
                    available=False,
                    status="error",
                    message=f"Blender version check failed: {result.stderr}",
                    last_check=time.time()
                )
        except Exception as e:
            return AdapterHealth(
                available=False,
                status="error",
                message=f"Blender health check error: {str(e)}",
                last_check=time.time()
            )

    def get_capabilities(self) -> AdapterCapabilities:
        return AdapterCapabilities(
            name="blender",
            operations=[
                "create_scene", "create_camera", "create_material",
                "create_text", "render_image", "render_animation",
                "execute_script", "animate_camera"
            ],
            input_formats=[".blend", ".py"],
            output_formats=[".png", ".jpg", ".exr", ".tiff", ".mp4", ".mov"],
            resource_requirements={"vram_gb": 2, "ram_gb": 4},
            supports_gpu=True,
            supports_cpu=True
        )

    def execute(self, operation: str, params: Dict[str, Any]) -> ExecutionResult:
        start_time = time.time()

        if operation == "execute_script":
            script = params.get("script", "")
            if not script:
                return ExecutionResult(success=False, operation=operation, error="No script provided")

            # Write script to temp file
            import tempfile
            script_file = os.path.join(tempfile.gettempdir(), "blender_script.py")
            with open(script_file, "w") as f:
                f.write(script)

            output_path = params.get("output_path", os.path.join(tempfile.gettempdir(), "blender_output.png"))
            frames = params.get("frames", 1)

            cmd = [
                self.executable,
                "-b",  # Background mode
                "-P", script_file,
                "-s", "1",
                "-e", str(frames),
                "-o", output_path,
                "-F", "PNG",
            ]
            if frames > 1:
                cmd.append("-a")

            try:
                result = subprocess.run(cmd, capture_output=True, text=True, timeout=300)
                processing_time = time.time() - start_time

                if result.returncode == 0:
                    return ExecutionResult(
                        success=True,
                        operation=operation,
                        output_path=output_path,
                        processing_time=processing_time,
                        metadata={"stdout": result.stdout[:500], "frames": frames}
                    )
                else:
                    return ExecutionResult(
                        success=False,
                        operation=operation,
                        error=f"Blender failed: {result.stderr[:500]}",
                        processing_time=processing_time
                    )
            except subprocess.TimeoutExpired:
                return ExecutionResult(
                    success=False,
                    operation=operation,
                    error="Blender execution timed out",
                    processing_time=time.time() - start_time
                )
            except Exception as e:
                return ExecutionResult(
                    success=False,
                    operation=operation,
                    error=f"Blender execution error: {str(e)}",
                    processing_time=time.time() - start_time
                )

        elif operation == "render_image":
            # Simple render using a script
            script = """
import bpy
# Clear scene
bpy.ops.object.select_all(action='DESELECT')
bpy.ops.object.delete()

# Add camera
bpy.ops.object.camera_add(location=(0, -10, 0))
cam = bpy.context.object
bpy.context.scene.camera = cam

# Add a simple cube
bpy.ops.mesh.primitive_cube_add(location=(0, 0, 1))
obj = bpy.context.object
obj.name = 'TestCube'

# Add light
bpy.ops.object.light_add(type='SUN', location=(5, 5, 10))

# Set render settings
bpy.context.scene.render.engine = 'BLENDER_EEVEE'
bpy.context.scene.render.resolution_x = 1920
bpy.context.scene.render.resolution_y = 1080
bpy.context.scene.render.filepath = bpy.path.abspath(output_path)

# Render
bpy.ops.render.render(write_still=True)
"""
            output_path = params.get("output_path", os.path.join(os.getcwd(), "blender_render.png"))
            script = script.replace("output_path", f"'{output_path}'")
            return self.execute("execute_script", {"script": script, "output_path": output_path})

        else:
            return ExecutionResult(success=False, operation=operation, error=f"Unknown operation: {operation}")


# ---------------------------------------------------------------------------
# FFmpeg Adapter
# ---------------------------------------------------------------------------

class FFmpegAdapter(ApplicationAdapter):
    """Adapter for FFmpeg."""

    def __init__(self):
        super().__init__("ffmpeg")
        self.executable = self._find_executable()

    def _find_executable(self) -> str:
        """Find FFmpeg executable."""
        # Try common paths
        paths = [
            r"C:\Users\AMITH REDDY YANALA\AppData\Local\Microsoft\WinGet\Links\ffmpeg.exe",
            r"C:\ffmpeg\bin\ffmpeg.exe",
            r"C:\Program Files\ffmpeg\bin\ffmpeg.exe",
        ]
        for p in paths:
            if os.path.exists(p):
                return p
        # Try where/which
        try:
            result = subprocess.run(["where", "ffmpeg"], capture_output=True, text=True, timeout=5)
            if result.returncode == 0:
                return result.stdout.strip().split("\n")[0]
        except Exception:
            pass
        return ""

    def health_check(self) -> AdapterHealth:
        if not self.executable:
            return AdapterHealth(available=False, status="unavailable", message="FFmpeg executable not found")

        try:
            result = subprocess.run(
                [self.executable, "-version"],
                capture_output=True, text=True, timeout=10
            )
            if result.returncode == 0:
                version_line = result.stdout.strip().split("\n")[0]
                return AdapterHealth(
                    available=True,
                    version=version_line,
                    status="healthy",
                    message="FFmpeg is available",
                    last_check=time.time()
                )
            else:
                return AdapterHealth(
                    available=False,
                    status="error",
                    message=f"FFmpeg version check failed: {result.stderr}",
                    last_check=time.time()
                )
        except Exception as e:
            return AdapterHealth(
                available=False,
                status="error",
                message=f"FFmpeg health check error: {str(e)}",
                last_check=time.time()
            )

    def get_capabilities(self) -> AdapterCapabilities:
        return AdapterCapabilities(
            name="ffmpeg",
            operations=[
                "inspect_media", "extract_frames", "encode_video",
                "extract_audio", "mix_audio", "create_thumbnail",
                "get_duration", "get_fps", "get_resolution"
            ],
            input_formats=[".mp4", ".mov", ".avi", ".mkv", ".webm", ".png", ".jpg", ".wav", ".mp3"],
            output_formats=[".mp4", ".mov", ".avi", ".mkv", ".webm", ".png", ".jpg", ".wav", ".mp3"],
            resource_requirements={"vram_gb": 0, "ram_gb": 2},
            supports_gpu=True,
            supports_cpu=True
        )

    def execute(self, operation: str, params: Dict[str, Any]) -> ExecutionResult:
        start_time = time.time()

        if operation == "inspect_media":
            input_path = params.get("input_path", "")
            if not os.path.exists(input_path):
                return ExecutionResult(success=False, operation=operation, error=f"File not found: {input_path}")

            # Use ffprobe
            ffprobe = self.executable.replace("ffmpeg", "ffprobe")
            if not os.path.exists(ffprobe):
                ffprobe = "ffprobe"

            cmd = [ffprobe, "-v", "quiet", "-print_format", "json", "-show_format", "-show_streams", input_path]
            try:
                result = subprocess.run(cmd, capture_output=True, text=True, timeout=30)
                processing_time = time.time() - start_time
                if result.returncode == 0:
                    import json
                    data = json.loads(result.stdout)
                    return ExecutionResult(
                        success=True,
                        operation=operation,
                        output_data=data,
                        processing_time=processing_time
                    )
                else:
                    return ExecutionResult(
                        success=False,
                        operation=operation,
                        error=f"ffprobe failed: {result.stderr}",
                        processing_time=processing_time
                    )
            except Exception as e:
                return ExecutionResult(success=False, operation=operation, error=str(e), processing_time=time.time() - start_time)

        elif operation == "extract_frames":
            input_path = params.get("input_path", "")
            output_dir = params.get("output_dir", "")
            fps = params.get("fps", 1)
            if not os.path.exists(input_path):
                return ExecutionResult(success=False, operation=operation, error=f"File not found: {input_path}")

            os.makedirs(output_dir, exist_ok=True)
            output_pattern = os.path.join(output_dir, "frame_%04d.png")

            cmd = [self.executable, "-i", input_path, "-vf", f"fps={fps}", output_pattern, "-y"]
            try:
                result = subprocess.run(cmd, capture_output=True, text=True, timeout=300)
                processing_time = time.time() - start_time
                if result.returncode == 0:
                    frames = [f for f in os.listdir(output_dir) if f.startswith("frame_") and f.endswith(".png")]
                    return ExecutionResult(
                        success=True,
                        operation=operation,
                        output_path=output_dir,
                        metadata={"frame_count": len(frames), "output_pattern": output_pattern},
                        processing_time=processing_time
                    )
                else:
                    return ExecutionResult(
                        success=False,
                        operation=operation,
                        error=f"Frame extraction failed: {result.stderr[:500]}",
                        processing_time=processing_time
                    )
            except Exception as e:
                return ExecutionResult(success=False, operation=operation, error=str(e), processing_time=time.time() - start_time)

        elif operation == "encode_video":
            input_path = params.get("input_path", "")
            output_path = params.get("output_path", "")
            codec = params.get("codec", "libx264")
            crf = params.get("crf", 23)
            fps = params.get("fps", 30)

            if not os.path.exists(input_path):
                return ExecutionResult(success=False, operation=operation, error=f"File not found: {input_path}")

            cmd = [self.executable, "-i", input_path, "-c:v", codec, "-crf", str(crf), "-r", str(fps), output_path, "-y"]
            try:
                result = subprocess.run(cmd, capture_output=True, text=True, timeout=300)
                processing_time = time.time() - start_time
                if result.returncode == 0 and os.path.exists(output_path):
                    return ExecutionResult(
                        success=True,
                        operation=operation,
                        output_path=output_path,
                        processing_time=processing_time
                    )
                else:
                    return ExecutionResult(
                        success=False,
                        operation=operation,
                        error=f"Encoding failed: {result.stderr[:500]}",
                        processing_time=processing_time
                    )
            except Exception as e:
                return ExecutionResult(success=False, operation=operation, error=str(e), processing_time=time.time() - start_time)

        else:
            return ExecutionResult(success=False, operation=operation, error=f"Unknown operation: {operation}")


# ---------------------------------------------------------------------------
# OpenCV Adapter
# ---------------------------------------------------------------------------

class OpenCVAdapter(ApplicationAdapter):
    """Adapter for OpenCV."""

    def __init__(self):
        super().__init__("opencv")
        self.python_path = self._find_python()

    def _find_python(self) -> str:
        """Find Python with OpenCV."""
        paths = [
            r"C:\Users\AMITH REDDY YANALA\AppData\Local\Programs\Python\Python312\python.exe",
            r"C:\Users\AMITH REDDY YANALA\AppData\Local\Programs\Python\Python311\python.exe",
        ]
        for p in paths:
            if os.path.exists(p):
                # Check if cv2 is available
                try:
                    result = subprocess.run([p, "-c", "import cv2; print(cv2.__version__)"], capture_output=True, text=True, timeout=10)
                    if result.returncode == 0:
                        return p
                except Exception:
                    pass
        return ""

    def health_check(self) -> AdapterHealth:
        if not self.python_path:
            return AdapterHealth(available=False, status="unavailable", message="Python with OpenCV not found")

        try:
            result = subprocess.run(
                [self.python_path, "-c", "import cv2; print(cv2.__version__)"],
                capture_output=True, text=True, timeout=10
            )
            if result.returncode == 0:
                version = result.stdout.strip()
                return AdapterHealth(
                    available=True,
                    version=f"OpenCV {version}",
                    status="healthy",
                    message="OpenCV is available",
                    last_check=time.time()
                )
            else:
                return AdapterHealth(
                    available=False,
                    status="error",
                    message=f"OpenCV import failed: {result.stderr}",
                    last_check=time.time()
                )
        except Exception as e:
            return AdapterHealth(
                available=False,
                status="error",
                message=f"OpenCV health check error: {str(e)}",
                last_check=time.time()
            )

    def get_capabilities(self) -> AdapterCapabilities:
        return AdapterCapabilities(
            name="opencv",
            operations=[
                "chroma_key", "object_remove", "track_object",
                "camera_track", "add_shadow", "add_reflection",
                "add_light_rays", "generate_particles", "resize",
                "convert_color", "detect_faces", "compute_optical_flow"
            ],
            input_formats=[".png", ".jpg", ".jpeg", ".bmp", ".tiff", ".mp4", ".mov", ".avi"],
            output_formats=[".png", ".jpg", ".jpeg", ".bmp", ".tiff", ".mp4", ".mov", ".avi"],
            resource_requirements={"vram_gb": 0, "ram_gb": 2},
            supports_gpu=False,
            supports_cpu=True
        )

    def execute(self, operation: str, params: Dict[str, Any]) -> ExecutionResult:
        # OpenCV operations require the aidirector module
        # This adapter provides health check and capability discovery
        # Actual execution is done through the vfx_engine module directly
        return ExecutionResult(
            success=False,
            operation=operation,
            error="OpenCV operations should be executed through the vfx_engine module directly",
            metadata={"note": "Use aidirector.vfx_engine functions directly"}
        )


# ---------------------------------------------------------------------------
# DaVinci Resolve Adapter
# ---------------------------------------------------------------------------

class ResolveAdapter(ApplicationAdapter):
    """Adapter for DaVinci Resolve."""

    def __init__(self):
        super().__init__("resolve")
        self.executable = self._find_executable()

    def _find_executable(self) -> str:
        """Find Resolve executable."""
        paths = [
            r"C:\Program Files\Blackmagic Design\DaVinci Resolve\Resolve.exe",
        ]
        for p in paths:
            if os.path.exists(p):
                return p
        return ""

    def health_check(self) -> AdapterHealth:
        if not self.executable:
            return AdapterHealth(available=False, status="unavailable", message="Resolve executable not found")

        # Check if Resolve is running
        try:
            result = subprocess.run(
                ["tasklist", "/FI", "IMAGENAME eq Resolve.exe"],
                capture_output=True, text=True, timeout=10
            )
            if "Resolve.exe" in result.stdout:
                return AdapterHealth(
                    available=True,
                    version="Resolve (running)",
                    status="healthy",
                    message="DaVinci Resolve is running",
                    last_check=time.time()
                )
            else:
                return AdapterHealth(
                    available=True,
                    version="Resolve (installed)",
                    status="available",
                    message="DaVinci Resolve is installed but not running",
                    last_check=time.time()
                )
        except Exception as e:
            return AdapterHealth(
                available=False,
                status="error",
                message=f"Resolve health check error: {str(e)}",
                last_check=time.time()
            )

    def get_capabilities(self) -> AdapterCapabilities:
        return AdapterCapabilities(
            name="resolve",
            operations=[
                "create_project", "import_media", "create_timeline",
                "add_clip", "apply_color_grade", "export_timeline",
                "get_project_info", "list_timelines"
            ],
            input_formats=[".mp4", ".mov", ".avi", ".mkv", ".wav", ".mp3", ".png", ".jpg", ".dng", ".r3d"],
            output_formats=[".mp4", ".mov", ".mxf", ".dpx", ".tif", ".png", ".jpg"],
            resource_requirements={"vram_gb": 4, "ram_gb": 8},
            supports_gpu=True,
            supports_cpu=True
        )

    def execute(self, operation: str, params: Dict[str, Any]) -> ExecutionResult:
        # Resolve execution requires the Resolve scripting API
        # This adapter provides health check and capability discovery
        # Actual execution is done through the resolve MCP or scripting API
        return ExecutionResult(
            success=False,
            operation=operation,
            error="Resolve operations require the Resolve scripting API or MCP integration",
            metadata={"note": "Use resolve_mcp_action.py or Resolve scripting API directly"}
        )


# ---------------------------------------------------------------------------
# ComfyUI Adapter
# ---------------------------------------------------------------------------

class ComfyUIAdapter(ApplicationAdapter):
    """Adapter for ComfyUI."""

    def __init__(self):
        super().__init__("comfyui")
        self.base_url = "http://127.0.0.1:8188"
        self.installation_path = self._find_installation()

    def _find_installation(self) -> str:
        """Find ComfyUI installation."""
        paths = [
            r"C:\davinci ai\_VideoProductionStudio\_StudioEngine\ComfyUI",
            r"C:\Users\AMITH REDDY YANALA\Downloads\ComfyUI-SecondUnit-main",
        ]
        # The active installation is at StudioEngine\ComfyUI (has main.py and models)
        for p in paths:
            if os.path.exists(p):
                # Check for main.py or comfyui.py
                if os.path.exists(os.path.join(p, "main.py")) or os.path.exists(os.path.join(p, "comfyui.py")):
                    return p
        return ""

    def health_check(self) -> AdapterHealth:
        if not self.installation_path:
            return AdapterHealth(available=False, status="unavailable", message="ComfyUI installation not found")

        # Try to connect to ComfyUI API
        try:
            import urllib.request
            req = urllib.request.urlopen(f"{self.base_url}/system_stats", timeout=5)
            if req.status == 200:
                import json
                data = json.loads(req.read())
                return AdapterHealth(
                    available=True,
                    version=data.get("system", {}).get("comfyui_version", "unknown"),
                    status="healthy",
                    message="ComfyUI is running and accessible",
                    last_check=time.time()
                )
        except Exception:
            pass

        return AdapterHealth(
            available=True,
            version="installed",
            status="available",
            message="ComfyUI is installed but not running (start with: python main.py)",
            last_check=time.time()
        )

    def get_capabilities(self) -> AdapterCapabilities:
        return AdapterCapabilities(
            name="comfyui",
            operations=[
                "submit_workflow", "poll_status", "get_history",
                "get_output", "list_models", "list_nodes"
            ],
            input_formats=[".json", ".png", ".jpg", ".mp4"],
            output_formats=[".png", ".jpg", ".mp4", ".webm", ".gif"],
            resource_requirements={"vram_gb": 4, "ram_gb": 8},
            supports_gpu=True,
            supports_cpu=True
        )

    def execute(self, operation: str, params: Dict[str, Any]) -> ExecutionResult:
        import urllib.request
        import json

        if operation == "submit_workflow":
            workflow = params.get("workflow", {})
            if not workflow:
                return ExecutionResult(success=False, operation=operation, error="No workflow provided")

            try:
                data = json.dumps({"prompt": workflow}).encode("utf-8")
                req = urllib.request.Request(f"{self.base_url}/prompt", data=data, headers={"Content-Type": "application/json"})
                response = urllib.request.urlopen(req, timeout=30)
                result = json.loads(response.read())
                return ExecutionResult(
                    success=True,
                    operation=operation,
                    output_data=result,
                    metadata={"prompt_id": result.get("prompt_id")}
                )
            except Exception as e:
                return ExecutionResult(success=False, operation=operation, error=f"ComfyUI submit failed: {str(e)}")

        elif operation == "poll_status":
            prompt_id = params.get("prompt_id", "")
            try:
                req = urllib.request.urlopen(f"{self.base_url}/history/{prompt_id}", timeout=10)
                data = json.loads(req.read())
                return ExecutionResult(success=True, operation=operation, output_data=data)
            except Exception as e:
                return ExecutionResult(success=False, operation=operation, error=f"ComfyUI poll failed: {str(e)}")

        else:
            return ExecutionResult(success=False, operation=operation, error=f"Unknown operation: {operation}")


# ---------------------------------------------------------------------------
# Integration Registry
# ---------------------------------------------------------------------------

class IntegrationRegistry:
    """Central registry for all application adapters."""

    def __init__(self):
        self._adapters: Dict[str, ApplicationAdapter] = {}
        self._register_defaults()

    def _register_defaults(self):
        """Register default adapters."""
        self.register("blender", BlenderAdapter())
        self.register("ffmpeg", FFmpegAdapter())
        self.register("opencv", OpenCVAdapter())
        self.register("resolve", ResolveAdapter())
        self.register("comfyui", ComfyUIAdapter())

    def register(self, name: str, adapter: ApplicationAdapter):
        """Register an adapter."""
        self._adapters[name] = adapter
        log.info("Registered adapter: %s", name)

    def get(self, name: str) -> Optional[ApplicationAdapter]:
        """Get an adapter by name."""
        return self._adapters.get(name)

    def list_adapters(self) -> List[str]:
        """List all registered adapter names."""
        return list(self._adapters.keys())

    def get_available(self) -> List[str]:
        """Get list of available adapters."""
        return [name for name, adapter in self._adapters.items() if adapter.is_available()]

    def get_health_status(self) -> Dict[str, AdapterHealth]:
        """Get health status of all adapters."""
        return {name: adapter.health_check() for name, adapter in self._adapters.items()}

    def get_capabilities(self) -> Dict[str, AdapterCapabilities]:
        """Get capabilities of all adapters."""
        return {name: adapter.get_capabilities() for name, adapter in self._adapters.items()}

    def execute(self, adapter_name: str, operation: str, params: Dict[str, Any]) -> ExecutionResult:
        """Execute an operation on an adapter."""
        adapter = self.get(adapter_name)
        if adapter is None:
            return ExecutionResult(success=False, operation=operation, error=f"Adapter not found: {adapter_name}")

        if not adapter.is_available():
            return ExecutionResult(success=False, operation=operation, error=f"Adapter not available: {adapter_name}")

        return adapter.execute(operation, params)


# Global registry instance
_registry = None


def get_registry() -> IntegrationRegistry:
    """Get the global integration registry."""
    global _registry
    if _registry is None:
        _registry = IntegrationRegistry()
    return _registry


def health_check_all() -> Dict[str, Dict[str, Any]]:
    """Run health checks on all adapters."""
    registry = get_registry()
    results = {}
    for name, adapter in registry._adapters.items():
        health = adapter.health_check()
        results[name] = {
            "available": health.available,
            "version": health.version,
            "status": health.status,
            "message": health.message,
        }
    return results