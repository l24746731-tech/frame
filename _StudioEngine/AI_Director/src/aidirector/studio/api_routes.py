"""Studio REST API routes for FRAME Studio.

Exposes GPU telemetry, autonomous production kickoff, storyboard management,
shot-level regeneration, and QC reports to the web frontend and external callers.
"""

from __future__ import annotations

import asyncio
import sqlite3
from pathlib import Path
from typing import Any, Dict, List, Optional

from fastapi import APIRouter, BackgroundTasks, Depends, HTTPException, Request
from fastapi.responses import FileResponse
from pydantic import BaseModel, Field

from .db import init_studio_db
from .gpu_manager import GPUResourceManager
from .supervisor import ProductionSupervisor

studio_router = APIRouter(prefix="/api/studio", tags=["studio"])
_active_jobs: Dict[str, Dict[str, Any]] = {}
DASHBOARD_HTML = Path(__file__).parent / "dashboard.html"


@studio_router.get("/dashboard", include_in_schema=False)
def serve_dashboard() -> FileResponse:
    """Serve the interactive FRAME Studio Production Dashboard."""
    return FileResponse(DASHBOARD_HTML, media_type="text/html")


@studio_router.get("/media")
def stream_media(path: str) -> FileResponse:
    """Safely stream local media files for in-browser playback and downloads."""
    p = Path(path).resolve()
    # Permit local paths inside C:\davinci ai
    try:
        p.relative_to(Path(r"C:\davinci ai").resolve())
    except ValueError:
        raise HTTPException(403, "Access restricted to C:\\davinci ai directory")
    if not p.is_file():
        raise HTTPException(404, f"File not found: {path}")

    ext = p.suffix.lower()
    media_type = "video/mp4" if ext == ".mp4" else ("image/png" if ext == ".png" else "application/octet-stream")
    return FileResponse(p, media_type=media_type)


class StudioProductionRequest(BaseModel):
    project_name: str = Field(min_length=1, max_length=100)
    brief: str = Field(min_length=5)
    target_duration: float = Field(default=35.0, ge=15.0, le=300.0)
    genre: str = Field(default="cinematic_travel")


def get_db(request: Request) -> sqlite3.Connection:
    from ..memory.database import connect
    conn = connect(request.app.state.config.paths.db_path)
    init_studio_db(conn)
    try:
        yield conn
    finally:
        conn.close()


@studio_router.get("/telemetry")
def get_telemetry() -> Dict[str, Any]:
    """Return real-time hardware metrics for the RTX 5070 and running jobs."""
    gpu = GPUResourceManager()
    status = gpu.get_status()
    status["active_autonomous_jobs"] = len(_active_jobs)
    return status


@studio_router.get("/projects")
def list_studio_projects(conn: sqlite3.Connection = Depends(get_db)) -> Dict[str, Any]:
    """List all autonomous studio projects."""
    rows = conn.execute(
        """
        SELECT id, name, slug, brief, genre, target_duration, status, created_at, updated_at
        FROM studio_projects
        ORDER BY created_at DESC
        """
    ).fetchall()
    return {"projects": [dict(r) for r in rows]}


@studio_router.get("/projects/{project_id}")
def get_studio_project_details(project_id: str, conn: sqlite3.Connection = Depends(get_db)) -> Dict[str, Any]:
    """Retrieve complete project bundle: project info, Bible, storyboard shots, QC report."""
    proj = conn.execute("SELECT * FROM studio_projects WHERE id = ?", (project_id,)).fetchone()
    if not proj:
        raise HTTPException(404, f"Project not found: {project_id}")

    bible = conn.execute("SELECT * FROM production_bibles WHERE project_id = ? ORDER BY version DESC LIMIT 1", (project_id,)).fetchone()
    shots = conn.execute("SELECT * FROM storyboard_shots WHERE project_id = ? ORDER BY scene_idx, shot_idx", (project_id,)).fetchall()
    qc = conn.execute("SELECT * FROM qc_reports WHERE project_id = ? ORDER BY created_at DESC LIMIT 1", (project_id,)).fetchone()
    jobs = conn.execute("SELECT * FROM studio_jobs WHERE project_id = ? ORDER BY created_at", (project_id,)).fetchall()

    return {
        "project": dict(proj),
        "bible": dict(bible) if bible else None,
        "shots": [dict(s) for s in shots],
        "qc_report": dict(qc) if qc else None,
        "jobs": [dict(j) for j in jobs],
    }


@studio_router.post("/create")
async def start_autonomous_production(
    req: StudioProductionRequest,
    background_tasks: BackgroundTasks,
    request: Request,
    conn: sqlite3.Connection = Depends(get_db),
) -> Dict[str, Any]:
    """Launch full autonomous production pipeline as background task."""
    workspace = request.app.state.config.paths.data_dir
    supervisor = ProductionSupervisor(conn, workspace)

    job_token = f"job_{req.project_name.lower().replace(' ', '_')}"
    _active_jobs[job_token] = {
        "project_name": req.project_name,
        "status": "running",
        "phase": "initializing",
        "message": "Starting autonomous production pipeline...",
    }

    def _progress(phase: str, message: str = ""):
        if job_token in _active_jobs:
            _active_jobs[job_token]["phase"] = phase
            _active_jobs[job_token]["message"] = message

    async def _runner():
        try:
            res = await supervisor.execute_autonomous_production(
                project_name=req.project_name,
                brief=req.brief,
                target_duration=req.target_duration,
                genre=req.genre,
                progress_cb=_progress,
            )
            _active_jobs[job_token]["status"] = "completed"
            _active_jobs[job_token]["result"] = res
        except Exception as exc:
            _active_jobs[job_token]["status"] = "failed"
            _active_jobs[job_token]["error"] = str(exc)

    asyncio.create_task(_runner())

    return {
        "message": "Autonomous cinematic production initiated",
        "job_token": job_token,
        "project_name": req.project_name,
        "target_duration": req.target_duration,
    }


@studio_router.get("/jobs/{job_token}")
def get_job_status(job_token: str) -> Dict[str, Any]:
    """Query progress and result of an active autonomous production job."""
    if job_token not in _active_jobs:
        raise HTTPException(404, f"Job not found: {job_token}")
    return _active_jobs[job_token]
