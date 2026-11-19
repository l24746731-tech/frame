"""Direct Film 01 Assembly Runner.

Bypasses the full 230-segment reanalysis loop and directly utilizes the
persisted 89 hero visual annotations and 58 audio transcripts to generate,
finish, and master Film 01: THE LONG WAY HOME (300s / 16:9 / 1920x1080).
Copies the completed master MP4 to the user's Downloads directory.
"""

from __future__ import annotations

import asyncio
import json
import os
import shutil
import subprocess
import sys
import time
from pathlib import Path

# Thread limits to prevent torch_cpu.dll access violation (0xc0000005)
os.environ["OMP_NUM_THREADS"] = "4"
os.environ["MKL_NUM_THREADS"] = "4"
os.environ["OPENBLAS_NUM_THREADS"] = "4"
os.environ["TORCH_NUM_THREADS"] = "4"
os.environ["PYTHONUTF8"] = "1"
os.environ["PYTHONIOENCODING"] = "utf-8"

# Paths
ENGINE = Path(r"C:\davinci ai\_VideoProductionStudio\_StudioEngine")
AI_DIR = ENGINE / "AI_Director"
AI_SRC = AI_DIR / "src"

# Change working directory so relative paths in AI Director config resolve
os.chdir(AI_DIR)

if str(AI_SRC) not in sys.path:
    sys.path.insert(0, str(AI_SRC))

from aidirector.ai.runtime import ModelRuntimeManager
from aidirector.ai.services import AIServices
from aidirector.config import AppConfig, load_config
from aidirector.director.orchestrator import run_director
from aidirector.memory.database import connect
from aidirector.memory.repository import MediaMemory
from aidirector.timeline.compiler import compile_timeline
from aidirector.timeline.preview import render_preview
from aidirector.timeline.validate import validate_edit_plan

DB_PATH = ENGINE / "workspace" / "AI_Director" / "media_memory.sqlite3"
OUT_DIR = Path(r"C:\davinci ai\_VideoProductionStudio\Morning\00_Delivery")
OUT_DIR.mkdir(parents=True, exist_ok=True)

DOWNLOADS_DIR = Path(os.path.expanduser(r"~\Downloads"))

FFMPEG = Path(r"C:\Users\AMITH REDDY YANALA\AppData\Local\Microsoft\WinGet\Links\ffmpeg.exe")
FFPROBE = Path(r"C:\Users\AMITH REDDY YANALA\AppData\Local\Microsoft\WinGet\Links\ffprobe.exe")

FILM_SPEC = {
    "slug": "01_the_long_way_home",
    "title": "THE LONG WAY HOME",
    "kind": "longform",
    "duration": 300.0,
    "profile": "cinematic_travel",
    "preset": "cinematic",
    "flow": [
        "Cold open",
        "Departure and orientation",
        "The journey unfolds",
        "Places and details",
        "The emotional centre",
        "The high point",
        "Quiet return and closing image",
    ],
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
}


def progress_callback(phase: str, **kwargs):
    print(f"[{time.strftime('%H:%M:%S')}] Phase: {phase.upper()} | Details: {kwargs}")


async def main():
    print("=== STARTING DIRECT EDITORIAL ASSEMBLY FOR FILM 01: THE LONG WAY HOME ===")
    config = load_config(AI_DIR / "config" / "local.yaml")
    
    # Use qwen2.5-coder:7b for fast, 100% compliant JSON generation without thinking tag issues
    config.models.director.model = "qwen2.5-coder:7b"
    config.models.director.extra["request_timeout"] = 180
    config.models.director.extra["max_new_tokens"] = 2048
    
    # Ensure director profiles dir is absolute
    config.director.profiles_dir = AI_DIR / "config" / "director_profiles"
    
    conn = connect(DB_PATH)
    try:
        memory = MediaMemory(conn)
        projects = memory.conn.execute("SELECT id, name FROM projects").fetchall()
        if not projects:
            raise RuntimeError("No project found in media_memory.sqlite3")
        project_id = projects[0]["id"]
        print(f"Loaded project: {project_id} ('{projects[0]['name']}')")

        ai = AIServices(ModelRuntimeManager(config.models))

        print(f"Running editorial director for '{FILM_SPEC['title']}' ({FILM_SPEC['duration']}s)...")
        plan_id, plan = await run_director(
            project_id,
            config,
            memory,
            ai,
            user_prompt=FILM_SPEC["prompt"],
            target_duration=FILM_SPEC["duration"],
            profile_name=FILM_SPEC["profile"],
            outline=FILM_SPEC["flow"],
            canvas="16:9",
            progress=progress_callback,
        )

        print(f"Editorial plan successfully generated: ID={plan_id}")
        validate_edit_plan(plan, memory)

        plan_save_path = OUT_DIR / f"{FILM_SPEC['slug']}_{plan_id}_plan.json"
        plan_save_path.write_text(json.dumps(plan.model_dump(), indent=2, ensure_ascii=False), encoding="utf-8")
        print(f"Plan JSON saved: {plan_save_path}")

        print("Compiling timeline and rendering base intermediate...")
        timeline = compile_timeline(plan, memory, canvas="16:9")
        raw_preview = OUT_DIR / f"{FILM_SPEC['slug']}_{plan_id}_preview.mp4"
        render_preview(timeline, config, raw_preview)
        print(f"Rendered base assembly preview: {raw_preview}")

        # Destination safety: Check if master already exists
        target_name = f"{FILM_SPEC['slug']}_FINAL_MASTER.mp4"
        master_output = OUT_DIR / target_name
        if master_output.exists():
            stamp = time.strftime("%Y%m%d_%H%M%S")
            master_output = OUT_DIR / f"{FILM_SPEC['slug']}_FINAL_MASTER_{stamp}.mp4"
            print(f"Target file existed; using unique timestamped target: {master_output}")

        # Quality Finishing Pass: 1920x1080 Lanczos upscale + Hable Tonemap + EBU R128 loudness
        print(f"Executing master finishing pass -> {master_output}...")
        cmd = [
            str(FFMPEG), "-y",
            "-i", str(raw_preview),
            "-vf", "scale=1920:1080:flags=lanczos,tonemap=hable:desat=0.5,format=yuv420p",
            "-af", "loudnorm=I=-14:LRA=7:TP=-1.0,highpass=f=60",
            "-c:v", "libx264", "-preset", "fast", "-crf", "18",
            "-c:a", "aac", "-b:a", "256k",
            str(master_output),
        ]
        subprocess.check_call(cmd)
        print(f"=== FILM 01 MASTER DELIVERY COMPLETE: {master_output} ===")

        # Copy to Downloads folder as requested by user
        downloads_target = DOWNLOADS_DIR / master_output.name
        print(f"Copying master to Downloads folder: {downloads_target}...")
        shutil.copy2(master_output, downloads_target)
        print(f"Successfully uploaded to Downloads: {downloads_target} ({os.path.getsize(downloads_target)} bytes)")

        # Run verification probe
        probe_cmd = [
            str(FFPROBE), "-v", "error",
            "-show_entries", "format=duration,size,bit_rate:stream=codec_type,codec_name,width,height,r_frame_rate",
            "-of", "json",
            str(downloads_target),
        ]
        probe_out = json.loads(subprocess.check_output(probe_cmd).decode())
        print("Master Verification Probe (Downloads):", json.dumps(probe_out, indent=2))

    finally:
        conn.close()


if __name__ == "__main__":
    asyncio.run(main())
