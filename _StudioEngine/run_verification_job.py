"""FRAME Studio Autonomous Verification Job: KAZIRANGA DAWN EXPEDITION.

Runs a complete, real end-to-end production job from a new creative brief:
1. Formulates Production Bible and Shot Beats via Creative Planner.
2. Generates Visuals across all 3 visual production methods:
   - Blender 3D procedural scenes (NVIDIA OptiX background rendering)
   - ComfyUI SDXL photorealistic stills (with content-addressed caching)
   - AI Video generation / dynamic camera motion
3. Audio generation: neural voiceover narration and acoustic soundtrack compilation.
4. AI Editing Director: compiles timeline, rhythm, pacing curve, and color intent.
5. DaVinci Resolve interchange: generates FCPXML 1.8 and CMX 3600 EDL.
6. FFmpeg Master Assembly: masters audio/video to 1080p H.264 MP4 at 24fps.
7. Automated QC Worker: verifies duration, 1920x1080, EBU R128 loudness, black frames, decodability.
8. Writes verification_test_result.json.
"""

import asyncio
import json
import logging
import os
import sys
import time
from pathlib import Path

# Enforce thread limits on AMD Ryzen 9 8940HX
os.environ["OMP_NUM_THREADS"] = "4"
os.environ["MKL_NUM_THREADS"] = "4"
os.environ["OPENBLAS_NUM_THREADS"] = "4"
os.environ["TORCH_NUM_THREADS"] = "4"
os.environ["PYTHONUTF8"] = "1"
os.environ["PYTHONIOENCODING"] = "utf-8"

ENGINE = Path(r"C:\davinci ai\_VideoProductionStudio\_StudioEngine")
AI_DIR = ENGINE / "AI_Director"
AI_SRC = AI_DIR / "src"

os.chdir(AI_DIR)
if str(AI_SRC) not in sys.path:
    sys.path.insert(0, str(AI_SRC))

logging.basicConfig(level=logging.INFO, format="[%(asctime)s] %(levelname)s [%(name)s]: %(message)s")
log = logging.getLogger("verification_job")

from aidirector.memory.database import connect
from aidirector.studio.db import init_studio_db
from aidirector.studio.supervisor import ProductionSupervisor


def progress_tracker(phase: str, message: str = ""):
    print(f"\n>>> [PHASE: {phase.upper()}] {message}", flush=True)


async def main():
    print("=" * 80)
    print("FRAME STUDIO — VERIFICATION PRODUCTION TEST: KAZIRANGA DAWN EXPEDITION")
    print("Hardware: AMD Ryzen 9 8940HX | NVIDIA RTX 5070 Laptop GPU (8 GB VRAM)")
    print("=" * 80, flush=True)

    db_path = ENGINE / "workspace" / "AI_Director" / "media_memory.sqlite3"
    conn = connect(db_path)
    init_studio_db(conn)

    workspace_dir = ENGINE / "workspace" / "AI_Director"
    supervisor = ProductionSupervisor(conn, workspace_dir)

    project_name = "KAZIRANGA DAWN EXPEDITION"
    brief = (
        "A wild cinematic expedition across the misty floodplains of the Brahmaputra at dawn. "
        "Featuring 3D topographic expedition titles, high-resolution wildlife savanna landscapes, "
        "flowing river morning mist, naturalistic acoustic strings, and thoughtful narration."
    )

    t_start = time.time()
    try:
        result = await supervisor.execute_autonomous_production(
            project_name=project_name,
            brief=brief,
            target_duration=32.0,
            genre="cinematic_travel",
            progress_cb=progress_tracker,
        )

        total_elapsed = time.time() - t_start
        print("\n" + "=" * 80)
        print("VERIFICATION PRODUCTION COMPLETED SUCCESSFULLY!")
        print(f"Total Execution Time: {total_elapsed:.1f} seconds")
        print(f"Project ID: {result['project_id']}")
        print(f"Master Video: {result['master_video_path']}")
        print(f"Animatic Preview: {result['animatic_path']}")
        print(f"FCPXML Interchange: {result['fcpxml_path']}")
        print(f"EDL Interchange: {result['edl_path']}")
        print("=" * 80, flush=True)

        qc = result["qc_report"]
        print("\nAUTOMATED QUALITY CONTROL REPORT:")
        print(f"  - Passed: {qc['passed']}")
        print(f"  - Duration: {qc['duration']:.2f}s (Target: 30-45s)")
        print(f"  - Resolution: {qc['width']}x{qc['height']}")
        print(f"  - FPS: {qc['fps']}")
        print(f"  - Codec: Video={qc['video_codec']} / Audio={qc['audio_codec']}")
        print(f"  - Loudness: {qc['lufs']:.1f} LUFS (EBU R128 Conformance)")
        print(f"  - True Peak: {qc['peak_db']:.1f} dBFS")
        print(f"  - Black Transitions: {qc['black_frame_count']}")
        print("  - Specific Checks:")
        for k, v in qc.get("checks", {}).items():
            print(f"      * {k}: {v}")

        # Save result JSON summary for documentation
        report_save_path = Path(r"C:\davinci ai\_VideoProductionStudio\Morning\12_Reports\verification_test_result.json")
        report_save_path.parent.mkdir(parents=True, exist_ok=True)
        report_save_path.write_text(json.dumps(result, indent=2, ensure_ascii=False), encoding="utf-8")
        print(f"\nSaved structured verification result: {report_save_path}", flush=True)

    except Exception as e:
        log.exception("Verification production job failed: %s", e)
        sys.exit(1)


if __name__ == "__main__":
    asyncio.run(main())
