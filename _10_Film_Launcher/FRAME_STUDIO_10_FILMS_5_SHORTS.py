from __future__ import annotations

"""FRAME Studio 10-film / 5-short local production orchestrator.

Runs against the user's existing local AI Director, ComfyUI, FFmpeg and
DaVinci Resolve MCP installations. It is deliberately source-safe and
idempotent: source clips are only read/imported; all outputs go to a new
project folder. Existing Resolve projects and exports are never overwritten.

Usage:
  python FRAME_STUDIO_10_FILMS_5_SHORTS.py
  python FRAME_STUDIO_10_FILMS_5_SHORTS.py --skip-comfy --skip-resolve
  python FRAME_STUDIO_10_FILMS_5_SHORTS.py --resume

The script must run on the Windows machine where FRAME Studio is installed.
"""

import argparse
import asyncio
import hashlib
import json
import os
import re
import shutil
import subprocess
import sys
import time
import traceback
import urllib.error
import urllib.parse
import urllib.request
import zipfile
from datetime import datetime
from pathlib import Path
from typing import Any, Iterable

ROOT = Path(r"C:\davinci ai")
STUDIO = ROOT / "_VideoProductionStudio"
ENGINE = STUDIO / "_StudioEngine"
MORNING = STUDIO / "Morning"
AI_DIRECTOR_SOURCE = ENGINE / "workspace" / "AI_Director" / "source_media"
AI_DIRECTOR_BASE = "http://127.0.0.1:8484"
COMFY_BASE = "http://127.0.0.1:8188"
OLLAMA_BASE = "http://127.0.0.1:11434"
QUALITY_PIPELINE = ENGINE / "quality_pipeline.py"
QUALITY_PYTHON = ENGINE / "studio_venv" / "Scripts" / "python.exe"
COMFY_ROOT = ENGINE / "ComfyUI"
COMFY_PYTHON = COMFY_ROOT / ".venv" / "Scripts" / "python.exe"
COMFY_OUTPUT = COMFY_ROOT / "output"
WAN_MODEL = COMFY_ROOT / "models" / "diffusion_models" / "wan2.2_ti2v_5B_fp16.safetensors"
WAN_VAE = COMFY_ROOT / "models" / "vae" / "wan2.2_vae.safetensors"
WAN_TEXT = COMFY_ROOT / "models" / "text_encoders" / "umt5_xxl_fp8_e4m3fn_scaled.safetensors"
SDXL_MODEL = COMFY_ROOT / "models" / "checkpoints" / "sd_xl_base_1.0.safetensors"
# The genuine SDXL Base 1.0 checkpoint is roughly 6.8 GiB. Never treat a
# partial range-resume download as usable just because it exceeds 5 GB.
SDXL_MIN_BYTES = 6_800_000_000
SDXL_EXPECTED_SHA256 = "31e35c80fc4829d14f90153f4c74cd59c90b779f6afe05a74cd6120b893f7e5b"
WAN_EXPECTED_BYTES = {
    "diffusion": 9_999_658_848,
    "vae": 1_409_400_960,
    "text_encoder": 6_735_906_897,
}
CGI_IDENT = MORNING / "16_Quality_Reframe_Studio" / "CGI" / "FRAME_STUDIO_CGI_IDENT.mp4"
FFMPEG_CANDIDATES = [
    Path(r"C:\Users\AMITH REDDY YANALA\AppData\Local\Microsoft\WinGet\Links\ffmpeg.exe"),
    Path(r"C:\ffmpeg\bin\ffmpeg.exe"),
]
FFPROBE_CANDIDATES = [
    Path(r"C:\Users\AMITH REDDY YANALA\AppData\Local\Microsoft\WinGet\Links\ffprobe.exe"),
    Path(r"C:\ffmpeg\bin\ffprobe.exe"),
]
RESOLVE_MCP_ROOT = Path(r"C:\Users\AMITH REDDY YANALA\AppData\Local\davinci-resolve-mcp")
RESOLVE_MCP_PYTHON = RESOLVE_MCP_ROOT / "venv" / "Scripts" / "python.exe"
RESOLVE_MCP_SERVER = RESOLVE_MCP_ROOT / "src" / "server.py"
RESOLVE_SCRIPT_API = Path(r"C:\ProgramData\Blackmagic Design\DaVinci Resolve\Support\Developer\Scripting")
RESOLVE_SCRIPT_LIB = Path(r"C:\Program Files\Blackmagic Design\DaVinci Resolve\fusionscript.dll")
RESOLVE_SCRIPT_MODULES = RESOLVE_SCRIPT_API / "Modules"

STAMP = datetime.now().strftime("%Y%m%d_%H%M%S")
OUTPUT_ROOT = MORNING / f"20_Five_Films_Five_Shorts_{STAMP}"
DIRS = {
    "plans": OUTPUT_ROOT / "01_Plans_and_Interchange",
    "previews": OUTPUT_ROOT / "02_AI_Director_Previews",
    "quality": OUTPUT_ROOT / "03_Quality_Passes",
    "longforms": OUTPUT_ROOT / "04_Final_Masters" / "Longform_16x9",
    "shorts": OUTPUT_ROOT / "04_Final_Masters" / "Shorts_9x16",
    "wan": OUTPUT_ROOT / "05_AI_Generated" / "Wan_2_2",
    "posters": OUTPUT_ROOT / "05_AI_Generated" / "SDXL_Posters",
    "resolve": OUTPUT_ROOT / "06_Resolve_Handoff",
    "reports": OUTPUT_ROOT / "07_Reports",
    "logs": OUTPUT_ROOT / "08_Logs",
}
STATE_FILE = OUTPUT_ROOT / "production_state.json"
REPORT_FILE = DIRS["reports"] / "FINAL_PRODUCTION_REPORT.json"


def configure_output_root(path: Path) -> None:
    """Rebind all output paths for an explicit or resumed production folder."""
    global STAMP, OUTPUT_ROOT, DIRS, STATE_FILE, REPORT_FILE
    OUTPUT_ROOT = path.resolve()
    STAMP = OUTPUT_ROOT.name.removeprefix("20_Five_Films_Five_Shorts_")
    DIRS = {
        "plans": OUTPUT_ROOT / "01_Plans_and_Interchange",
        "previews": OUTPUT_ROOT / "02_AI_Director_Previews",
        "quality": OUTPUT_ROOT / "03_Quality_Passes",
        "longforms": OUTPUT_ROOT / "04_Final_Masters" / "Longform_16x9",
        "shorts": OUTPUT_ROOT / "04_Final_Masters" / "Shorts_9x16",
        "wan": OUTPUT_ROOT / "05_AI_Generated" / "Wan_2_2",
        "posters": OUTPUT_ROOT / "05_AI_Generated" / "SDXL_Posters",
        "resolve": OUTPUT_ROOT / "06_Resolve_Handoff",
        "reports": OUTPUT_ROOT / "07_Reports",
        "logs": OUTPUT_ROOT / "08_Logs",
    }
    STATE_FILE = OUTPUT_ROOT / "production_state.json"
    REPORT_FILE = DIRS["reports"] / "FINAL_PRODUCTION_REPORT.json"


def find_resume_root(explicit: Path | None = None) -> Path:
    if explicit is not None:
        candidate = explicit.expanduser().resolve()
        if not (candidate / "production_state.json").is_file():
            raise FileNotFoundError(f"No production_state.json exists in --output-root {candidate}")
        return candidate
    candidates = sorted(
        (p for p in MORNING.glob("20_Five_Films_Five_Shorts_*")
         if (p / "production_state.json").is_file()),
        key=lambda p: p.stat().st_mtime,
        reverse=True,
    )
    if not candidates:
        raise FileNotFoundError("No previous 10-film production folder found. Run once without --resume.")
    return candidates[0]


FILMS = [
    {
        "slug": "01_the_long_way_home",
        "title": "THE LONG WAY HOME",
        "kind": "longform",
        "duration": 300,
        "profile": "cinematic_travel",
        "preset": "cinematic",
        "flow": ["Cold open", "Departure and orientation", "The journey unfolds", "Places and details", "The emotional centre", "The high point", "Quiet return and closing image"],
        "prompt": (
            "Create a polished 16:9 cinematic travel film from the existing source footage. "
            "Build a coherent journey with a visually arresting cold open, clear orientation, "
            "progression through movement and place, intimate details, one emotional centre, "
            "a visual payoff and a calm final image. Prefer strong establishing shots, purposeful "
            "movement, matching geography and light continuity, and varied shot scales. "
            "Do not invent locations, events, dialogue or people. Do not use unsupported transcript "
            "claims. Preserve natural sound where it contributes to the scene; avoid repetitive "
            "shots, excessive transitions and generic montage filler. Make the cut feel authored, "
            "not like an automatic slideshow."
        ),
    },
    {
        "slug": "02_monsoon_miles",
        "title": "MONSOON MILES",
        "kind": "longform",
        "duration": 270,
        "profile": "adventure_fast",
        "preset": "adventure",
        "flow": ["Immediate action hook", "Set the route", "Momentum builds", "Obstacles and weather", "Peak movement sequence", "Breathing space", "Final ride and resolution"],
        "prompt": (
            "Create a high-energy, cinematic adventure travel film in 16:9. Open on the strongest "
            "genuine action or movement shot, then establish the journey and progressively build "
            "rhythm through roads, transit, motion, weather, changing environments and details. "
            "Use purposeful pace changes: fast passages for movement, longer holds for scale and "
            "breathing room before the payoff. Match screen direction and geography. Do not fabricate "
            "danger, weather, stunts or locations. Retain authentic ambient sound and avoid using "
            "the same hero shot repeatedly."
        ),
    },
    {
        "slug": "03_the_road_as_it_happened",
        "title": "THE ROAD AS IT HAPPENED",
        "kind": "longform",
        "duration": 300,
        "profile": "documentary",
        "preset": "natural",
        "flow": ["Observed moment", "Context and orientation", "People and movement", "Evidence and detail", "Change of scene", "Reflective centre", "Closing observation"],
        "prompt": (
            "Create an observational documentary-style travel film. Build meaning from what is "
            "actually visible and audible. Use establishing shots to orient the viewer, then "
            "intercut medium and detail shots, real human moments, movement and environmental "
            "sound. Keep spatial and temporal continuity. Prefer original intelligible speech only "
            "when the transcript and audio are reliable; otherwise let the pictures and natural "
            "sound carry the scene. Do not create narration, quotes, facts, location names or "
            "subtitles that are not supported by the source media. Keep the grade restrained."
        ),
    },
    {
        "slug": "04_quiet_horizons",
        "title": "QUIET HORIZONS",
        "kind": "longform",
        "duration": 240,
        "profile": "nature_escape",
        "preset": "warm",
        "flow": ["Atmospheric opening", "Reveal the environment", "Weather and light", "Small natural details", "Wider visual crescendo", "Stillness", "Last light and close"],
        "prompt": (
            "Create a contemplative cinematic nature and travel film. Prioritize genuine landscapes, "
            "weather, skies, water, vegetation, light, textures and quiet details where present in "
            "the footage. Shape the edit from atmosphere to discovery, then a wider visual crescendo "
            "and still ending. Use longer shots when motion and composition reward them. Avoid "
            "invented nature scenes, over-saturated colour, excessive speed ramps or fake lens effects. "
            "Preserve the natural soundscape and use restrained warmth."
        ),
    },
    {
        "slug": "05_the_moments_that_stay",
        "title": "THE MOMENTS THAT STAY",
        "kind": "longform",
        "duration": 240,
        "profile": "nostalgic_memory",
        "preset": "cinematic",
        "flow": ["A memory in progress", "Familiar details", "Shared moments", "A change in feeling", "Emotional high point", "Quiet reflection", "A final keepsake"],
        "prompt": (
            "Create an emotionally grounded memory film from the real footage. Look for authentic "
            "human moments, gestures, candid reactions, details, movement and transitions between "
            "places. Use a gentle beginning, emotional development, a meaningful high point and "
            "a reflective ending. Keep the edit warm but not sentimental or manipulative. Do not "
            "invent relationships, identities, conversations, or events. Use only source-supported "
            "speech; otherwise preserve ambient sound. Avoid repetitive beauty shots and stock-like pacing."
        ),
    },
    {
        "slug": "s01_one_moment_changes_everything",
        "title": "ONE MOMENT CHANGES EVERYTHING",
        "kind": "short",
        "duration": 35,
        "profile": "social_vertical",
        "preset": "social",
        "flow": ["Instant visual hook", "One clear idea", "Build and reveal", "Payoff", "Clean exit"],
        "prompt": (
            "Create a 9:16 short with an immediate first-second visual hook and one clear micro-story. "
            "Use only the most compelling source-supported moment, build anticipation, deliver a visual "
            "payoff and end decisively. Maintain subject visibility in the safe centre for later vertical "
            "reframing. No fake events, stock-style inserts, unsupported captions or repeated shots."
        ),
    },
    {
        "slug": "s02_road_rhythm",
        "title": "ROAD RHYTHM",
        "kind": "short",
        "duration": 35,
        "profile": "social_vertical",
        "preset": "social",
        "flow": ["Motion hook", "Movement and direction", "Rhythmic build", "Peak frame", "Hard visual finish"],
        "prompt": (
            "Create a fast, clean 9:16 travel short built around real motion, road or transit energy "
            "where those moments exist in the source. Hook immediately, use tight but legible cuts, "
            "vary shot scale, keep directional continuity, and land on the strongest genuine movement "
            "or destination-reveal shot. Do not invent stunts or locations."
        ),
    },
    {
        "slug": "s03_weather_and_wonder",
        "title": "WEATHER AND WONDER",
        "kind": "short",
        "duration": 35,
        "profile": "social_vertical",
        "preset": "social",
        "flow": ["Atmospheric hook", "Reveal", "Texture and movement", "Visual peak", "Quiet sting"],
        "prompt": (
            "Create a beautiful, punchy 9:16 atmospheric short using actual weather, clouds, rain, "
            "light, water or landscape imagery only if it is present in the source footage. Begin with "
            "the most compelling frame, reveal context, build with small details and end on the best "
            "wide or moving image. Keep highlights natural and avoid heavy saturation."
        ),
    },
    {
        "slug": "s04_human_moments",
        "title": "HUMAN MOMENTS",
        "kind": "short",
        "duration": 35,
        "profile": "social_vertical",
        "preset": "warm",
        "flow": ["Human hook", "Gesture or interaction", "Reaction", "Emotional payoff", "Clean close"],
        "prompt": (
            "Create a 9:16 short focused on real people, gestures, candid interactions or human-scale "
            "details where they are visible in the actual footage. Do not identify people or invent "
            "relationships or dialogue. Use a respectful edit, natural skin tones, clear framing and "
            "a compact emotional payoff. If no reliable human moment exists, choose the strongest "
            "detail-led sequence rather than fabricating one."
        ),
    },
    {
        "slug": "s05_the_payoff",
        "title": "THE PAYOFF",
        "kind": "short",
        "duration": 35,
        "profile": "social_vertical",
        "preset": "social",
        "flow": ["Curiosity hook", "Set up the question", "Escalation", "Reveal or payoff", "One-beat ending"],
        "prompt": (
            "Create a 9:16 short with a curiosity gap: open on an intriguing real frame, establish "
            "just enough visual context, increase anticipation, then reveal the best source-supported "
            "payoff. Keep the story understandable without explanatory narration. Use precise cuts, "
            "one visual idea, no filler, no unsupported facts and no fake subtitles."
        ),
    },
]


def pick_executable(candidates: Iterable[Path], command: str) -> str:
    for path in candidates:
        if path.is_file():
            return str(path)
    found = shutil.which(command)
    if found:
        return found
    raise FileNotFoundError(f"Could not locate {command}; checked: {', '.join(map(str, candidates))}")


def log_line(log_path: Path, message: str) -> None:
    stamp = datetime.now().astimezone().isoformat(timespec="seconds")
    line = f"[{stamp}] {message}"
    print(line, flush=True)
    log_path.parent.mkdir(parents=True, exist_ok=True)
    with log_path.open("a", encoding="utf-8") as handle:
        handle.write(line + "\n")


def sha256_file(path: Path) -> str:
    digest = hashlib.sha256()
    with path.open("rb") as handle:
        for block in iter(lambda: handle.read(4 * 1024 * 1024), b""):
            digest.update(block)
    return digest.hexdigest()


def http_request(url: str, *, method: str = "GET", payload: dict | None = None,
                 timeout: int = 30, headers: dict | None = None) -> tuple[bytes, str]:
    data = json.dumps(payload).encode("utf-8") if payload is not None else None
    request_headers = {"User-Agent": "FRAME-Studio-Production/1.0"}
    if data is not None:
        request_headers["Content-Type"] = "application/json"
    if headers:
        request_headers.update(headers)
    request = urllib.request.Request(url, data=data, method=method, headers=request_headers)
    with urllib.request.urlopen(request, timeout=timeout) as response:
        return response.read(), response.headers.get("Content-Type", "")


def http_json(url: str, *, method: str = "GET", payload: dict | None = None,
              timeout: int = 30) -> dict:
    data, _ = http_request(url, method=method, payload=payload, timeout=timeout)
    return json.loads(data.decode("utf-8"))


def download(url: str, destination: Path, timeout: int = 900) -> Path:
    destination.parent.mkdir(parents=True, exist_ok=True)
    request = urllib.request.Request(url, headers={"User-Agent": "FRAME-Studio-Production/1.0"})
    with urllib.request.urlopen(request, timeout=timeout) as response, destination.open("wb") as handle:
        shutil.copyfileobj(response, handle, length=1024 * 1024)
    return destination


def load_state() -> dict:
    if STATE_FILE.exists():
        try:
            return json.loads(STATE_FILE.read_text(encoding="utf-8"))
        except Exception:
            pass
    return {"created_at": datetime.now().astimezone().isoformat(timespec="seconds"),
            "output_root": str(OUTPUT_ROOT), "films": {}, "generation": {}, "resolve": {}}


def save_state(state: dict) -> None:
    STATE_FILE.parent.mkdir(parents=True, exist_ok=True)
    STATE_FILE.write_text(json.dumps(state, indent=2, ensure_ascii=False), encoding="utf-8")


def ensure_directories() -> None:
    for path in DIRS.values():
        path.mkdir(parents=True, exist_ok=True)


def assert_services() -> dict:
    checks = {}
    for label, url in (("AI Director", AI_DIRECTOR_BASE + "/openapi.json"),
                       ("ComfyUI", COMFY_BASE + "/system_stats"),
                       ("Ollama", OLLAMA_BASE + "/api/tags")):
        try:
            data, _ = http_request(url, timeout=8)
            checks[label] = {"online": True, "bytes": len(data)}
        except Exception as exc:
            checks[label] = {"online": False, "error": str(exc)}
    if not checks["AI Director"]["online"]:
        raise RuntimeError("AI Director is not responding at 127.0.0.1:8484. Start FRAME Studio services first.")
    if not AI_DIRECTOR_SOURCE.is_dir():
        raise FileNotFoundError(f"AI Director's 58-video source project was not found: {AI_DIRECTOR_SOURCE}")
    if not QUALITY_PIPELINE.is_file() or not QUALITY_PYTHON.is_file():
        raise FileNotFoundError("The previously installed quality_pipeline.py or its studio Python environment is missing.")
    return checks


def wait_for_ai_job_idle(log_path: Path, *, timeout_seconds: int, stall_seconds: int) -> dict:
    started = time.time()
    last_signature = None
    last_change = time.time()
    last_log = 0.0
    while True:
        status = http_json(AI_DIRECTOR_BASE + "/api/create/status", timeout=15)
        phase = status.get("phase")
        progress = status.get("progress") or {}
        signature = (status.get("status"), phase, progress.get("done"), progress.get("total"), progress.get("item"))
        if signature != last_signature:
            last_signature = signature
            last_change = time.time()
            if time.time() - last_log > 8:
                log_line(log_path, f"AI Director job: status={status.get('status')} phase={phase} progress={progress}")
                last_log = time.time()
        if status.get("status") != "running":
            return status
        if time.time() - started > timeout_seconds:
            raise TimeoutError(f"AI Director job exceeded {timeout_seconds}s; current status: {status}")
        if time.time() - last_change > stall_seconds:
            raise TimeoutError(f"AI Director progress did not change for {stall_seconds}s; current status: {status}")
        time.sleep(10)


def export_plan_files(plan_id: str, slug: str, preview_path: Path, log_path: Path) -> dict:
    result = {"plan_id": plan_id, "preview": None, "exports": {}}
    plan_url = f"{AI_DIRECTOR_BASE}/api/plans/{urllib.parse.quote(plan_id, safe='')}"
    try:
        body, _ = http_request(plan_url, timeout=30)
        plan = json.loads(body.decode("utf-8"))
        plan_file = DIRS["plans"] / f"{slug}_{plan_id}_plan.json"
        plan_file.write_bytes(body)
        result["plan_json"] = str(plan_file)
        result["plan_summary"] = {
            "clip_count": len(plan.get("clips", [])) if isinstance(plan, dict) else None,
            "story": plan.get("story") if isinstance(plan, dict) else None,
            "intent": plan.get("intent") if isinstance(plan, dict) else None,
        }
    except Exception as exc:
        log_line(log_path, f"WARNING plan JSON export failed for {slug}: {exc}")
    try:
        data, _ = http_request(f"{AI_DIRECTOR_BASE}/api/plans/{urllib.parse.quote(plan_id, safe='')}/preview.mp4", timeout=900)
        preview_path.parent.mkdir(parents=True, exist_ok=True)
        preview_path.write_bytes(data)
        result["preview"] = str(preview_path)
    except Exception as exc:
        log_line(log_path, f"WARNING preview download failed for {slug}: {exc}")
    for format_name in ("fcpxml", "otio", "edl", "srt"):
        target = DIRS["plans"] / f"{slug}_{plan_id}.{format_name}"
        try:
            data, _ = http_request(
                f"{AI_DIRECTOR_BASE}/api/plans/{urllib.parse.quote(plan_id, safe='')}/export/{format_name}",
                timeout=120,
            )
            if data:
                target.write_bytes(data)
                result["exports"][format_name] = str(target)
        except Exception as exc:
            log_line(log_path, f"INFO {format_name} export not available for {slug}: {exc}")
    return result


def resolve_profile_choice(requested: str | None, profiles: list[dict] | None,
                          default_profile: str | None) -> str | None:
    """Use an installed director profile; fall back to configured default.

    Profile names are installation-specific. The story prompt and ordered
    outline still define each film when a desired specialist profile is absent.
    """
    available = {
        str(item.get("name"))
        for item in (profiles or [])
        if isinstance(item, dict) and item.get("name")
    }
    if requested and requested in available:
        return requested
    if default_profile and default_profile in available:
        return default_profile
    return None


def create_one_plan(spec: dict, state: dict, log_path: Path,
                    *, timeout_seconds: int, stall_seconds: int) -> dict:
    prior = state["films"].get(spec["slug"], {})
    if prior.get("plan_id"):
        prior_preview = Path(prior.get("preview") or "")
        if prior_preview.is_file():
            log_line(log_path, f"RESUME: plan already exists for {spec['slug']}; reusing {prior['plan_id']}")
            return prior
        # A previous run may have saved the plan ID but stopped during download.
        # Re-fetch that same plan instead of creating a duplicate editorial plan.
        log_line(log_path, f"RESUME: re-fetching saved plan {prior['plan_id']} for {spec['slug']}")
        preview_path = DIRS["previews"] / f"{spec['slug']}_{prior['plan_id']}_preview.mp4"
        exported = export_plan_files(prior["plan_id"], spec["slug"], preview_path, log_path)
        result = {**prior, **exported}
        state["films"][spec["slug"]] = result
        save_state(state)
        if not result.get("preview"):
            raise RuntimeError(f"Could not re-fetch preview for saved plan {prior['plan_id']}")
        return result
    idle = wait_for_ai_job_idle(log_path, timeout_seconds=timeout_seconds, stall_seconds=stall_seconds)
    if idle.get("status") == "failed":
        raise RuntimeError(f"AI Director's previous job failed: {idle.get('error')}")
    if idle.get("status") == "running":
        raise RuntimeError("AI Director remains busy; cannot safely start another plan.")
    try:
        profile_data = http_json(AI_DIRECTOR_BASE + "/api/profiles", timeout=20)
        selected_profile = resolve_profile_choice(
            spec.get("profile"), profile_data.get("profiles", []) if isinstance(profile_data, dict) else [],
            profile_data.get("default") if isinstance(profile_data, dict) else None,
        )
        # If a profile catalogue is exposed but has no usable default, retain
        # the requested name: AI Director remains the authority on validation.
        if selected_profile is None:
            selected_profile = spec.get("profile")
            log_line(log_path, f"INFO profile catalogue had no usable fallback; letting AI Director validate {selected_profile!r}")
    except Exception as exc:
        # Some AI Director releases do not expose a profile-list endpoint.
        # Preserve the intended profile in the create request in that case.
        selected_profile = spec.get("profile")
        log_line(log_path, f"INFO AI Director profile catalogue not exposed; trying requested profile {selected_profile!r}: {exc}")
    if selected_profile != spec.get("profile"):
        log_line(log_path, f"PROFILE FALLBACK {spec['slug']}: requested={spec.get('profile')!r}, installed selection={selected_profile!r}; story brief and ordered beats remain film-specific")
    request = {
        "footage_path": str(AI_DIRECTOR_SOURCE),
        "prompt": spec["prompt"],
        "duration": spec["duration"],
        "captions": "none",
        "subtitles": False,
        "flow": "\n".join(spec["flow"]),
    }
    if selected_profile:
        request["profile"] = selected_profile
    log_line(log_path, f"START AI Director plan {spec['slug']} ({spec['duration']}s, profile={selected_profile or 'configured-default'})")
    response = http_json(AI_DIRECTOR_BASE + "/api/create", method="POST", payload=request, timeout=60)
    if response.get("status") not in ("running", "starting", None):
        log_line(log_path, f"AI Director create response: {response}")
    status = response
    started = time.time()
    last_signature = None
    last_change = time.time()
    while True:
        status = http_json(AI_DIRECTOR_BASE + "/api/create/status", timeout=20)
        progress = status.get("progress") or {}
        signature = (status.get("status"), status.get("phase"), progress.get("done"), progress.get("total"), progress.get("item"))
        if signature != last_signature:
            last_signature = signature
            last_change = time.time()
            log_line(log_path, f"{spec['slug']} phase={status.get('phase')} progress={progress}")
        if status.get("status") == "done" and status.get("plan_id"):
            break
        if status.get("status") == "failed":
            raise RuntimeError(f"AI Director failed for {spec['slug']}: {status.get('error')}")
        if status.get("status") != "running":
            raise RuntimeError(f"AI Director returned unexpected status for {spec['slug']}: {status}")
        if time.time() - started > timeout_seconds:
            raise TimeoutError(f"AI Director plan timed out for {spec['slug']}: {status}")
        if time.time() - last_change > stall_seconds:
            raise TimeoutError(f"AI Director made no progress for {stall_seconds}s for {spec['slug']}: {status}")
        time.sleep(10)
    plan_id = status["plan_id"]
    preview_path = DIRS["previews"] / f"{spec['slug']}_{plan_id}_preview.mp4"
    exported = export_plan_files(plan_id, spec["slug"], preview_path, log_path)
    result = {**spec, **exported, "director_profile_used": selected_profile,
              "created_at": datetime.now().astimezone().isoformat(timespec="seconds")}
    state["films"][spec["slug"]] = result
    save_state(state)
    if not result.get("preview"):
        raise RuntimeError(f"AI Director produced plan {plan_id} but preview render could not be downloaded.")
    return result


def run_quality_pass(preview: Path, spec: dict, output: Path, log_path: Path,
                     ffprobe_exe: str) -> tuple[Path, dict]:
    python = QUALITY_PYTHON
    output.mkdir(parents=True, exist_ok=True)
    source_meta = ffprobe(preview, ffprobe_exe)
    required = (1920, 1080) if spec["kind"] == "longform" else (1080, 1920)
    detail_note = "native-size preview input"
    if source_meta["width"] < required[0] or source_meta["height"] < required[1]:
        detail_note = (f"preview input is {source_meta['width']}x{source_meta['height']}; "
                       f"final is scaled to {required[0]}x{required[1]} and cannot recover absent source detail")
        log_line(log_path, f"QUALITY WARNING {preview.name}: {detail_note}")
    target = "landscape" if spec["kind"] == "longform" else "portrait"
    args = [str(python), str(QUALITY_PIPELINE), "--source", str(preview), "--output", str(output),
            "--targets", target, "--preset", spec["preset"]]
    log_line(log_path, f"QUALITY PASS {preview.name}: {target} / {spec['preset']}")
    process = subprocess.run(args, cwd=str(ENGINE), capture_output=True, text=True,
                             encoding="utf-8", errors="replace", timeout=7200)
    if process.stdout:
        for line in process.stdout.splitlines()[-30:]:
            log_line(log_path, "QUALITY " + line)
    if process.returncode != 0:
        raise RuntimeError(f"Quality pipeline failed for {preview}: {process.stderr[-2500:]}")
    masters = sorted((output / "Masters").glob("*.mp4"))
    if not masters:
        raise FileNotFoundError(f"Quality pipeline produced no MP4 in {output / 'Masters'}")
    return masters[-1], {"preview_metadata": source_meta, "source_detail_note": detail_note}


def ffprobe(path: Path, ffprobe_exe: str) -> dict:
    proc = subprocess.run([ffprobe_exe, "-v", "error", "-show_streams", "-show_format", "-of", "json", str(path)],
                          capture_output=True, text=True, timeout=90)
    if proc.returncode:
        raise RuntimeError(proc.stderr[-2000:])
    data = json.loads(proc.stdout)
    video = next((s for s in data.get("streams", []) if s.get("codec_type") == "video"), {})
    audio = next((s for s in data.get("streams", []) if s.get("codec_type") == "audio"), {})
    return {
        "duration_s": float(data.get("format", {}).get("duration", 0) or 0),
        "width": int(video.get("width") or 0), "height": int(video.get("height") or 0),
        "fps": video.get("avg_frame_rate"), "codec": video.get("codec_name"),
        "pixel_format": video.get("pix_fmt"), "has_audio": bool(audio),
        "audio_codec": audio.get("codec_name"), "sample_rate": audio.get("sample_rate"),
        "color_primaries": video.get("color_primaries"), "color_transfer": video.get("color_transfer"),
        "color_space": video.get("color_space"),
    }


def ffmpeg_escape_text(value: str) -> str:
    return value.replace("\\", "\\\\").replace(":", "\\:").replace("'", "\\'").replace("%", "\\%")


def apply_cinematic_open(master: Path, spec: dict, destination: Path,
                         ffmpeg_exe: str, ffprobe_exe: str,
                         wan_asset: Path | None = None) -> dict:
    """Add a restrained branded opener without altering the source master."""
    meta = ffprobe(master, ffprobe_exe)
    destination.parent.mkdir(parents=True, exist_ok=True)
    title = ffmpeg_escape_text(spec["title"])
    font = Path(r"C:\Windows\Fonts\georgiab.ttf")
    if not font.is_file():
        font = Path(r"C:\Windows\Fonts\arial.ttf")
    font_expr = str(font).replace("\\", "/").replace(":", r"\:")
    width, height = meta["width"], meta["height"]
    try:
        n, d = (float(x) for x in str(meta.get("fps", "30/1")).split("/"))
        fps = max(24, min(60, round(n / d))) if d else 30
    except Exception:
        fps = 30

    if spec["kind"] == "longform" and CGI_IDENT.is_file():
        cgi_duration = 2.4
        use_wan = bool(wan_asset and wan_asset.is_file())
        wan_duration = 1.65 if use_wan else 0.0
        expected_size = (1920, 1080)
        if (width, height) != expected_size:
            raise RuntimeError(f"Longform opener requires 1920x1080 input, got {width}x{height}")
        draw_title = (
            f"drawtext=fontfile='{font_expr}':text='{title}':fontcolor=white:fontsize=54:"
            "x=(w-text_w)/2:y=h*0.77:box=1:boxcolor=0x071018@0.32:boxborderw=20:"
            "shadowcolor=black@0.75:shadowx=2:shadowy=2:enable='between(t,0.18,2.25)'"
        )
        video_parts = []
        inputs = [ffmpeg_exe, "-y", "-hide_banner", "-loglevel", "error"]
        if use_wan:
            disclosure = (
                f"drawtext=fontfile='{font_expr}':text='AI-GENERATED MOTION GRAPHICS':"
                "fontcolor=white@0.88:fontsize=20:x=(w-text_w)/2:y=h*0.88:"
                "shadowcolor=black@0.8:shadowx=1:shadowy=1"
            )
            video_parts.append(
                f"[0:v]trim=duration={wan_duration},setpts=PTS-STARTPTS,"
                f"scale={width}:{height}:force_original_aspect_ratio=increase,crop={width}:{height},"
                f"fps={fps},setsar=1,{disclosure}[ai];"
            )
            inputs += ["-i", str(wan_asset)]
            cgi_input = 1
            main_input = 2
        else:
            cgi_input = 0
            main_input = 1
        video_parts.append(
            f"[{cgi_input}:v]trim=start=0.5:duration={cgi_duration},setpts=PTS-STARTPTS,"
            f"scale={width}:{height}:force_original_aspect_ratio=increase,crop={width}:{height},"
            f"fps={fps},setsar=1,{draw_title}[ident];"
            f"[{main_input}:v]scale={width}:{height}:flags=lanczos,fps={fps},setsar=1[main];"
        )
        concat_inputs = "[ai][ident][main]" if use_wan else "[ident][main]"
        concat_count = 3 if use_wan else 2
        video_parts.append(f"{concat_inputs}concat=n={concat_count}:v=1:a=0[v]")
        inputs += ["-i", str(CGI_IDENT), "-i", str(master)]
        graph = "".join(video_parts)
        command = inputs
        if meta["has_audio"]:
            # Silence under the generated graphic, followed by the CGI sting,
            # then source programme audio. No AI-generated score replaces the source.
            audio_parts = []
            audio_labels = []
            if use_wan:
                audio_parts.append(f"anullsrc=r=48000:cl=stereo:d={wan_duration}[wan_silence]")
                audio_labels.append("[wan_silence]")
            cgi_audio_label = "cgi_audio"
            audio_parts.append(
                f"[{cgi_input}:a]atrim=start=0.5:duration={cgi_duration},asetpts=PTS-STARTPTS,"
                "aresample=48000,aformat=sample_fmts=fltp:sample_rates=48000:channel_layouts=stereo,"
                "afade=t=in:st=0:d=0.15,afade=t=out:st=2.1:d=0.3[cgi_audio]"
            )
            audio_labels.append("[cgi_audio]")
            audio_parts.append(
                f"[{main_input}:a]asetpts=PTS-STARTPTS,aresample=48000,"
                "aformat=sample_fmts=fltp:sample_rates=48000:channel_layouts=stereo,"
                "afade=t=in:st=0:d=0.8[main_audio]"
            )
            audio_labels.append("[main_audio]")
            audio_parts.append(f"{''.join(audio_labels)}concat=n={len(audio_labels)}:v=0:a=1[a]")
            graph += ";" + ";".join(audio_parts)
            command += ["-filter_complex", graph, "-map", "[v]", "-map", "[a]",
                        "-c:a", "aac", "-b:a", "256k", "-ar", "48000"]
        else:
            command += ["-filter_complex", graph, "-map", "[v]", "-an"]
        command += ["-c:v", "libx264", "-preset", "slow", "-crf", "16", "-pix_fmt", "yuv420p",
                    "-r", str(fps), "-fps_mode", "cfr", "-color_primaries", "bt709",
                    "-color_trc", "bt709", "-colorspace", "bt709", "-movflags", "+faststart", str(destination)]
        subprocess.run(command, check=True, timeout=1800, capture_output=True)
    else:
        fontsize = 48 if height > width else 54
        ypos = "h*0.1" if height > width else "h*0.76"
        draw = (
            f"drawtext=fontfile='{font_expr}':text='{title}':fontcolor=white:fontsize={fontsize}:"
            f"x=(w-text_w)/2:y={ypos}:box=1:boxcolor=0x071018@0.38:boxborderw=18:"
            "shadowcolor=black@0.75:shadowx=2:shadowy=2:enable='between(t,0.15,2.1)'"
        )
        command = [ffmpeg_exe, "-y", "-hide_banner", "-loglevel", "error", "-i", str(master),
                   "-vf", draw, "-map", "0:v:0", "-map", "0:a?", "-c:v", "libx264", "-preset", "slow",
                   "-crf", "16", "-pix_fmt", "yuv420p", "-r", str(fps), "-fps_mode", "cfr",
                   "-c:a", "copy", "-color_primaries", "bt709", "-color_trc", "bt709", "-colorspace", "bt709",
                   "-movflags", "+faststart", str(destination)]
        subprocess.run(command, check=True, timeout=1800, capture_output=True)

    final_meta = ffprobe(destination, ffprobe_exe)
    expected = (1920, 1080) if spec["kind"] == "longform" else (1080, 1920)
    if (final_meta["width"], final_meta["height"]) != expected:
        raise RuntimeError(f"Wrong final aspect/resolution for {destination}: {final_meta}")
    return {"file": str(destination), "metadata": final_meta, "bytes": destination.stat().st_size,
            "sha256": sha256_file(destination), "source_master": str(master),
            "source_master_metadata": meta}


def full_decode(path: Path, ffmpeg_exe: str) -> None:
    subprocess.run([ffmpeg_exe, "-hide_banner", "-v", "error", "-i", str(path), "-f", "null", "-"],
                   check=True, timeout=2400, capture_output=True)


def technical_signal_qc(path: Path, ffmpeg_exe: str) -> dict:
    """Decode while measuring black intervals, silence intervals and audio peak.

    These are diagnostics only: a deliberate fade or a quiet scene is not an
    automatic failure. A human reviews the reported intervals in context.
    """
    command = [ffmpeg_exe, "-hide_banner", "-nostats", "-i", str(path),
               "-vf", "blackdetect=d=1.0:pix_th=0.08", "-af",
               "silencedetect=noise=-50dB:d=1.0,volumedetect", "-f", "null", "-"]
    result = subprocess.run(command, capture_output=True, text=True, encoding="utf-8",
                            errors="replace", timeout=2400)
    if result.returncode != 0:
        raise RuntimeError(f"Signal QC failed for {path.name}: {result.stderr[-1800:]}")
    lines = result.stderr.splitlines()
    return {
        "black_intervals": [line.strip() for line in lines if "black_start:" in line],
        "silence_intervals": [line.strip() for line in lines if "silence_start:" in line],
        "volume_measurements": [line.strip() for line in lines if "max_volume:" in line or "mean_volume:" in line],
        "interpretation": "Review intervals in context; black/silence may be intentional and are not automatically treated as defects.",
    }


def run_wan_generation(log_path: Path) -> Path | None:
    wan_files = {"diffusion": WAN_MODEL, "vae": WAN_VAE, "text_encoder": WAN_TEXT}
    incomplete = {name: (path.stat().st_size if path.is_file() else 0, expected)
                  for name, path in wan_files.items()
                  for expected in (WAN_EXPECTED_BYTES[name],)
                  if not path.is_file() or path.stat().st_size < expected * 0.995}
    if incomplete:
        log_line(log_path, f"WAN SKIPPED: model files missing/incomplete (actual, expected bytes): {incomplete}")
        return None
    try:
        queue = http_json(COMFY_BASE + "/queue", timeout=10)
        if queue.get("queue_running") or queue.get("queue_pending"):
            log_line(log_path, "WAN SKIPPED: ComfyUI queue is already occupied; do not contend for VRAM")
            return None
        obj = http_json(COMFY_BASE + "/object_info", timeout=30)
        required_nodes = ("UNETLoader", "CLIPLoader", "VAELoader", "ModelSamplingSD3", "Wan22ImageToVideoLatent",
                          "LoadImage", "CLIPTextEncode", "KSampler", "VAEDecode", "CreateVideo", "SaveVideo")
        missing = [name for name in required_nodes if name not in obj]
        if missing:
            raise RuntimeError(f"ComfyUI missing Wan nodes: {missing}")
        positive = (
            "abstract cinematic motion-graphics background, fine luminous particles moving through "
            "soft atmospheric mist, elegant volumetric beams, subtle rain-like shimmer, slow smooth "
            "camera push, deep midnight blue and restrained teal with warm gold accents, premium "
            "film title sequence, tasteful and minimal, no people, no recognizable places, no text, "
            "no logos, coherent motion, clean image"
        )
        negative = "text, watermark, logo, people, faces, buildings, recognizable landmarks, flicker, jitter, distortion, low quality, blur, oversharpening"
        if not CGI_IDENT.is_file():
            raise FileNotFoundError(f"Wan 2.2 needs the Blender CGI still as an image-to-video starting frame: {CGI_IDENT}")
        ffmpeg_exe = pick_executable(FFMPEG_CANDIDATES, "ffmpeg")
        start_frame = DIRS["wan"] / "Wan22_Start_Frame.png"
        subprocess.run([ffmpeg_exe, "-y", "-hide_banner", "-loglevel", "error", "-ss", "1.2",
                        "-i", str(CGI_IDENT), "-frames:v", "1", "-vf", "scale=640:352:flags=lanczos",
                        str(start_frame)], check=True, timeout=120, capture_output=True)
        comfy_input = COMFY_ROOT / "input"
        comfy_input.mkdir(parents=True, exist_ok=True)
        comfy_start_frame = comfy_input / "FRAME_STUDIO_WAN_START.png"
        shutil.copy2(start_frame, comfy_start_frame)
        workflow = {
            "1": {"class_type": "UNETLoader", "inputs": {"unet_name": WAN_MODEL.name, "weight_dtype": "default"}},
            "2": {"class_type": "CLIPLoader", "inputs": {"clip_name": WAN_TEXT.name, "type": "wan", "device": "default"}},
            "3": {"class_type": "VAELoader", "inputs": {"vae_name": WAN_VAE.name}},
            "4": {"class_type": "ModelSamplingSD3", "inputs": {"model": ["1", 0], "shift": 8}},
            "5": {"class_type": "CLIPTextEncode", "inputs": {"text": positive, "clip": ["2", 0]}},
            "6": {"class_type": "CLIPTextEncode", "inputs": {"text": negative, "clip": ["2", 0]}},
            "12": {"class_type": "LoadImage", "inputs": {"image": comfy_start_frame.name}},
            # TI2V is image-conditioned: the CGI key frame is the explicit
            # start_image input, matching the official Comfy-Org 5B workflow.
            "7": {"class_type": "Wan22ImageToVideoLatent", "inputs": {
                "vae": ["3", 0], "start_image": ["12", 0],
                "width": 640, "height": 352, "length": 33, "batch_size": 1}},
            "8": {"class_type": "KSampler", "inputs": {
                "model": ["4", 0], "seed": int(time.time()) & 0xFFFFFFFF,
                "steps": 20, "cfg": 5.0, "sampler_name": "uni_pc", "scheduler": "simple",
                "positive": ["5", 0], "negative": ["6", 0], "latent_image": ["7", 0], "denoise": 1.0}},
            "9": {"class_type": "VAEDecode", "inputs": {"samples": ["8", 0], "vae": ["3", 0]}},
            "10": {"class_type": "CreateVideo", "inputs": {
                "images": ["9", 0], "fps": 16}},
            "11": {"class_type": "SaveVideo", "inputs": {
                "video": ["10", 0], "filename_prefix": "FRAME_STUDIO/AI_Generated/Abstract_Title_Atmosphere",
                "format": "mp4", "codec": "h264"}},
        }
        # Refuse to submit a workflow if a node's live ComfyUI schema does not
        # expose every required input; this catches node-version drift early.
        for node_id, node in workflow.items():
            node_schema = obj[node["class_type"]].get("input", {})
            required = node_schema.get("required", {})
            supplied = node.get("inputs", {})
            missing_inputs = [key for key in required if key not in supplied]
            if missing_inputs:
                raise RuntimeError(f"Wan node {node['class_type']} is missing required inputs: {missing_inputs}")
            optional = node_schema.get("optional", {})
            for key in supplied:
                if key not in required and key not in optional:
                    raise RuntimeError(f"Wan node {node['class_type']} input is not in live schema: {key}")
        workflow_path = DIRS["wan"] / "Wan22_TI2V_5B_Abstract_Title_Workflow.json"
        workflow_path.write_text(json.dumps(workflow, indent=2), encoding="utf-8")
        response = http_json(COMFY_BASE + "/prompt", method="POST", payload={"prompt": workflow, "client_id": "FRAME_STUDIO_10_FILMS"}, timeout=60)
        prompt_id = response.get("prompt_id")
        if not prompt_id:
            raise RuntimeError(f"ComfyUI did not return a prompt_id: {response}")
        log_line(log_path, f"WAN submitted: prompt_id={prompt_id}")
        started = time.time()
        while time.time() - started < 7200:
            history = http_json(COMFY_BASE + f"/history/{urllib.parse.quote(prompt_id)}", timeout=20)
            record = history.get(prompt_id) if isinstance(history, dict) else None
            if record and record.get("outputs"):
                outputs = record["outputs"]
                for output in outputs.values():
                    for key in ("videos", "gifs", "images"):
                        for asset in output.get(key, []) or []:
                            filename = asset.get("filename")
                            subfolder = asset.get("subfolder", "")
                            kind = asset.get("type", "output")
                            if filename and kind == "output":
                                src = COMFY_OUTPUT / subfolder / filename
                                if src.is_file():
                                    ext = src.suffix or ".mp4"
                                    dest = DIRS["wan"] / ("Wan22_Abstract_Title_Atmosphere" + ext)
                                    shutil.copy2(src, dest)
                                    log_line(log_path, f"WAN PASS: {dest}")
                                    return dest
                raise RuntimeError(f"Wan workflow completed but no video output was reported: {outputs}")
            time.sleep(5)
        raise TimeoutError("Wan 2.2 generation timed out after 2 hours")
    except Exception as exc:
        log_line(log_path, f"WAN FAILED/UNAVAILABLE: {exc}")
        return None


def ensure_sdxl_checkpoint(log_path: Path, *, wait_seconds: int = 14_400) -> bool:
    """Wait for an existing SDXL range-download or resume it with curl.

    The user's workstation had a partial SDXL file already in place. Never
    start a second download while curl is writing the same path; wait for that
    process, otherwise use HTTP range resume and validate the official SHA-256.
    """
    if SDXL_MODEL.is_file() and SDXL_MODEL.stat().st_size >= SDXL_MIN_BYTES:
        actual = sha256_file(SDXL_MODEL)
        if actual.lower() == SDXL_EXPECTED_SHA256:
            log_line(log_path, f"SDXL checkpoint validated: {SDXL_MODEL.stat().st_size:,} bytes / SHA-256 PASS")
            return True
        log_line(log_path, f"SDXL checkpoint reached minimum size but SHA-256 mismatched: {actual}; refusing to load")
        return False
    free = shutil.disk_usage(ROOT).free
    if free < 2_000_000_000:
        log_line(log_path, f"SDXL resume skipped: only {free:,} free bytes; keep at least 2 GB for the remaining download and checkpoints")
        return False
    url = "https://huggingface.co/stabilityai/stable-diffusion-xl-base-1.0/resolve/main/sd_xl_base_1.0.safetensors"
    powershell = (
        "$p=Get-CimInstance Win32_Process | Where-Object { $_.Name -eq 'curl.exe' -and "
        "$_.CommandLine -like '*sd_xl_base_1.0.safetensors*' }; "
        "@($p | Select-Object -ExpandProperty ProcessId) | ConvertTo-Json -Compress"
    )
    try:
        probe = subprocess.run(["powershell.exe", "-NoProfile", "-Command", powershell],
                               capture_output=True, text=True, timeout=20)
        active_ids = json.loads(probe.stdout) if probe.stdout.strip() else []
        if isinstance(active_ids, int):
            active_ids = [active_ids]
    except Exception:
        active_ids = []
    if active_ids:
        log_line(log_path, f"SDXL download already active in curl process(es) {active_ids}; waiting rather than opening the same checkpoint for a second writer")
        started = time.time()
        while time.time() - started < wait_seconds:
            time.sleep(20)
            try:
                check = subprocess.run(["powershell.exe", "-NoProfile", "-Command", powershell],
                                       capture_output=True, text=True, timeout=20)
                current_ids = json.loads(check.stdout) if check.stdout.strip() else []
                if isinstance(current_ids, int):
                    current_ids = [current_ids]
                if not current_ids:
                    break
            except Exception:
                # If process state is unavailable, do not launch a competing writer.
                log_line(log_path, "SDXL wait could not inspect the active download process; refusing a duplicate download")
                return False
        else:
            log_line(log_path, f"SDXL download remained active after {wait_seconds}s; poster generation deferred")
            return False
    current = SDXL_MODEL.stat().st_size if SDXL_MODEL.is_file() else 0
    log_line(log_path, f"SDXL checkpoint incomplete ({current:,} bytes); resuming official Hugging Face file with HTTP Range")
    SDXL_MODEL.parent.mkdir(parents=True, exist_ok=True)
    try:
        result = subprocess.run([
            "curl.exe", "--fail", "--location", "--retry", "5", "--retry-delay", "5",
            "--continue-at", "-", "--output", str(SDXL_MODEL), url,
        ], capture_output=True, text=True, encoding="utf-8", errors="replace", timeout=wait_seconds)
        if result.returncode != 0:
            log_line(log_path, f"SDXL range resume failed (exit {result.returncode}): {result.stderr[-1800:]}")
            return False
    except Exception as exc:
        log_line(log_path, f"SDXL range resume failed: {exc}")
        return False
    if not SDXL_MODEL.is_file() or SDXL_MODEL.stat().st_size < SDXL_MIN_BYTES:
        log_line(log_path, f"SDXL download incomplete after resume: {SDXL_MODEL.stat().st_size if SDXL_MODEL.is_file() else 0:,} bytes")
        return False
    actual = sha256_file(SDXL_MODEL)
    if actual.lower() != SDXL_EXPECTED_SHA256:
        log_line(log_path, f"SDXL download SHA-256 mismatch: {actual}; refusing to load checkpoint")
        return False
    log_line(log_path, f"SDXL resume PASS: {SDXL_MODEL.stat().st_size:,} bytes / SHA-256 PASS")
    return True


def run_sdxl_posters(log_path: Path, titles: list[str]) -> list[str]:
    posters = []
    try:
        if not SDXL_MODEL.is_file() or SDXL_MODEL.stat().st_size < SDXL_MIN_BYTES:
            log_line(log_path, f"SDXL SKIPPED: checkpoint is absent/incomplete ({SDXL_MODEL.stat().st_size if SDXL_MODEL.is_file() else 0:,} bytes; requires at least {SDXL_MIN_BYTES:,}); no partial model will be loaded")
            return posters
        actual_hash = sha256_file(SDXL_MODEL)
        if actual_hash.lower() != SDXL_EXPECTED_SHA256:
            log_line(log_path, f"SDXL SKIPPED: checkpoint SHA-256 mismatch ({actual_hash}); expected official SHA-256 {SDXL_EXPECTED_SHA256}")
            return posters
        queue = http_json(COMFY_BASE + "/queue", timeout=10)
        if queue.get("queue_running") or queue.get("queue_pending"):
            log_line(log_path, "SDXL SKIPPED: ComfyUI queue is occupied; preserving one-GPU-job-at-a-time policy")
            return posters
        try:
            http_request(COMFY_BASE + "/free", method="POST", payload={"unload_models": True, "free_memory": True}, timeout=30)
        except Exception:
            pass
        obj = http_json(COMFY_BASE + "/object_info", timeout=30)
        required = ("CheckpointLoaderSimple", "CLIPTextEncode", "EmptyLatentImage", "KSampler", "VAEDecode", "SaveImage")
        missing = [name for name in required if name not in obj]
        if missing:
            raise RuntimeError(f"ComfyUI missing SDXL nodes: {missing}")
        for index, title in enumerate(titles, start=1):
            positive = (
                f"premium cinematic travel documentary poster key art for a film titled {title}, "
                "beautiful atmospheric composition, realistic light, film photography, "
                "subtle texture, deliberate negative space for later typography, no text, no logos, "
                "no recognizable people or landmarks, grounded and editorial"
            )
            negative = "text, watermark, logo, distorted anatomy, oversaturated colors, plastic texture, blurry, low resolution"
            seed = int(time.time()) + index * 1009
            workflow = {
                "4": {"class_type": "CheckpointLoaderSimple", "inputs": {"ckpt_name": SDXL_MODEL.name}},
                "5": {"class_type": "CLIPTextEncode", "inputs": {"text": positive, "clip": ["4", 1]}},
                "6": {"class_type": "CLIPTextEncode", "inputs": {"text": negative, "clip": ["4", 1]}},
                "7": {"class_type": "EmptyLatentImage", "inputs": {"width": 768, "height": 1024, "batch_size": 1}},
                "3": {"class_type": "KSampler", "inputs": {
                    "seed": seed, "steps": 20, "cfg": 5.0, "sampler_name": "dpmpp_2m",
                    "scheduler": "karras", "denoise": 1.0, "model": ["4", 0],
                    "positive": ["5", 0], "negative": ["6", 0], "latent_image": ["7", 0]}},
                "8": {"class_type": "VAEDecode", "inputs": {"samples": ["3", 0], "vae": ["4", 2]}},
                "9": {"class_type": "SaveImage", "inputs": {"filename_prefix": f"FRAME_STUDIO/Posters/{index:02d}_{re.sub(r'[^a-z0-9]+','_',title.lower()).strip('_')}", "images": ["8", 0]}},
            }
            wf_path = DIRS["posters"] / f"SDXL_Poster_{index:02d}.json"
            wf_path.write_text(json.dumps(workflow, indent=2), encoding="utf-8")
            response = http_json(COMFY_BASE + "/prompt", method="POST", payload={"prompt": workflow, "client_id": "FRAME_STUDIO_POSTERS"}, timeout=60)
            prompt_id = response.get("prompt_id")
            if not prompt_id:
                raise RuntimeError(f"SDXL submission did not return prompt_id: {response}")
            started = time.time()
            saved = False
            while time.time() - started < 1800:
                history = http_json(COMFY_BASE + f"/history/{urllib.parse.quote(prompt_id)}", timeout=20)
                record = history.get(prompt_id) if isinstance(history, dict) else None
                if record and record.get("outputs"):
                    for output in record["outputs"].values():
                        for image_info in output.get("images", []) or []:
                            filename = image_info.get("filename")
                            subfolder = image_info.get("subfolder", "")
                            if filename:
                                src = COMFY_OUTPUT / subfolder / filename
                                if src.is_file():
                                    dest = DIRS["posters"] / f"{index:02d}_{re.sub(r'[^a-z0-9]+','_',title.lower()).strip('_')}{src.suffix}"
                                    shutil.copy2(src, dest)
                                    posters.append(str(dest))
                                    saved = True
                                    break
                        if saved:
                            break
                    if not saved:
                        raise RuntimeError(f"SDXL finished but output image not found for {title}")
                    break
                time.sleep(3)
            if not saved:
                raise TimeoutError(f"SDXL poster timed out for {title}")
            log_line(log_path, f"SDXL poster PASS: {title}")
            try:
                http_request(COMFY_BASE + "/free", method="POST", payload={"unload_models": True, "free_memory": True}, timeout=20)
            except Exception:
                pass
    except Exception as exc:
        log_line(log_path, f"SDXL FAILED/UNAVAILABLE: {exc}")
    finally:
        try:
            http_request(COMFY_BASE + "/free", method="POST", payload={"unload_models": True, "free_memory": True}, timeout=20)
        except Exception:
            pass
    return posters


async def mcp_resolve_import(final_groups: dict[str, list[Path]], log_path: Path,
                             report: dict, state: dict) -> None:
    if not RESOLVE_MCP_PYTHON.is_file() or not RESOLVE_MCP_SERVER.is_file():
        log_line(log_path, "RESOLVE MCP SKIPPED: installed Resolve MCP venv/server not found")
        report["resolve"] = {"status": "skipped", "reason": "Resolve MCP not installed"}
        return
    from mcp import ClientSession, StdioServerParameters
    from mcp.client.stdio import stdio_client

    env = dict(os.environ)
    env.update({
        "RESOLVE_SCRIPT_API": str(RESOLVE_SCRIPT_API),
        "RESOLVE_SCRIPT_LIB": str(RESOLVE_SCRIPT_LIB),
        "PYTHONPATH": str(RESOLVE_SCRIPT_MODULES),
    })
    params = StdioServerParameters(
        command=str(RESOLVE_MCP_PYTHON), args=[str(RESOLVE_MCP_SERVER)], cwd=str(RESOLVE_MCP_ROOT), env=env
    )
    groups = [("longforms", "FRAME STUDIO — FIVE FEATURE FILMS", 1920, 1080, 24),
              ("shorts", "FRAME STUDIO — FIVE VERTICAL SHORTS", 1080, 1920, 30)]
    resolve_results = {"version": None, "projects": [], "warnings": []}

    def parse_tool_result(result) -> Any:
        content = []
        for item in getattr(result, "content", []) or []:
            if getattr(item, "type", None) == "text":
                value = item.text
                try:
                    content.append(json.loads(value))
                except Exception:
                    content.append(value)
        if len(content) == 1:
            return content[0]
        return content

    async with stdio_client(params) as (read, write):
        async with ClientSession(read, write) as session:
            init = await session.initialize()
            tools = await session.list_tools()
            tool_names = {tool.name for tool in tools.tools}
            if not {"resolve_control", "project_manager", "media_pool", "timeline"}.issubset(tool_names):
                raise RuntimeError(f"Resolve MCP missing required compound tools: {tool_names}")

            async def call(tool: str, action: str | None = None, params_dict: dict | None = None) -> Any:
                args = {"action": action} if action else {}
                if params_dict:
                    args["params"] = params_dict
                result = await session.call_tool(tool, args)
                parsed = parse_tool_result(result)
                if getattr(result, "isError", False):
                    raise RuntimeError(f"MCP {tool}.{action}: {parsed}")
                # Operation envelopes distinguish blocked/failed from success.
                inspect = parsed if isinstance(parsed, dict) else {}
                operation = inspect.get("_operation") if isinstance(inspect, dict) else None
                if operation and operation.get("status") in ("blocked", "failed"):
                    raise RuntimeError(f"MCP {tool}.{action} was {operation.get('status')}: {inspect}")
                if inspect.get("error"):
                    raise RuntimeError(f"MCP {tool}.{action}: {inspect['error']}")
                return parsed

            version = await call("resolve_control", "get_version", {})
            resolve_results["version"] = version
            log_line(log_path, f"Resolve MCP connected: {version}")

            try:
                # Import the AI Director FCPXML decision lists into a separate
                # source-edit project. This keeps the original media editable in
                # Resolve instead of handing off only flattened masters. FCPXML is
                # known to be partially supported by Resolve's interchange layer,
                # so every import is followed by an offline-media check and retained
                # as an explicit, reviewable handoff rather than silently trusted.
                source_edit_name = f"_mcp_FRAME_STUDIO_SOURCE_EDITS_{STAMP}"
                existing_payload = await call("project_manager", "list", {})
                existing_names = existing_payload.get("projects", []) if isinstance(existing_payload, dict) else []
                saved_source = (state.get("resolve") or {}).get("source_edits")
                if saved_source and saved_source.get("name") in existing_names:
                    source_project_record = saved_source
                    resolve_results["projects"].append(source_project_record)
                    log_line(log_path, f"RESOLVE source-edit project already integrated: {source_edit_name}")
                else:
                    suffix = 2
                    candidate = source_edit_name
                    while candidate in existing_names:
                        candidate = f"{source_edit_name}_R{suffix}"
                        suffix += 1
                    source_edit_name = candidate
                    await call("project_manager", "safe_project_create", {"name": source_edit_name})
                    settings = {"timelineResolutionWidth": "1920", "timelineResolutionHeight": "1080",
                                "timelineFrameRate": "24"}
                    setting_result = await call("project_manager", "safe_set_project_settings",
                                                {"settings": settings, "restore": False, "dry_run": False})
                    if isinstance(setting_result, dict) and setting_result.get("success") is False:
                        raise RuntimeError(f"Resolve rejected source-edit project settings: {setting_result}")
                    video_exts = {".mp4", ".mov", ".m4v", ".mkv", ".avi", ".webm", ".mts", ".m2ts", ".wmv"}
                    original_sources = sorted(p for p in AI_DIRECTOR_SOURCE.rglob("*")
                                              if p.is_file() and p.suffix.lower() in video_exts)
                    if not original_sources:
                        raise FileNotFoundError(f"No original video files found under {AI_DIRECTOR_SOURCE}")
                    source_dry = await call("media_pool", "safe_import_media",
                                            {"paths": [str(p) for p in original_sources], "dry_run": True})
                    if isinstance(source_dry, dict) and (source_dry.get("error") or
                            (source_dry.get("_operation") or {}).get("status") in ("blocked", "failed")):
                        raise RuntimeError(f"Resolve original-media import preflight blocked: {source_dry}")
                    source_import = await call("media_pool", "safe_import_media",
                                               {"paths": [str(p) for p in original_sources], "dry_run": False})
                    source_clips = source_import.get("clips", []) if isinstance(source_import, dict) else []
                    source_results = []
                    for spec in FILMS:
                        record = state.get("films", {}).get(spec["slug"], {})
                        interchange = record.get("exports", {}).get("fcpxml")
                        if not interchange:
                            source_results.append({"slug": spec["slug"], "status": "skipped", "reason": "FCPXML export unavailable"})
                            continue
                        interchange_path = Path(interchange)
                        if not interchange_path.is_file():
                            source_results.append({"slug": spec["slug"], "status": "skipped", "reason": f"FCPXML not found: {interchange_path}"})
                            continue
                        timeline_name = ("SRC_" + spec["slug"])[:72]
                        params_import = {"path": str(interchange_path), "timeline_name": timeline_name,
                                         "import_source_clips": False, "require_temp_path": False}
                        try:
                            preflight = await call("timeline", "import_timeline_checked", {**params_import, "dry_run": True})
                            if isinstance(preflight, dict) and (preflight.get("error") or preflight.get("success") is False):
                                raise RuntimeError(f"FCPXML preflight did not pass: {preflight}")
                            imported_timeline = await call("timeline", "import_timeline_checked", {**params_import, "dry_run": False})
                            if isinstance(imported_timeline, dict) and imported_timeline.get("success") is False:
                                raise RuntimeError(f"FCPXML import did not pass: {imported_timeline}")
                            missing_media = None
                            try:
                                missing_media = await call("timeline", "detect_missing_media", {"sanitized": True})
                            except Exception as probe_exc:
                                resolve_results["warnings"].append(f"Could not run missing-media probe after {timeline_name}: {probe_exc}")
                            source_results.append({"slug": spec["slug"], "status": "imported_review_required",
                                                   "timeline_name": timeline_name, "file": str(interchange_path),
                                                   "result": imported_timeline, "missing_media_probe": missing_media})
                        except Exception as exc:
                            source_results.append({"slug": spec["slug"], "status": "failed", "reason": str(exc),
                                                   "file": str(interchange_path)})
                            resolve_results["warnings"].append(f"Source FCPXML import failed for {spec['slug']}: {exc}")
                    await call("project_manager", "save", {})
                    source_project_record = {"name": source_edit_name, "group": "source_edits",
                                             "resolution": "1920x1080", "fps": 24,
                                             "original_video_count": len(original_sources),
                                             "media_pool_import_count": len(source_clips),
                                             "timelines": source_results,
                                             "interchange_limitations": [
                                                 "FCPXML round-trip support is partial; inspect source-media relinks and timeline structure before editing.",
                                                 "The short-form AI Director plans are imported as landscape source-edit decision lists; the final portrait masters are delivered in the separate vertical project."
                                             ]}
                    state.setdefault("resolve", {})["source_edits"] = source_project_record
                    save_state(state)
                    resolve_results["projects"].append(source_project_record)
                    log_line(log_path, f"RESOLVE source-edit project created: {source_edit_name}; {len(source_clips)} source clips imported")

            except Exception as source_exc:
                resolve_results["warnings"].append(f"Source-edit project import failed; continuing with final master projects: {source_exc}")
                log_line(log_path, f"RESOLVE SOURCE-EDIT WARNING: {source_exc}")
            for group_key, project_title, width, height, fps in groups:
                paths = final_groups.get(group_key, [])
                if not paths:
                    resolve_results["warnings"].append(f"No files for group {group_key}")
                    continue
                safe_name = f"_mcp_FRAME_STUDIO_{group_key.upper()}_{STAMP}"
                existing = await call("project_manager", "list", {})
                existing_names = existing.get("projects", []) if isinstance(existing, dict) else []
                saved_group = (state.get("resolve") or {}).get("final_master_projects", {}).get(group_key)
                if saved_group and saved_group.get("name") in existing_names:
                    resolve_results["projects"].append(saved_group)
                    log_line(log_path, f"RESUME: Resolve master project already saved: {saved_group['name']}")
                    continue
                suffix = 2
                candidate = safe_name
                while candidate in existing_names:
                    candidate = f"{safe_name}_R{suffix}"
                    suffix += 1
                safe_name = candidate
                await call("project_manager", "safe_project_create", {"name": safe_name})
                # Set both dimensions and frame rate before creating any timeline.
                settings = {"timelineResolutionWidth": str(width),
                            "timelineResolutionHeight": str(height),
                            "timelineFrameRate": str(fps)}
                setting_result = await call("project_manager", "safe_set_project_settings",
                                            {"settings": settings, "restore": False, "dry_run": False})
                if isinstance(setting_result, dict) and setting_result.get("success") is False:
                    raise RuntimeError(f"Resolve rejected project settings for {safe_name}: {setting_result}")
                # A dry-run is not enough: import only after explicit supported preflight.
                dry = await call("media_pool", "safe_import_media", {"paths": [str(p) for p in paths], "dry_run": True})
                dry_status = (dry.get("_operation") or {}).get("status") if isinstance(dry, dict) else None
                if dry_status in ("blocked", "failed") or (isinstance(dry, dict) and dry.get("error")):
                    raise RuntimeError(f"Resolve import preflight blocked for {safe_name}: {dry}")
                imported = await call("media_pool", "safe_import_media", {"paths": [str(p) for p in paths], "dry_run": False})
                imported_clips = imported.get("clips", []) if isinstance(imported, dict) else []
                clip_ids = {c.get("name"): c.get("id") for c in imported_clips if isinstance(c, dict) and c.get("id")}
                if len(clip_ids) < len(paths):
                    resolve_results["warnings"].append(f"Resolve imported {len(clip_ids)} of {len(paths)} masters into {safe_name}")
                timelines = []
                for path in paths:
                    clip_id = clip_ids.get(path.name)
                    if not clip_id:
                        # Read-only pool probe fallback: resolve by clip name.
                        pool = await call("media_pool", "probe_media_pool", {"depth": 3})
                        def walk(obj):
                            if isinstance(obj, dict):
                                if obj.get("name") == path.name and (obj.get("clip_id") or obj.get("id") or obj.get("unique_id")):
                                    return obj.get("clip_id") or obj.get("id") or obj.get("unique_id")
                                for value in obj.values():
                                    found = walk(value)
                                    if found: return found
                            elif isinstance(obj, list):
                                for value in obj:
                                    found = walk(value)
                                    if found: return found
                            return None
                        clip_id = walk(pool)
                    if not clip_id:
                        resolve_results["warnings"].append(f"No Media Pool ID found for {path.name}")
                        continue
                    timeline_name = path.stem[:70]
                    await call("media_pool", "create_timeline", {"name": timeline_name})
                    # Each timeline contains one final, QC'd master clip with embedded grade/graphics/audio.
                    append = await call("media_pool", "append_to_timeline", {"clip_ids": [clip_id]})
                    try:
                        structure = await call("timeline", "probe_timeline_structure", {})
                    except Exception as probe_exc:
                        structure = {"readback_error": str(probe_exc)}
                        resolve_results["warnings"].append(f"Timeline structure readback unavailable for {timeline_name}: {probe_exc}")
                    timelines.append({"name": timeline_name, "source": str(path),
                                      "append": append, "structure_probe": structure})
                await call("project_manager", "save", {})
                project_record = {"name": safe_name, "group": group_key, "resolution": f"{width}x{height}",
                                  "fps": fps, "media_count": len(clip_ids), "timelines": timelines}
                resolve_results["projects"].append(project_record)
                state.setdefault("resolve", {}).setdefault("final_master_projects", {})[group_key] = project_record
                save_state(state)
                log_line(log_path, f"RESOLVE project integrated: {safe_name} with {len(timelines)} timelines")
    report["resolve"] = resolve_results


def make_contact_sheet(paths: list[Path], destination: Path, ffmpeg_exe: str, ffprobe_exe: str) -> None:
    try:
        from PIL import Image, ImageDraw, ImageFont
    except Exception:
        return
    destination.parent.mkdir(parents=True, exist_ok=True)
    try:
        font = ImageFont.truetype(r"C:\Windows\Fonts\arial.ttf", 18)
    except Exception:
        font = ImageFont.load_default()
    tiles = []
    cache = destination.parent / "_contact_cache"
    cache.mkdir(parents=True, exist_ok=True)
    for path in paths:
        try:
            meta = ffprobe(path, ffprobe_exe)
            at = max(0.25, meta["duration_s"] * 0.48)
            frame = cache / (path.stem + ".jpg")
            subprocess.run([ffmpeg_exe, "-y", "-hide_banner", "-loglevel", "error", "-ss", f"{at:.3f}",
                            "-i", str(path), "-frames:v", "1", "-vf",
                            "scale=640:360:force_original_aspect_ratio=decrease,pad=640:360:(ow-iw)/2:(oh-ih)/2",
                            "-q:v", "3", str(frame)], check=True, timeout=120)
            with Image.open(frame) as im:
                tiles.append((im.convert("RGB").copy(), path.name))
        except Exception:
            continue
    if not tiles:
        return
    columns = 2
    rows = (len(tiles) + columns - 1) // columns
    sheet = Image.new("RGB", (columns * 640, rows * 400), (10, 15, 23))
    draw = ImageDraw.Draw(sheet)
    for index, (image, label) in enumerate(tiles):
        x, y = (index % columns) * 640, (index // columns) * 400
        sheet.paste(image, (x, y))
        draw.rectangle((x, y + 360, x + 640, y + 400), fill=(8, 12, 20))
        draw.text((x + 12, y + 368), label, font=font, fill=(235, 237, 239))
    sheet.save(destination, quality=92)


def run_comfy_assets(log_path: Path, state: dict) -> None:
    if not state.get("generation", {}).get("wan_video"):
        wan = run_wan_generation(log_path)
        state.setdefault("generation", {})["wan_video"] = str(wan) if wan else None
        save_state(state)
    existing_posters = state.get("generation", {}).get("sdxl_posters") or []
    if len([p for p in existing_posters if Path(p).is_file()]) < len([f for f in FILMS if f["kind"] == "longform"]):
        if ensure_sdxl_checkpoint(log_path):
            posters = run_sdxl_posters(log_path, [f["title"] for f in FILMS if f["kind"] == "longform"])
        else:
            posters = []
        state.setdefault("generation", {})["sdxl_posters"] = posters
        save_state(state)


def verify_outputs(final_groups: dict[str, list[Path]], ffmpeg_exe: str, ffprobe_exe: str, log_path: Path) -> list[dict]:
    rows = []
    for group, paths in final_groups.items():
        for path in paths:
            expected = (1920, 1080) if group == "longforms" else (1080, 1920)
            info = ffprobe(path, ffprobe_exe)
            if (info["width"], info["height"]) != expected:
                raise RuntimeError(f"Wrong aspect for {path}: {info}")
            full_decode(path, ffmpeg_exe)
            signal_qc = technical_signal_qc(path, ffmpeg_exe)
            row = {"group": group, "file": str(path), "metadata": info,
                   "signal_qc": signal_qc, "bytes": path.stat().st_size,
                   "sha256": sha256_file(path), "full_decode_pass": True}
            rows.append(row)
            log_line(log_path, f"QC PASS {path.name} {info['width']}x{info['height']} {info['fps']} {info['duration_s']:.1f}s")
    return rows


def main() -> int:
    parser = argparse.ArgumentParser(description="Build five long-form films and five vertical shorts using the local FRAME Studio stack.")
    parser.add_argument("--skip-comfy", action="store_true", help="Skip Wan and SDXL generation tests/posters")
    parser.add_argument("--skip-resolve", action="store_true", help="Skip Resolve project/timeline integration")
    parser.add_argument("--timeout-minutes", type=int, default=180, help="Maximum time for one local AI Director plan job")
    parser.add_argument("--stall-minutes", type=int, default=45, help="Fail a job after this long with no progress changes")
    parser.add_argument("--resume", action="store_true", help="Reuse the most recent production folder/state")
    parser.add_argument("--output-root", type=Path, help="Explicit output folder; required with --resume if multiple runs exist")
    args = parser.parse_args()

    if args.resume:
        configure_output_root(find_resume_root(args.output_root))
    elif args.output_root:
        configure_output_root(args.output_root)
        if STATE_FILE.exists():
            raise FileExistsError(f"Output state already exists at {STATE_FILE}; pass --resume to continue")
    ensure_directories()
    log_path = DIRS["logs"] / "production_run.log"
    ffmpeg_exe = pick_executable(FFMPEG_CANDIDATES, "ffmpeg")
    ffprobe_exe = pick_executable(FFPROBE_CANDIDATES, "ffprobe")
    state = load_state() if args.resume else {"created_at": datetime.now().astimezone().isoformat(timespec="seconds"),
                                             "output_root": str(OUTPUT_ROOT), "films": {}, "generation": {}, "resolve": {}}
    save_state(state)
    report = {"created_at": datetime.now().astimezone().isoformat(timespec="seconds"),
              "output_root": str(OUTPUT_ROOT), "source_root": str(AI_DIRECTOR_SOURCE),
              "source_originals_modified": False, "resolve": {}, "generation": {}, "masters": [],
              "limitations": [
                  "The AI Director uses the existing local scene analysis; it does not fabricate missing footage.",
                  "The first automated renders are based on AI Director preview assemblies. If a preview is below native source resolution, the quality pass scales/finishes it but does not reconstruct true camera detail; inspect preview and source resolutions before declaring a broadcast/UHD master.",
                  "The five shorts are reframed to 9:16 after AI Director preview rendering; no unsupported captions are added.",
                  "Wan output is a labelled abstract title-sequence asset, not a claim that generated scenes are real camera footage.",
                  "SDXL outputs are labelled poster/key-art concepts and are not inserted as documentary footage.",
                  "Resolve integration creates a separate source-edit project and imports AI Director FCPXML decision lists, plus separate longform and vertical master projects. FCPXML linking is partially supported by the MCP kernel and each import requires offline-media/structure review.",
                  "No speculative Fusion nodes are applied automatically: Resolve 19.1.3.7 Fusion graphs need a live per-build probe and rendered-frame verification before effects are allowed into final masters. The CGI/VFX openers are rendered with Blender/FFmpeg, not falsely labelled as Fusion comps.",
                  "A human playback review on a calibrated display and headphones remains required before public distribution."
              ]}
    try:
        checks = assert_services()
        report["service_checks"] = checks
        log_line(log_path, f"Services: {checks}")
        timeout_seconds = max(15, args.timeout_minutes) * 60
        stall_seconds = max(5, args.stall_minutes) * 60

        # FAST DELIVERY MODE: when optional ComfyUI art is skipped, finish each
        # film immediately after its own AI Director preview is ready. This puts
        # the first MP4 on disk without waiting for all ten plans to be created.
        # The standard path below is preserved when Wan/SDXL generation is enabled.
        final_groups: dict[str, list[Path]] = {"longforms": [], "shorts": []}
        if args.skip_comfy:
            for spec in FILMS:
                create_one_plan(spec, state, log_path,
                                timeout_seconds=timeout_seconds, stall_seconds=stall_seconds)
                record = state["films"][spec["slug"]]
                prior_final = (record.get("final_master") or {}).get("file")
                if prior_final and Path(prior_final).is_file():
                    try:
                        prior_meta = ffprobe(Path(prior_final), ffprobe_exe)
                        expected = (1920, 1080) if spec["kind"] == "longform" else (1080, 1920)
                        if (prior_meta["width"], prior_meta["height"]) == expected:
                            full_decode(Path(prior_final), ffmpeg_exe)
                            final_groups["longforms" if spec["kind"] == "longform" else "shorts"].append(Path(prior_final))
                            log_line(log_path, f"RESUME: reusing final master {Path(prior_final).name}")
                            continue
                    except Exception as exc:
                        log_line(log_path, f"RESUME: prior final master failed QC and will be rebuilt: {exc}")
                preview = Path(record["preview"])
                quality_out = DIRS["quality"] / spec["slug"]
                quality_master, preview_quality = run_quality_pass(preview, spec, quality_out, log_path, ffprobe_exe)
                target_dir = DIRS["longforms"] if spec["kind"] == "longform" else DIRS["shorts"]
                final_path = target_dir / f"{spec['slug']}_FINAL.mp4"
                if final_path.exists():
                    final_path = target_dir / f"{spec['slug']}_FINAL_{STAMP}.mp4"
                result = apply_cinematic_open(quality_master, spec, final_path, ffmpeg_exe, ffprobe_exe,
                                              wan_asset=None)
                result["preview_quality"] = preview_quality
                record["quality_master"] = str(quality_master)
                record["final_master"] = result
                final_groups["longforms" if spec["kind"] == "longform" else "shorts"].append(final_path)
                state["films"][spec["slug"]] = record
                save_state(state)
                log_line(log_path, f"FAST DELIVERY: completed {final_path}")
        else:
            # Standard quality-art path: create all edit plans, generate optional
            # Wan/SDXL assets, then master with the generated title atmosphere.
            for spec in FILMS:
                create_one_plan(spec, state, log_path,
                                timeout_seconds=timeout_seconds, stall_seconds=stall_seconds)
            run_comfy_assets(log_path, state)
            report["generation"] = state.get("generation", {})
            for spec in FILMS:
                record = state["films"][spec["slug"]]
                prior_final = (record.get("final_master") or {}).get("file")
                if prior_final and Path(prior_final).is_file():
                    try:
                        prior_meta = ffprobe(Path(prior_final), ffprobe_exe)
                        expected = (1920, 1080) if spec["kind"] == "longform" else (1080, 1920)
                        if (prior_meta["width"], prior_meta["height"]) == expected:
                            full_decode(Path(prior_final), ffmpeg_exe)
                            final_groups["longforms" if spec["kind"] == "longform" else "shorts"].append(Path(prior_final))
                            log_line(log_path, f"RESUME: reusing final master {Path(prior_final).name}")
                            continue
                    except Exception as exc:
                        log_line(log_path, f"RESUME: prior final master failed QC and will be rebuilt: {exc}")
                preview = Path(record["preview"])
                quality_out = DIRS["quality"] / spec["slug"]
                quality_master, preview_quality = run_quality_pass(preview, spec, quality_out, log_path, ffprobe_exe)
                target_dir = DIRS["longforms"] if spec["kind"] == "longform" else DIRS["shorts"]
                final_path = target_dir / f"{spec['slug']}_FINAL.mp4"
                if final_path.exists():
                    final_path = target_dir / f"{spec['slug']}_FINAL_{STAMP}.mp4"
                wan_value = state.get("generation", {}).get("wan_video")
                wan_asset = Path(wan_value) if wan_value else None
                result = apply_cinematic_open(quality_master, spec, final_path, ffmpeg_exe, ffprobe_exe,
                                              wan_asset=wan_asset if spec["kind"] == "longform" else None)
                result["preview_quality"] = preview_quality
                record["quality_master"] = str(quality_master)
                record["final_master"] = result
                final_groups["longforms" if spec["kind"] == "longform" else "shorts"].append(final_path)
                state["films"][spec["slug"]] = record
                save_state(state)

        report["generation"] = state.get("generation", {})

        qc_rows = verify_outputs(final_groups, ffmpeg_exe, ffprobe_exe, log_path)
        report["masters"] = qc_rows
        make_contact_sheet(final_groups["longforms"] + final_groups["shorts"],
                           DIRS["reports"] / "FINAL_MASTERS_CONTACT_SHEET.jpg", ffmpeg_exe, ffprobe_exe)

        # Resolve gets two new, isolated projects. No existing V3/user project is touched.
        if not args.skip_resolve:
            asyncio.run(mcp_resolve_import(final_groups, log_path, report, state))
        else:
            report["resolve"] = {"status": "skipped by user flag"}

        report["film_count"] = len(final_groups["longforms"])
        report["short_count"] = len(final_groups["shorts"])
        report["qc_pass_count"] = len(qc_rows)
        report["ai_director_plans"] = [
            {"slug": s["slug"], "plan_id": state["films"][s["slug"]].get("plan_id"),
             "plan_json": state["films"][s["slug"]].get("plan_json"),
             "interchange": state["films"][s["slug"]].get("exports"),
             "preview": state["films"][s["slug"]].get("preview"),
             "final_master": state["films"][s["slug"]].get("final_master")}
            for s in FILMS if s["slug"] in state.get("films", {})
        ]
        REPORT_FILE.write_text(json.dumps(report, indent=2, ensure_ascii=False), encoding="utf-8")
        save_state(state)

        package = OUTPUT_ROOT / "FRAME_STUDIO_FIVE_FILMS_FIVE_SHORTS.zip"
        with zipfile.ZipFile(package, "w", zipfile.ZIP_STORED, allowZip64=True) as archive:
            for base in (DIRS["longforms"], DIRS["shorts"], DIRS["plans"], DIRS["posters"], DIRS["wan"], DIRS["reports"]):
                if base.exists():
                    for path in base.rglob("*"):
                        if path.is_file():
                            archive.write(path, path.relative_to(OUTPUT_ROOT))
            for path in (STATE_FILE, REPORT_FILE):
                if path.is_file():
                    archive.write(path, path.relative_to(OUTPUT_ROOT))
        report["package"] = {"file": str(package), "bytes": package.stat().st_size, "sha256": sha256_file(package)}
        REPORT_FILE.write_text(json.dumps(report, indent=2, ensure_ascii=False), encoding="utf-8")
        log_line(log_path, f"COMPLETE: {report['film_count']} feature films, {report['short_count']} vertical shorts, {report['qc_pass_count']} QC passes")
        print(json.dumps({"output_root": str(OUTPUT_ROOT), "longforms": [str(p) for p in final_groups["longforms"]],
                          "shorts": [str(p) for p in final_groups["shorts"]], "report": str(REPORT_FILE),
                          "package": str(package)}, indent=2), flush=True)
        return 0
    except Exception as exc:
        report["error"] = str(exc)
        report["traceback"] = traceback.format_exc()
        REPORT_FILE.write_text(json.dumps(report, indent=2, ensure_ascii=False), encoding="utf-8")
        log_line(log_path, f"STOPPED (resume-safe): {exc}")
        traceback.print_exc()
        return 2


if __name__ == "__main__":
    raise SystemExit(main())
