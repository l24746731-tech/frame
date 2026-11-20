"""Persistent SQLite WAL Database for FRAME Studio Autonomous Production.

Manages studio projects, Production Bibles, storyboards, execution jobs,
GPU leases, asset caching, and automated QC reports.
"""

from __future__ import annotations

import json
import sqlite3
from datetime import datetime, timezone
from pathlib import Path
from typing import Any, Optional


STUDIO_MIGRATIONS = [
    # Studio Table Suite (Migration v4)
    """
    CREATE TABLE IF NOT EXISTS studio_projects (
        id TEXT PRIMARY KEY,
        name TEXT NOT NULL,
        slug TEXT NOT NULL UNIQUE,
        brief TEXT NOT NULL,
        genre TEXT NOT NULL DEFAULT 'cinematic_travel',
        target_duration REAL NOT NULL DEFAULT 45.0,
        aspect_ratio TEXT NOT NULL DEFAULT '16:9',
        resolution TEXT NOT NULL DEFAULT '1920x1080',
        status TEXT NOT NULL DEFAULT 'created', -- created | planning | generating | editing | mastering | completed | failed
        created_at TEXT NOT NULL DEFAULT (datetime('now')),
        updated_at TEXT NOT NULL DEFAULT (datetime('now'))
    );

    CREATE TABLE IF NOT EXISTS production_bibles (
        id TEXT PRIMARY KEY,
        project_id TEXT NOT NULL REFERENCES studio_projects(id) ON DELETE CASCADE,
        version INTEGER NOT NULL DEFAULT 1,
        bible_json TEXT NOT NULL,
        visual_style TEXT NOT NULL,
        color_palette TEXT NOT NULL,
        camera_language TEXT NOT NULL,
        audio_motif TEXT NOT NULL,
        created_at TEXT NOT NULL DEFAULT (datetime('now'))
    );
    CREATE INDEX IF NOT EXISTS idx_bibles_project ON production_bibles(project_id);

    CREATE TABLE IF NOT EXISTS storyboard_shots (
        id TEXT PRIMARY KEY,
        project_id TEXT NOT NULL REFERENCES studio_projects(id) ON DELETE CASCADE,
        scene_idx INTEGER NOT NULL,
        shot_idx INTEGER NOT NULL,
        title TEXT NOT NULL,
        visual_method TEXT NOT NULL, -- still_motion | ai_video | blender_3d
        duration REAL NOT NULL,
        prompt TEXT NOT NULL,
        camera_movement TEXT NOT NULL,
        lighting_mood TEXT NOT NULL,
        narration TEXT,
        audio_cue TEXT,
        params_json TEXT NOT NULL DEFAULT '{}',
        status TEXT NOT NULL DEFAULT 'pending', -- pending | generating | completed | failed | approved
        output_path TEXT,
        cache_key TEXT,
        retries INTEGER NOT NULL DEFAULT 0,
        error_message TEXT,
        created_at TEXT NOT NULL DEFAULT (datetime('now')),
        updated_at TEXT NOT NULL DEFAULT (datetime('now'))
    );
    CREATE INDEX IF NOT EXISTS idx_shots_project ON storyboard_shots(project_id);
    CREATE INDEX IF NOT EXISTS idx_shots_status ON storyboard_shots(status);

    CREATE TABLE IF NOT EXISTS studio_jobs (
        id TEXT PRIMARY KEY,
        project_id TEXT NOT NULL REFERENCES studio_projects(id) ON DELETE CASCADE,
        shot_id TEXT REFERENCES storyboard_shots(id) ON DELETE SET NULL,
        worker_type TEXT NOT NULL, -- visual_still | ai_video | blender_3d | audio_voice | editor | assembly_qc
        status TEXT NOT NULL DEFAULT 'queued', -- queued | leased_gpu | running | completed | failed | retrying
        priority INTEGER NOT NULL DEFAULT 5,
        progress REAL NOT NULL DEFAULT 0.0,
        result_path TEXT,
        error TEXT,
        logs TEXT NOT NULL DEFAULT '',
        execution_time REAL,
        attempt INTEGER NOT NULL DEFAULT 1,
        max_attempts INTEGER NOT NULL DEFAULT 3,
        created_at TEXT NOT NULL DEFAULT (datetime('now')),
        started_at TEXT,
        completed_at TEXT
    );
    CREATE INDEX IF NOT EXISTS idx_jobs_project ON studio_jobs(project_id);
    CREATE INDEX IF NOT EXISTS idx_jobs_status ON studio_jobs(status);

    CREATE TABLE IF NOT EXISTS gpu_leases (
        id TEXT PRIMARY KEY,
        worker_type TEXT NOT NULL,
        job_id TEXT NOT NULL REFERENCES studio_jobs(id) ON DELETE CASCADE,
        vram_reserved_mb INTEGER NOT NULL,
        vram_peak_mb INTEGER NOT NULL DEFAULT 0,
        status TEXT NOT NULL DEFAULT 'active', -- active | released | preempted
        acquired_at TEXT NOT NULL DEFAULT (datetime('now')),
        released_at TEXT
    );

    CREATE TABLE IF NOT EXISTS asset_cache (
        cache_key TEXT PRIMARY KEY,
        asset_type TEXT NOT NULL, -- still | video | 3d_render | voice | audio_mix
        file_path TEXT NOT NULL,
        file_size INTEGER NOT NULL,
        file_hash TEXT NOT NULL,
        metadata_json TEXT NOT NULL DEFAULT '{}',
        created_at TEXT NOT NULL DEFAULT (datetime('now')),
        last_accessed_at TEXT NOT NULL DEFAULT (datetime('now'))
    );

    CREATE TABLE IF NOT EXISTS qc_reports (
        id TEXT PRIMARY KEY,
        project_id TEXT NOT NULL REFERENCES studio_projects(id) ON DELETE CASCADE,
        file_path TEXT NOT NULL,
        passed INTEGER NOT NULL DEFAULT 0,
        duration REAL NOT NULL,
        width INTEGER NOT NULL,
        height INTEGER NOT NULL,
        fps REAL NOT NULL,
        v_codec TEXT NOT NULL,
        a_codec TEXT NOT NULL,
        lufs REAL,
        peak_db REAL,
        black_frames INTEGER NOT NULL DEFAULT 0,
        frozen_frames INTEGER NOT NULL DEFAULT 0,
        audio_clipping_events INTEGER NOT NULL DEFAULT 0,
        metrics_json TEXT NOT NULL DEFAULT '{}',
        report_json TEXT NOT NULL DEFAULT '{}',
        created_at TEXT NOT NULL DEFAULT (datetime('now'))
    );
    CREATE INDEX IF NOT EXISTS idx_qc_project ON qc_reports(project_id);

    CREATE TABLE IF NOT EXISTS user_media_inventory (
        asset_id TEXT PRIMARY KEY,
        file_path TEXT NOT NULL UNIQUE,
        file_name TEXT NOT NULL,
        file_extension TEXT NOT NULL,
        media_kind TEXT NOT NULL, -- video | image | audio
        file_size_bytes INTEGER NOT NULL,
        partial_hash TEXT NOT NULL,
        is_duplicate INTEGER NOT NULL DEFAULT 0,
        duplicate_of_id TEXT REFERENCES user_media_inventory(asset_id),
        duration_seconds REAL,
        width INTEGER,
        height INTEGER,
        fps REAL,
        video_codec TEXT,
        audio_codec TEXT,
        audio_channels INTEGER,
        created_timestamp TEXT,
        modified_timestamp TEXT,
        scanned_at TEXT NOT NULL DEFAULT (datetime('now')),
        thumbnail_path TEXT,
        proxy_path TEXT,
        is_corrupted INTEGER NOT NULL DEFAULT 0,
        error_message TEXT,
        metadata_json TEXT NOT NULL DEFAULT '{}'
    );
    CREATE INDEX IF NOT EXISTS idx_media_kind ON user_media_inventory(media_kind);
    CREATE INDEX IF NOT EXISTS idx_media_hash ON user_media_inventory(partial_hash);
    CREATE INDEX IF NOT EXISTS idx_media_dup ON user_media_inventory(is_duplicate);

    CREATE TABLE IF NOT EXISTS media_scan_runs (
        scan_id TEXT PRIMARY KEY,
        root_path TEXT NOT NULL,
        total_files_scanned INTEGER NOT NULL,
        total_indexed INTEGER NOT NULL,
        total_videos INTEGER NOT NULL,
        total_images INTEGER NOT NULL,
        total_audio INTEGER NOT NULL,
        total_size_bytes INTEGER NOT NULL,
        total_duplicates INTEGER NOT NULL,
        total_duplicate_bytes INTEGER NOT NULL,
        total_excluded_items INTEGER NOT NULL,
        total_errors INTEGER NOT NULL,
        duration_seconds REAL NOT NULL,
        exclusions_json TEXT NOT NULL DEFAULT '[]',
        scanned_at TEXT NOT NULL DEFAULT (datetime('now'))
    );

    CREATE TABLE IF NOT EXISTS media_intelligence_analysis (
        asset_id TEXT PRIMARY KEY REFERENCES user_media_inventory(asset_id) ON DELETE CASCADE,
        file_path TEXT NOT NULL,
        media_kind TEXT NOT NULL,
        sharpness_laplacian REAL NOT NULL DEFAULT 0.0,
        sharpness_sobel REAL NOT NULL DEFAULT 0.0,
        mean_luminance REAL NOT NULL DEFAULT 0.0,
        luminance_std REAL NOT NULL DEFAULT 0.0,
        highlight_clipping_ratio REAL NOT NULL DEFAULT 0.0,
        shadow_clipping_ratio REAL NOT NULL DEFAULT 0.0,
        exposure_quality REAL NOT NULL DEFAULT 0.0,
        aspect_ratio_type TEXT NOT NULL DEFAULT 'landscape', -- landscape | portrait | square
        aspect_ratio_val REAL NOT NULL DEFAULT 1.7778,
        framing_scale TEXT NOT NULL DEFAULT 'wide', -- close-up | medium | wide | extreme wide
        semantic_description TEXT NOT NULL DEFAULT '',
        semantic_subjects_json TEXT NOT NULL DEFAULT '[]',
        lighting_mood TEXT NOT NULL DEFAULT 'neutral',
        environment TEXT NOT NULL DEFAULT 'unknown',
        composite_quality_score REAL NOT NULL DEFAULT 0.0,
        quality_tier TEXT NOT NULL DEFAULT 'fair', -- excellent | good | fair | poor
        verified_full_sha256 TEXT,
        is_verified_duplicate INTEGER NOT NULL DEFAULT 0,
        video_sampled_frames_count INTEGER NOT NULL DEFAULT 1,
        temporal_stability_score REAL NOT NULL DEFAULT 1.0,
        analysis_duration_seconds REAL NOT NULL DEFAULT 0.0,
        model_used TEXT NOT NULL DEFAULT 'none',
        analyzed_at TEXT NOT NULL DEFAULT (datetime('now'))
    );
    CREATE INDEX IF NOT EXISTS idx_intel_tier ON media_intelligence_analysis(quality_tier);
    CREATE INDEX IF NOT EXISTS idx_intel_score ON media_intelligence_analysis(composite_quality_score);
    CREATE INDEX IF NOT EXISTS idx_intel_framing ON media_intelligence_analysis(framing_scale);
    CREATE INDEX IF NOT EXISTS idx_intel_aspect ON media_intelligence_analysis(aspect_ratio_type);
    """
]


def init_studio_db(conn: sqlite3.Connection) -> None:
    """Initialize or upgrade SQLite database with WAL mode and Studio schema."""
    conn.execute("PRAGMA journal_mode = WAL")
    conn.execute("PRAGMA foreign_keys = ON")
    conn.execute("PRAGMA synchronous = NORMAL")
    conn.execute("PRAGMA busy_timeout = 10000")
    for migration in STUDIO_MIGRATIONS:
        conn.executescript(migration)

    # Schema upgrades for generation method and execution provenance tracking
    job_cols = {c[1] for c in conn.execute("PRAGMA table_info(studio_jobs)").fetchall()}
    if "actual_method" not in job_cols:
        conn.execute("ALTER TABLE studio_jobs ADD COLUMN actual_method TEXT")
    if "metadata_json" not in job_cols:
        conn.execute("ALTER TABLE studio_jobs ADD COLUMN metadata_json TEXT DEFAULT '{}'")

    shot_cols = {c[1] for c in conn.execute("PRAGMA table_info(storyboard_shots)").fetchall()}
    if "actual_method" not in shot_cols:
        conn.execute("ALTER TABLE storyboard_shots ADD COLUMN actual_method TEXT")

    # Schema upgrades for media inventory duplicate verification
    media_cols = {c[1] for c in conn.execute("PRAGMA table_info(user_media_inventory)").fetchall()}
    if "is_verified_duplicate" not in media_cols:
        conn.execute("ALTER TABLE user_media_inventory ADD COLUMN is_verified_duplicate INTEGER DEFAULT 0")
    if "verified_full_sha256" not in media_cols:
        conn.execute("ALTER TABLE user_media_inventory ADD COLUMN verified_full_sha256 TEXT")

    conn.commit()
