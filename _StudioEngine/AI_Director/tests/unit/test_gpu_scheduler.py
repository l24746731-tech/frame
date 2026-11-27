"""Unit tests for cross-service GPU workload admission checks."""
import sys
from pathlib import Path

import pytest

sys.path.insert(0, str(Path(__file__).resolve().parents[3]))
import ai_director_mcp_server as server


def test_gpu_admission_allows_idle_local_services():
    server._assert_shared_gpu_idle(
        {"queue_running": [], "queue_pending": []},
        {"jobs": {}},
    )


def test_gpu_admission_blocks_comfyui_running_job():
    with pytest.raises(RuntimeError, match="ComfyUI"):
        server._assert_shared_gpu_idle(
            {"queue_running": [{"prompt_id": "x"}], "queue_pending": []},
            {"jobs": {}},
        )


def test_gpu_admission_blocks_comfyui_pending_job():
    with pytest.raises(RuntimeError, match="ComfyUI"):
        server._assert_shared_gpu_idle(
            {"queue_running": [], "queue_pending": [{"prompt_id": "x"}]},
            {"jobs": {}},
        )


@pytest.mark.parametrize("job_name", ["vision", "photo_upscale", "generate_image", "restyle_photo"])
def test_gpu_admission_blocks_studio_inference_jobs(job_name):
    with pytest.raises(RuntimeError, match="Studio GPU jobs"):
        server._assert_shared_gpu_idle(
            {"queue_running": [], "queue_pending": []},
            {"jobs": {"job-1": {"name": job_name, "status": "running"}}},
        )


def test_gpu_admission_ignores_completed_studio_jobs():
    server._assert_shared_gpu_idle(
        {"queue_running": [], "queue_pending": []},
        {"jobs": {"job-1": {"name": "vision", "status": "completed"}}},
    )
