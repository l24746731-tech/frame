"""Studio REST API routes for FRAME Studio.

Exposes GPU telemetry, autonomous production kickoff, storyboard management,
shot-level regeneration, and QC reports to the web frontend and external callers.
"""

from __future__ import annotations

import asyncio
import json
import sqlite3
from pathlib import Path
from typing import Any, Dict, List, Optional

from fastapi import APIRouter, BackgroundTasks, Depends, HTTPException, Request
from fastapi.responses import FileResponse
from pydantic import BaseModel, Field

from .db import init_studio_db
from .gpu_manager import GPUResourceManager
from .media_scanner import SafeMediaScanner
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


class MediaScanRequest(BaseModel):
    root_path: str = Field(default=r"C:\davinci ai")
    custom_exclusions: Optional[List[str]] = Field(default=None)
    generate_thumbnails: bool = Field(default=True)
    max_thumbnails: int = Field(default=500)


@studio_router.post("/media-library/scan")
def trigger_media_scan(
    req: MediaScanRequest,
    request: Request,
) -> Dict[str, Any]:
    """Execute safe, read-only media scan over designated root directory."""
    db_path = request.app.state.config.paths.db_path
    scanner = SafeMediaScanner(db_path=Path(db_path))
    summary = scanner.scan_directory(
        root_path=Path(req.root_path),
        custom_exclusions=req.custom_exclusions,
        generate_thumbnails=req.generate_thumbnails,
        max_thumbnails=req.max_thumbnails,
    )
    from dataclasses import asdict
    return asdict(summary)


@studio_router.get("/media-library/inventory")
def get_media_inventory(
    request: Request,
    limit: int = 100,
    offset: int = 0,
    media_kind: Optional[str] = None,
    search: Optional[str] = None,
    duplicates_only: bool = False,
) -> Dict[str, Any]:
    """Paginate and search indexed media library."""
    db_path = request.app.state.config.paths.db_path
    return SafeMediaScanner.query_inventory(
        db_path=Path(db_path),
        limit=limit,
        offset=offset,
        media_kind=media_kind,
        search=search,
        duplicates_only=duplicates_only,
    )


@studio_router.get("/media-library/duplicates")
def get_media_duplicates(request: Request) -> Dict[str, Any]:
    """Identify duplicate clusters grouped by partial content hash."""
    db_path = request.app.state.config.paths.db_path
    groups = SafeMediaScanner.query_duplicate_groups(db_path=Path(db_path))
    return {"duplicate_groups": groups, "total_duplicate_clusters": len(groups)}


@studio_router.get("/media-library/stats")
def get_media_stats(request: Request, conn: sqlite3.Connection = Depends(get_db)) -> Dict[str, Any]:
    """Return high-level summary statistics of the media inventory."""
    row = conn.execute(
        """
        SELECT
            count(*) as total_assets,
            sum(CASE WHEN media_kind = 'video' THEN 1 ELSE 0 END) as total_videos,
            sum(CASE WHEN media_kind = 'image' THEN 1 ELSE 0 END) as total_images,
            sum(CASE WHEN media_kind = 'audio' THEN 1 ELSE 0 END) as total_audio,
            sum(file_size_bytes) as total_bytes,
            sum(CASE WHEN is_duplicate = 1 THEN 1 ELSE 0 END) as total_duplicates,
            sum(CASE WHEN is_duplicate = 1 THEN file_size_bytes ELSE 0 END) as duplicate_bytes,
            sum(CASE WHEN is_corrupted = 1 THEN 1 ELSE 0 END) as total_corrupted,
            sum(CASE WHEN media_kind = 'video' THEN duration_seconds ELSE 0 END) as total_video_duration_seconds
        FROM user_media_inventory
        """
    ).fetchone()
    
    total_bytes = row["total_bytes"] or 0
    dup_bytes = row["duplicate_bytes"] or 0
    vid_dur = row["total_video_duration_seconds"] or 0.0
    
    # 540p proxy estimation: ~15 MB per minute
    est_proxy_mb = round((vid_dur / 60.0) * 15.0, 2)
    
    return {
        "total_assets": row["total_assets"],
        "total_videos": row["total_videos"],
        "total_images": row["total_images"],
        "total_audio": row["total_audio"],
        "total_size_mb": round(total_bytes / (1024 * 1024), 2),
        "total_size_gb": round(total_bytes / (1024 * 1024 * 1024), 3),
        "total_duplicates": row["total_duplicates"],
        "duplicate_size_mb": round(dup_bytes / (1024 * 1024), 2),
        "total_corrupted": row["total_corrupted"],
        "total_video_duration_minutes": round(vid_dur / 60.0, 2),
        "estimated_proxy_storage_mb": est_proxy_mb,
    }


@studio_router.get("/media-intelligence/stats")
def get_intelligence_stats(request: Request, conn: sqlite3.Connection = Depends(get_db)) -> Dict[str, Any]:
    """Return high-level media intelligence analysis metrics and distributions."""
    row = conn.execute(
        """
        SELECT
            count(*) as total_analyzed,
            avg(composite_quality_score) as avg_quality,
            avg(sharpness_laplacian) as avg_sharpness,
            avg(mean_luminance) as avg_luminance,
            sum(CASE WHEN quality_tier = 'excellent' THEN 1 ELSE 0 END) as tier_excellent,
            sum(CASE WHEN quality_tier = 'good' THEN 1 ELSE 0 END) as tier_good,
            sum(CASE WHEN quality_tier = 'fair' THEN 1 ELSE 0 END) as tier_fair,
            sum(CASE WHEN quality_tier = 'poor' THEN 1 ELSE 0 END) as tier_poor,
            sum(CASE WHEN aspect_ratio_type = 'landscape' THEN 1 ELSE 0 END) as aspect_landscape,
            sum(CASE WHEN aspect_ratio_type = 'portrait' THEN 1 ELSE 0 END) as aspect_portrait,
            sum(CASE WHEN aspect_ratio_type = 'square' THEN 1 ELSE 0 END) as aspect_square
        FROM media_intelligence_analysis
        """
    ).fetchone()

    total_dup_verified = conn.execute(
        "SELECT count(*) FROM user_media_inventory WHERE is_verified_duplicate = 1"
    ).fetchone()[0]

    return {
        "total_analyzed": row["total_analyzed"] or 0,
        "avg_quality_score": round(row["avg_quality"] or 0.0, 3),
        "avg_sharpness": round(row["avg_sharpness"] or 0.0, 2),
        "avg_luminance": round(row["avg_luminance"] or 0.0, 2),
        "quality_tiers": {
            "excellent": row["tier_excellent"] or 0,
            "good": row["tier_good"] or 0,
            "fair": row["tier_fair"] or 0,
            "poor": row["tier_poor"] or 0,
        },
        "aspect_ratios": {
            "landscape": row["aspect_landscape"] or 0,
            "portrait": row["aspect_portrait"] or 0,
            "square": row["aspect_square"] or 0,
        },
        "verified_duplicates_count": total_dup_verified,
    }


@studio_router.get("/media-intelligence/assets")
def get_analyzed_assets(
    tier: Optional[str] = None,
    framing: Optional[str] = None,
    aspect: Optional[str] = None,
    min_quality: float = 0.0,
    limit: int = 50,
    conn: sqlite3.Connection = Depends(get_db),
) -> Dict[str, Any]:
    """Query analyzed assets with filters for quality tier, framing and aspect ratio."""
    clauses = ["composite_quality_score >= ?"]
    params: List[Any] = [min_quality]

    if tier:
        clauses.append("quality_tier = ?")
        params.append(tier)
    if framing:
        clauses.append("framing_scale = ?")
        params.append(framing)
    if aspect:
        clauses.append("aspect_ratio_type = ?")
        params.append(aspect)

    query = f"""
        SELECT
            asset_id, file_path, media_kind,
            sharpness_laplacian, sharpness_sobel,
            mean_luminance, luminance_std,
            highlight_clipping_ratio, shadow_clipping_ratio,
            exposure_quality, aspect_ratio_type, aspect_ratio_val,
            framing_scale, semantic_description, semantic_subjects_json,
            lighting_mood, environment, composite_quality_score,
            quality_tier, analysis_duration_seconds, model_used, analyzed_at
        FROM media_intelligence_analysis
        WHERE {' AND '.join(clauses)}
        ORDER BY composite_quality_score DESC
        LIMIT ?
    """
    params.append(limit)

    rows = conn.execute(query, params).fetchall()
    results = []
    for r in rows:
        results.append({
            "asset_id": r["asset_id"],
            "file_path": r["file_path"],
            "media_kind": r["media_kind"],
            "sharpness": r["sharpness_laplacian"],
            "sobel": r["sharpness_sobel"],
            "mean_luminance": r["mean_luminance"],
            "highlight_clipping": r["highlight_clipping_ratio"],
            "shadow_clipping": r["shadow_clipping_ratio"],
            "exposure_quality": r["exposure_quality"],
            "aspect_ratio_type": r["aspect_ratio_type"],
            "aspect_ratio_val": r["aspect_ratio_val"],
            "framing_scale": r["framing_scale"],
            "description": r["semantic_description"],
            "subjects": json.loads(r["semantic_subjects_json"]),
            "lighting_mood": r["lighting_mood"],
            "environment": r["environment"],
            "quality_score": r["composite_quality_score"],
            "quality_tier": r["quality_tier"],
            "analysis_duration": r["analysis_duration_seconds"],
            "model_used": r["model_used"],
            "analyzed_at": r["analyzed_at"],
        })

    return {"assets": results, "count": len(results)}

