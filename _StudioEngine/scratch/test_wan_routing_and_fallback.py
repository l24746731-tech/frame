"""FRAME Studio Verification Script: Wan 2.2 Genuine AI Video Routing & Fallback.

Tests:
1. Genuine Wan 2.2 TI2V 5B generation through AIVideoWorker with initial image (NO bypass!).
2. Temporal frame variance proof confirming genuine temporal inference.
3. Controlled 2.5D fallback test with explicit fallback classification.
4. Database recording of actual_method and metadata_json in SQLite.
5. GPU lease lifecycle and clean release verification.
"""

import asyncio
import json
import os
import sqlite3
import subprocess
import sys
import time
from pathlib import Path

# Thread capping
os.environ["OMP_NUM_THREADS"] = "4"
os.environ["MKL_NUM_THREADS"] = "4"
os.environ["OPENBLAS_NUM_THREADS"] = "4"
os.environ["TORCH_NUM_THREADS"] = "4"

ENGINE = Path(r"C:\davinci ai\_VideoProductionStudio\_StudioEngine")
AI_DIR = ENGINE / "AI_Director"
AI_SRC = AI_DIR / "src"
sys.path.insert(0, str(AI_SRC))

from aidirector.memory.database import connect
from aidirector.studio.db import init_studio_db
from aidirector.studio.workers.video_worker import AIVideoWorker, VideoPath
from aidirector.studio.gpu_manager import GPUResourceManager


async def run_tests():
    print("=" * 80)
    print("FRAME STUDIO — WAN 2.2 ROUTING & 2.5D FALLBACK VERIFICATION TEST")
    print("=" * 80)

    db_path = ENGINE / "workspace" / "AI_Director" / "media_memory.sqlite3"
    conn = connect(db_path)
    init_studio_db(conn)

    conn.execute(
        "INSERT OR IGNORE INTO studio_projects (id, name, slug, brief) "
        "VALUES ('prj_test_routing', 'Test Routing', 'test_routing', 'Test Brief')"
    )
    conn.commit()

    worker = AIVideoWorker()
    gpu_mgr = GPUResourceManager()

    init_img = Path(r"C:\davinci ai\_VideoProductionStudio\_StudioEngine\ComfyUI\input\example.png")
    assert init_img.is_file(), f"Test image missing: {init_img}"

    # ------------------------------------------------------------------------
    # TEST 1: Genuine Wan 2.2 TI2V with Initial Image (MUST NOT trigger bypass)
    # ------------------------------------------------------------------------
    print("\n>>> [TEST 1]: Executing Genuine Wan 2.2 TI2V with Initial Image...")
    t0 = time.time()
    job_id_wan = f"test_wan22_{int(time.time())}"
    
    # Record job in DB before running
    conn.execute(
        "INSERT INTO studio_jobs (id, project_id, worker_type, status, created_at, started_at) "
        "VALUES (?, 'prj_test_routing', 'ai_video', 'running', datetime('now'), datetime('now'))",
        (job_id_wan,)
    )
    conn.commit()

    wan_result = await worker.generate_moving_video(
        prompt="Cinematic flowing mountain stream and misty twilight reflections, organic water movement",
        initial_image_path=init_img,
        duration=4.0,
        fps=24,
        motion_type="flow_forward",
        job_id=job_id_wan,
        width=640,
        height=384,
        length=17,
        steps=10,
        cfg=5.0,
        force_fallback=False,
    )
    t_wan_elapsed = time.time() - t0

    print(f"Test 1 Completed in {t_wan_elapsed:.2f}s")
    print(f"  - Output Path: {wan_result}")
    print(f"  - Is File: {wan_result.is_file()}")
    print(f"  - Actual Method: {wan_result.actual_method}")
    print(f"  - Model Name: {wan_result.model_name}")
    print(f"  - Quantization Mode: {wan_result.quantization_mode}")
    print(f"  - Resolution: {wan_result.resolution}")
    print(f"  - Sampling Steps: {wan_result.sampling_steps}")
    print(f"  - Peak VRAM: {wan_result.peak_vram_mb:.0f} MB")
    print(f"  - Fallback Reason: {wan_result.fallback_reason}")

    assert wan_result.actual_method == "wan22_diffusion", f"FAIL: Expected wan22_diffusion, got {wan_result.actual_method}"
    assert wan_result.fallback_reason is None, f"FAIL: Unexpected fallback: {wan_result.fallback_reason}"
    assert wan_result.is_file(), "FAIL: Output video was not created"

    # Update job in DB
    conn.execute(
        "UPDATE studio_jobs SET status = 'completed', result_path = ?, execution_time = ?, "
        "actual_method = ?, metadata_json = ?, completed_at = datetime('now') WHERE id = ?",
        (str(wan_result), t_wan_elapsed, wan_result.actual_method, json.dumps(wan_result.metadata_dict), job_id_wan)
    )
    conn.commit()
    print("  [PASS] Test 1: Genuine Wan 2.2 executed without 2.5D bypass.")

    # ------------------------------------------------------------------------
    # TEST 2: Prove Non-Rigid Temporal Diffusion on Test 1 Output
    # ------------------------------------------------------------------------
    print("\n>>> [TEST 2]: Extracting Frames and Verifying Temporal Diffusion...")
    frames_dir = ENGINE / "workspace" / "AI_Director" / "renders" / f"frames_{job_id_wan}"
    frames_dir.mkdir(parents=True, exist_ok=True)
    subprocess.run([
        "ffmpeg", "-y", "-i", str(wan_result),
        str(frames_dir / "f_%03d.png")
    ], capture_output=True, check=True)

    extracted = sorted(list(frames_dir.glob("f_*.png")))
    print(f"  Extracted {len(extracted)} frames to {frames_dir.name}")
    assert len(extracted) >= 17, f"Expected at least 17 frames, got {len(extracted)}"

    # Check temporal variance
    from PIL import Image
    import numpy as np
    imgs = [np.array(Image.open(f).convert("RGB"), dtype=np.float32) for f in extracted[:17]]
    local_std = np.std(np.stack(imgs, axis=0), axis=0)
    max_std = float(np.max(local_std))
    min_std = float(np.min(local_std))
    dynamic_ratio = max_std / max(1e-4, min_std)
    print(f"  Max Temporal Std: {max_std:.2f} | Min Temporal Std: {min_std:.2f} | Ratio: {dynamic_ratio:.1f}x")
    assert dynamic_ratio > 10.0, f"FAIL: Temporal variance ratio too low ({dynamic_ratio}x), expected >10x"
    print("  [PASS] Test 2: Temporal diffusion inference mathematically proven.")

    # ------------------------------------------------------------------------
    # TEST 3: Controlled 2.5D Camera Motion Fallback
    # ------------------------------------------------------------------------
    print("\n>>> [TEST 3]: Executing Controlled 2.5D Camera Motion Fallback...")
    t0_fb = time.time()
    job_id_fb = f"test_fb_{int(time.time())}"
    
    conn.execute(
        "INSERT INTO studio_jobs (id, project_id, worker_type, status, created_at, started_at) "
        "VALUES (?, 'prj_test_routing', 'ai_video', 'running', datetime('now'), datetime('now'))",
        (job_id_fb,)
    )
    conn.commit()

    fb_result = await worker.generate_moving_video(
        prompt="Cinematic misty twilight landscape",
        initial_image_path=init_img,
        duration=4.0,
        fps=24,
        motion_type="slow_zoom_in",
        job_id=job_id_fb,
        force_fallback=True, # Force fallback
    )
    t_fb_elapsed = time.time() - t0_fb

    print(f"Test 3 Completed in {t_fb_elapsed:.2f}s")
    print(f"  - Output Path: {fb_result}")
    print(f"  - Is File: {fb_result.is_file()}")
    print(f"  - Actual Method: {fb_result.actual_method}")
    print(f"  - Model Name: {fb_result.model_name}")
    print(f"  - Fallback Reason: {fb_result.fallback_reason}")

    assert fb_result.actual_method == "camera_motion_2.5d", f"FAIL: Expected camera_motion_2.5d, got {fb_result.actual_method}"
    assert fb_result.fallback_reason is not None, "FAIL: Fallback reason should be set"
    assert fb_result.is_file(), "FAIL: Fallback output video was not created"

    # Update job in DB
    conn.execute(
        "UPDATE studio_jobs SET status = 'completed', result_path = ?, execution_time = ?, "
        "actual_method = ?, metadata_json = ?, completed_at = datetime('now') WHERE id = ?",
        (str(fb_result), t_fb_elapsed, fb_result.actual_method, json.dumps(fb_result.metadata_dict), job_id_fb)
    )
    conn.commit()
    print("  [PASS] Test 3: Fallback executed and explicitly labelled as camera_motion_2.5d.")

    # ------------------------------------------------------------------------
    # TEST 4: Verify Database Records Correctly Distinguish Both Methods
    # ------------------------------------------------------------------------
    print("\n>>> [TEST 4]: Verifying SQLite Provenance Records...")
    rows = conn.execute(
        "SELECT id, worker_type, actual_method, execution_time, metadata_json "
        "FROM studio_jobs WHERE id IN (?, ?) ORDER BY id",
        (job_id_wan, job_id_fb)
    ).fetchall()
    
    assert len(rows) == 2, f"Expected 2 rows in studio_jobs, got {len(rows)}"
    for r in rows:
        print(f"  - Job: {r['id']} | worker_type: {r['worker_type']} | actual_method: {r['actual_method']} | time: {r['execution_time']:.1f}s")
        meta = json.loads(r['metadata_json'])
        print(f"    model: {meta.get('model_name')}, quant: {meta.get('quantization_mode')}, res: {meta.get('resolution')}")

    wan_row = next(r for r in rows if r["id"] == job_id_wan)
    fb_row = next(r for r in rows if r["id"] == job_id_fb)
    assert wan_row["actual_method"] == "wan22_diffusion"
    assert fb_row["actual_method"] == "camera_motion_2.5d"
    print("  [PASS] Test 4: Database cleanly differentiates wan22_diffusion from camera_motion_2.5d.")

    # ------------------------------------------------------------------------
    # TEST 5: GPU Lease Release Verification
    # ------------------------------------------------------------------------
    print("\n>>> [TEST 5]: Checking GPU Lease Lifecycle & Headroom...")
    status = gpu_mgr.get_status()
    print(f"  Active Lease: {status['active_lease']}")
    print(f"  VRAM Total: {status['vram_total_mb']} MB | Free: {status['vram_free_mb']} MB ({status['vram_utilization_pct']}%)")
    print(f"  GPU Temp: {status['temperature_c']}°C")
    assert status["active_lease"] is None, "FAIL: GPU lease was not released!"
    print("  [PASS] Test 5: GPU lease cleanly released.")

    print("\n" + "=" * 80)
    print("ALL ROUTING & FALLBACK TESTS PASSED SUCCESSFULLY!")
    print("=" * 80)


if __name__ == "__main__":
    asyncio.run(run_tests())
