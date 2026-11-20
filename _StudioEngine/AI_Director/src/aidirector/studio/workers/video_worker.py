"""AI Video Generation Worker for FRAME Studio.

Produces broadcast-ready moving video clips via:
1. Primary Route: Genuine Wan 2.2 TI2V 5B temporal video diffusion inference through ComfyUI
   (quantized with dynamic fp8_e4m3fn, 640x384, 17 frames, 10 steps, 16fps).
2. Conforming / Retiming: Scaled to 1080p24 for timeline integration.
3. Fallback Route: Explicitly labelled 2.5D subpixel camera motion (FFmpeg zoompan/pan/tilt/crane)
   when Wan inference fails or GPU lease headroom requires fallback.
"""

from __future__ import annotations

import asyncio
import json
import logging
import os
import shutil
import subprocess
import time
import urllib.error
import urllib.request
from pathlib import Path
from typing import Any, Dict, Optional, Tuple

from ..gpu_manager import GPUResourceManager

log = logging.getLogger("studio.video_worker")

# Resolve FFmpeg executable
DEFAULT_FFMPEG = Path(r"C:\Users\AMITH REDDY YANALA\AppData\Local\Microsoft\WinGet\Links\ffmpeg.exe")


class VideoPath(Path):
    """Path subclass that carries execution provenance and generation metadata."""
    actual_method: str = "wan22_diffusion"
    model_name: str = "wan2.2_ti2v_5B_fp16.safetensors"
    quantization_mode: str = "fp8_e4m3fn"
    resolution: str = "640x384"
    frame_count: int = 17
    fps: float = 16.0
    sampling_steps: int = 10
    generation_duration: float = 0.0
    peak_vram_mb: float = 0.0
    fallback_reason: Optional[str] = None
    output_path: Optional[Path] = None
    metadata_dict: Dict[str, Any] = {}


class AIVideoWorker:
    """Manages AI-driven video synthesis and camera motion transformations."""

    def __init__(
        self,
        comfy_url: str = "http://127.0.0.1:8188",
        output_dir: Optional[Path] = None,
        comfy_input_dir: Optional[Path] = None,
        comfy_output_dir: Optional[Path] = None,
    ) -> None:
        self.comfy_url = comfy_url.rstrip("/")
        self.output_dir = output_dir or Path(r"C:\davinci ai\_VideoProductionStudio\Morning\05_VFX_and_Generative\Generated_Video")
        self.output_dir.mkdir(parents=True, exist_ok=True)
        self.comfy_input_dir = comfy_input_dir or Path(r"C:\davinci ai\_VideoProductionStudio\_StudioEngine\ComfyUI\input")
        self.comfy_input_dir.mkdir(parents=True, exist_ok=True)
        self.comfy_output_dir = comfy_output_dir or Path(r"C:\davinci ai\_VideoProductionStudio\_StudioEngine\ComfyUI\output")
        self.gpu_mgr = GPUResourceManager()
        self.ffmpeg_bin = self._resolve_ffmpeg()
        self.last_result: Optional[VideoPath] = None

    def _resolve_ffmpeg(self) -> Path:
        if DEFAULT_FFMPEG.is_file():
            return DEFAULT_FFMPEG
        found = shutil.which("ffmpeg")
        if found:
            return Path(found)
        return Path("ffmpeg")

    async def generate_moving_video(
        self,
        prompt: str,
        initial_image_path: Optional[Path] = None,
        duration: float = 5.0,
        fps: int = 24,
        motion_type: str = "flow_forward",
        job_id: str = "video_job",
        timeout: float = 300.0,
        width: int = 640,
        height: int = 384,
        length: int = 17,
        steps: int = 10,
        cfg: float = 5.0,
        seed: int = 42,
        force_fallback: bool = False,
    ) -> VideoPath:
        """Generate a moving video clip with Wan 2.2 TI2V as primary and 2.5D motion as fallback.

        Always returns a VideoPath carrying provenance metadata:
        - actual_method: 'wan22_diffusion' or 'camera_motion_2.5d'
        - metadata_dict: Complete execution telemetry and model specifications.
        """
        target_video = self.output_dir / f"clip_{job_id}.mp4"

        # Acquire GPU lease (Wan 2.2 needs ~7.4 GB VRAM headroom)
        async with self.gpu_mgr.acquire_lease("ai_video", job_id, required_vram_mb=7168):
            fallback_reason: Optional[str] = None

            # Primary Route: Genuine Wan 2.2 TI2V 5B Diffusion Inference
            if not force_fallback:
                try:
                    log.info("Executing primary route: Wan 2.2 TI2V 5B diffusion inference for '%s'...", job_id)
                    raw_wan_video, gen_time, peak_vram = await self._generate_wan22_video(
                        prompt=prompt,
                        initial_image_path=initial_image_path,
                        job_id=job_id,
                        width=width,
                        height=height,
                        length=length,
                        steps=steps,
                        cfg=cfg,
                        seed=seed,
                        fps=16.0,
                        timeout=timeout,
                    )

                    # Conform and upscale to 1080p24 for master timeline integration
                    self._conform_to_timeline(
                        source_video=raw_wan_video,
                        target_video=target_video,
                        duration=duration,
                        fps=fps,
                    )

                    res = VideoPath(target_video)
                    res.actual_method = "wan22_diffusion"
                    res.model_name = "wan2.2_ti2v_5B_fp16.safetensors"
                    res.quantization_mode = "fp8_e4m3fn"
                    res.resolution = f"{width}x{height}"
                    res.frame_count = length
                    res.fps = float(fps)
                    res.sampling_steps = steps
                    res.generation_duration = gen_time
                    res.peak_vram_mb = peak_vram
                    res.fallback_reason = None
                    res.output_path = target_video
                    res.metadata_dict = {
                        "actual_method": "wan22_diffusion",
                        "model_name": "wan2.2_ti2v_5B_fp16.safetensors",
                        "quantization_mode": "fp8_e4m3fn",
                        "resolution": f"{width}x{height}",
                        "frame_count": length,
                        "fps": float(fps),
                        "sampling_steps": steps,
                        "generation_duration": gen_time,
                        "peak_vram_mb": peak_vram,
                        "fallback_reason": None,
                        "output_path": str(target_video),
                    }
                    self.last_result = res
                    log.info("Successfully produced genuine Wan 2.2 AI video: %s (%.1fs, peak VRAM: %.0f MB)", target_video, gen_time, peak_vram)
                    return res

                except Exception as exc:
                    log.warning("Wan 2.2 TI2V inference failed (%s); activating 2.5D camera motion fallback.", exc)
                    fallback_reason = str(exc)
            else:
                fallback_reason = "Manual force_fallback flag requested"

            # Fallback Route: Explicitly Labelled 2.5D Subpixel Camera Motion
            t_fb_start = time.time()
            if initial_image_path and initial_image_path.is_file():
                fallback_out = self.render_camera_motion_clip(
                    image_path=initial_image_path,
                    output_path=target_video,
                    duration=duration,
                    fps=fps,
                    motion_type=motion_type,
                )
            else:
                fallback_out = self.render_synthetic_motion_clip(
                    output_path=target_video,
                    duration=duration,
                    fps=fps,
                    theme="forest_river",
                )

            fb_duration = time.time() - t_fb_start
            res = VideoPath(fallback_out)
            res.actual_method = "camera_motion_2.5d"
            res.model_name = "ffmpeg_zoompan_2.5d"
            res.quantization_mode = "none"
            res.resolution = "1920x1080"
            res.frame_count = int(duration * fps)
            res.fps = float(fps)
            res.sampling_steps = 0
            res.generation_duration = fb_duration
            res.peak_vram_mb = 0.0
            res.fallback_reason = fallback_reason
            res.output_path = fallback_out
            res.metadata_dict = {
                "actual_method": "camera_motion_2.5d",
                "model_name": "ffmpeg_zoompan_2.5d",
                "quantization_mode": "none",
                "resolution": "1920x1080",
                "frame_count": int(duration * fps),
                "fps": float(fps),
                "sampling_steps": 0,
                "generation_duration": fb_duration,
                "peak_vram_mb": 0.0,
                "fallback_reason": fallback_reason,
                "output_path": str(fallback_out),
            }
            self.last_result = res
            log.info("Produced 2.5D fallback motion clip: %s (Reason: %s)", fallback_out, fallback_reason)
            return res

    async def _generate_wan22_video(
        self,
        prompt: str,
        initial_image_path: Optional[Path],
        job_id: str,
        width: int = 640,
        height: int = 384,
        length: int = 17,
        steps: int = 10,
        cfg: float = 5.0,
        seed: int = 42,
        fps: float = 16.0,
        timeout: float = 300.0,
    ) -> Tuple[Path, float, float]:
        """Dispatch Wan 2.2 TI2V 5B graph to ComfyUI and monitor execution."""
        # 1. Health check ComfyUI
        try:
            req_check = urllib.request.Request(f"{self.comfy_url}/system_stats")
            with urllib.request.urlopen(req_check, timeout=3) as resp:
                if resp.status != 200:
                    raise RuntimeError(f"ComfyUI system_stats returned status {resp.status}")
        except Exception as e:
            raise RuntimeError(f"ComfyUI server at {self.comfy_url} is unreachable: {e}")

        # 2. Stage start image in ComfyUI input directory
        if initial_image_path and initial_image_path.is_file():
            img_filename = f"wan_in_{job_id}_{int(time.time())}.png"
            dest_input = self.comfy_input_dir / img_filename
            shutil.copy2(initial_image_path, dest_input)
        else:
            default_example = self.comfy_input_dir / "example.png"
            if default_example.is_file():
                img_filename = "example.png"
            else:
                raise FileNotFoundError("No initial image or example.png found for Wan 2.2 Image-to-Video")

        # 3. Construct Wan 2.2 TI2V API Prompt
        prompt_workflow = {
            "1": {
                "class_type": "UNETLoader",
                "inputs": {
                    "unet_name": "wan2.2_ti2v_5B_fp16.safetensors",
                    "weight_dtype": "fp8_e4m3fn"
                }
            },
            "2": {
                "class_type": "ModelSamplingSD3",
                "inputs": {
                    "model": ["1", 0],
                    "shift": 8.0
                }
            },
            "3": {
                "class_type": "CLIPLoader",
                "inputs": {
                    "clip_name": "umt5_xxl_fp8_e4m3fn_scaled.safetensors",
                    "type": "wan",
                    "device": "default"
                }
            },
            "4": {
                "class_type": "CLIPTextEncode",
                "inputs": {
                    "clip": ["3", 0],
                    "text": prompt
                }
            },
            "5": {
                "class_type": "CLIPTextEncode",
                "inputs": {
                    "clip": ["3", 0],
                    "text": "blurry, low quality, static, deformed, artifact, text, watermark, distorted, bad hands"
                }
            },
            "6": {
                "class_type": "VAELoader",
                "inputs": {
                    "vae_name": "wan2.2_vae.safetensors"
                }
            },
            "7": {
                "class_type": "LoadImage",
                "inputs": {
                    "image": img_filename
                }
            },
            "8": {
                "class_type": "Wan22ImageToVideoLatent",
                "inputs": {
                    "vae": ["6", 0],
                    "start_image": ["7", 0],
                    "width": width,
                    "height": height,
                    "length": length,
                    "batch_size": 1
                }
            },
            "9": {
                "class_type": "KSampler",
                "inputs": {
                    "model": ["2", 0],
                    "positive": ["4", 0],
                    "negative": ["5", 0],
                    "latent_image": ["8", 0],
                    "seed": seed,
                    "steps": steps,
                    "cfg": cfg,
                    "sampler_name": "uni_pc",
                    "scheduler": "simple",
                    "denoise": 1.0
                }
            },
            "10": {
                "class_type": "VAEDecode",
                "inputs": {
                    "samples": ["9", 0],
                    "vae": ["6", 0]
                }
            },
            "11": {
                "class_type": "VHS_VideoCombine",
                "inputs": {
                    "images": ["10", 0],
                    "frame_rate": float(fps),
                    "loop_count": 0,
                    "pingpong": False,
                    "filename_prefix": f"Wan22_{job_id}",
                    "format": "video/h264-mp4",
                    "save_output": True
                }
            }
        }

        # 4. Submit prompt to ComfyUI
        payload = json.dumps({"prompt": prompt_workflow}).encode("utf-8")
        req = urllib.request.Request(
            f"{self.comfy_url}/prompt",
            data=payload,
            headers={"Content-Type": "application/json"}
        )

        try:
            with urllib.request.urlopen(req, timeout=10) as resp:
                res_data = json.loads(resp.read().decode())
                prompt_id = res_data.get("prompt_id")
                if not prompt_id:
                    raise RuntimeError(f"ComfyUI prompt submission returned no prompt_id: {res_data}")
        except urllib.error.HTTPError as he:
            err_body = he.read().decode()
            raise RuntimeError(f"ComfyUI rejected prompt ({he.code}): {err_body}")

        # 5. Poll history and monitor VRAM
        t0 = time.time()
        peak_vram = self.gpu_mgr.query_gpu().vram_used_mb
        raw_output_path: Optional[Path] = None

        while time.time() - t0 < timeout:
            await asyncio.sleep(2.0)
            curr_vram = self.gpu_mgr.query_gpu().vram_used_mb
            if curr_vram > peak_vram:
                peak_vram = curr_vram

            try:
                h_req = urllib.request.Request(f"{self.comfy_url}/history/{prompt_id}")
                with urllib.request.urlopen(h_req, timeout=5) as h_resp:
                    h_data = json.loads(h_resp.read().decode())
                    if prompt_id in h_data:
                        record = h_data[prompt_id]
                        status = record.get("status", {})
                        if status.get("status_str") == "error":
                            raise RuntimeError(f"ComfyUI execution error: {status.get('messages')}")

                        # Locate output video
                        outputs = record.get("outputs", {})
                        if "11" in outputs and "gifs" in outputs["11"] and len(outputs["11"]["gifs"]) > 0:
                            gif_info = outputs["11"]["gifs"][0]
                            fullpath = gif_info.get("fullpath")
                            if fullpath and os.path.isfile(fullpath):
                                raw_output_path = Path(fullpath)
                                break
                            fn = gif_info.get("filename")
                            if fn and (self.comfy_output_dir / fn).is_file():
                                raw_output_path = self.comfy_output_dir / fn
                                break
            except urllib.error.URLError:
                pass

        if not raw_output_path or not raw_output_path.is_file():
            # Fallback check directly in output dir
            candidates = list(self.comfy_output_dir.glob(f"Wan22_{job_id}*.mp4"))
            if candidates:
                raw_output_path = sorted(candidates, key=lambda x: x.stat().st_mtime, reverse=True)[0]
            else:
                raise TimeoutError(f"Wan 2.2 generation timed out after {timeout}s for job {job_id}")

        gen_duration = time.time() - t0
        return raw_output_path, gen_duration, peak_vram

    def _conform_to_timeline(
        self,
        source_video: Path,
        target_video: Path,
        duration: float = 5.0,
        fps: int = 24,
    ) -> None:
        """Conform raw Wan temporal output to target timeline duration and 1080p24."""
        cmd = [
            str(self.ffmpeg_bin), "-y",
            "-stream_loop", "-1",
            "-i", str(source_video),
            "-vf", f"scale=1920:1080:flags=lanczos,fps={fps}",
            "-t", f"{duration:.3f}",
            "-c:v", "libx264", "-preset", "fast", "-crf", "18",
            "-pix_fmt", "yuv420p",
            str(target_video),
        ]
        subprocess.check_call(cmd, stdout=subprocess.DEVNULL, stderr=subprocess.DEVNULL)

    def render_camera_motion_clip(
        self,
        image_path: Path,
        output_path: Path,
        duration: float = 5.0,
        fps: int = 24,
        motion_type: str = "slow_zoom_in",
    ) -> Path:
        """Render high-precision cinematic camera movement from a still frame using FFmpeg.

        Motions supported:
        - slow_zoom_in: Smooth 24fps push-in towards the focal plane
        - slow_zoom_out: Pull-back revealing expansive surroundings
        - slow_pan_right: Left-to-right panoramic drift
        - crane_up: Subtle vertical upward elevation
        """
        frames = int(duration * fps)

        if motion_type == "slow_zoom_in":
            z_expr = "min(zoom+0.0006, 1.18)"
            vf = (
                f"scale=3840:2160,zoompan=z='{z_expr}':d={frames}:"
                f"x='iw/2-(iw/zoom/2)':y='ih/2-(ih/zoom/2)':s=1920x1080:fps={fps},"
                f"format=yuv420p"
            )
        elif motion_type == "slow_zoom_out":
            vf = (
                f"scale=3840:2160,zoompan=z='1.15-0.0005*on':d={frames}:"
                f"x='iw/2-(iw/zoom/2)':y='ih/2-(ih/zoom/2)':s=1920x1080:fps={fps},"
                f"format=yuv420p"
            )
        elif motion_type == "slow_pan_right":
            vf = (
                f"scale=3840:2160,zoompan=z='1.1':d={frames}:"
                f"x='iw*0.05+(iw*0.08)*on/{frames}':y='ih/2-(ih/zoom/2)':s=1920x1080:fps={fps},"
                f"format=yuv420p"
            )
        else:
            vf = (
                f"scale=3840:2160,zoompan=z='1.0+0.0004*on':d={frames}:"
                f"x='iw/2-(iw/zoom/2)':y='ih/2-(ih/zoom/2)':s=1920x1080:fps={fps},"
                f"format=yuv420p"
            )

        cmd = [
            str(self.ffmpeg_bin), "-y",
            "-loop", "1", "-i", str(image_path),
            "-vf", vf,
            "-t", f"{duration:.3f}",
            "-c:v", "libx264", "-preset", "fast", "-crf", "18",
            "-pix_fmt", "yuv420p",
            str(output_path),
        ]
        subprocess.check_call(cmd, stdout=subprocess.DEVNULL, stderr=subprocess.DEVNULL)
        log.info("Rendered 2.5D camera motion clip: %s (%s, %.1fs)", output_path, motion_type, duration)
        return output_path

    def render_synthetic_motion_clip(
        self,
        output_path: Path,
        duration: float = 5.0,
        fps: int = 24,
        theme: str = "forest_river",
    ) -> Path:
        """Synthesize a moving cinematic footage clip with dynamic water ripples and 24fps motion."""
        vf = (
            f"nullsrc=s=1920x1080:r={fps},format=yuv420p,"
            f"geq=r='15+35*sin(X/80+T*2)*cos(Y/120+T)+25*sin(X/40-T)':"
            f"g='45+60*sin(X/70+T*2.2)*cos(Y/100+T)+35*sin(Y/50+T*1.5)':"
            f"b='55+70*sin(X/90+T*1.8)*cos(Y/110+T)+40*sin(X/30+T*2)',"
            f"boxblur=12:6,"
            f"curves=preset=strong_contrast,format=yuv420p"
        )

        cmd = [
            str(self.ffmpeg_bin), "-y",
            "-f", "lavfi", "-i", vf,
            "-t", f"{duration:.3f}",
            "-c:v", "libx264", "-preset", "fast", "-crf", "18",
            "-pix_fmt", "yuv420p",
            str(output_path),
        ]
        subprocess.check_call(cmd, stdout=subprocess.DEVNULL, stderr=subprocess.DEVNULL)
        log.info("Rendered synthetic motion clip: %s", output_path)
        return output_path
