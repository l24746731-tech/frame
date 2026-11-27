"""Versioned schema migrations. All SQL DDL lives here (AGENT.md §75)."""

from __future__ import annotations

import sqlite3

_MIGRATIONS: list[str] = [
    # v1 — initial schema (AGENT.md §43)
    """
    CREATE TABLE projects (
        id TEXT PRIMARY KEY,
        name TEXT NOT NULL,
        root_dir TEXT NOT NULL,
        created_at TEXT NOT NULL DEFAULT (datetime('now'))
    );

    CREATE TABLE assets (
        id TEXT PRIMARY KEY,
        project_id TEXT NOT NULL REFERENCES projects(id),
        path TEXT NOT NULL,
        file_name TEXT NOT NULL,
        kind TEXT NOT NULL,               -- video | audio | image
        size INTEGER NOT NULL,
        mtime REAL NOT NULL,
        partial_hash TEXT NOT NULL,
        full_hash TEXT,
        duration REAL,
        metadata_json TEXT NOT NULL DEFAULT '{}',
        sidecar_paths_json TEXT NOT NULL DEFAULT '[]',
        status TEXT NOT NULL DEFAULT 'ingested',   -- ingested | analyzed | failed
        error TEXT,
        created_at TEXT NOT NULL DEFAULT (datetime('now'))
    );
    CREATE INDEX idx_assets_project ON assets(project_id);
    CREATE UNIQUE INDEX idx_assets_identity ON assets(project_id, partial_hash, size);

    CREATE TABLE asset_color_profiles (
        asset_id TEXT PRIMARY KEY REFERENCES assets(id),
        profile TEXT NOT NULL,
        confidence REAL NOT NULL,
        source TEXT NOT NULL,             -- auto | user | sidecar
        detected_at TEXT NOT NULL DEFAULT (datetime('now'))
    );

    CREATE TABLE color_transforms (
        asset_id TEXT NOT NULL REFERENCES assets(id),
        purpose TEXT NOT NULL,            -- analysis | preview
        transform_id TEXT,
        lut_hash TEXT,
        is_fallback INTEGER NOT NULL DEFAULT 0,
        proxy_path TEXT,
        created_at TEXT NOT NULL DEFAULT (datetime('now')),
        PRIMARY KEY (asset_id, purpose)
    );

    CREATE TABLE segments (
        id TEXT PRIMARY KEY,
        asset_id TEXT NOT NULL REFERENCES assets(id),
        idx INTEGER NOT NULL,
        start REAL NOT NULL,
        end REAL NOT NULL,
        boundary_reasons_json TEXT NOT NULL DEFAULT '[]',
        created_at TEXT NOT NULL DEFAULT (datetime('now'))
    );
    CREATE INDEX idx_segments_asset ON segments(asset_id);

    CREATE TABLE frames (
        id INTEGER PRIMARY KEY AUTOINCREMENT,
        segment_id TEXT NOT NULL REFERENCES segments(id),
        timestamp REAL NOT NULL,
        path TEXT NOT NULL
    );
    CREATE INDEX idx_frames_segment ON frames(segment_id);

    CREATE TABLE transcripts (
        asset_id TEXT PRIMARY KEY REFERENCES assets(id),
        language TEXT NOT NULL,
        duration REAL NOT NULL,
        transcript_json TEXT NOT NULL,
        provenance_json TEXT NOT NULL DEFAULT '{}'
    );

    CREATE TABLE technical_features (
        segment_id TEXT PRIMARY KEY REFERENCES segments(id),
        features_json TEXT NOT NULL,
        created_at TEXT NOT NULL DEFAULT (datetime('now'))
    );

    CREATE TABLE semantic_annotations (
        segment_id TEXT PRIMARY KEY REFERENCES segments(id),
        analysis_json TEXT NOT NULL,
        provenance_json TEXT NOT NULL DEFAULT '{}'
    );

    CREATE TABLE embeddings (
        id INTEGER PRIMARY KEY AUTOINCREMENT,
        owner_type TEXT NOT NULL,         -- segment | asset
        owner_id TEXT NOT NULL,
        kind TEXT NOT NULL,               -- text | image | video
        model TEXT NOT NULL,
        dim INTEGER NOT NULL,
        vector BLOB NOT NULL,
        created_at TEXT NOT NULL DEFAULT (datetime('now'))
    );
    CREATE UNIQUE INDEX idx_embeddings_owner ON embeddings(owner_type, owner_id, kind, model);

    CREATE TABLE director_runs (
        id TEXT PRIMARY KEY,
        project_id TEXT NOT NULL REFERENCES projects(id),
        intent_json TEXT NOT NULL,
        status TEXT NOT NULL DEFAULT 'running',   -- running | done | failed
        error TEXT,
        created_at TEXT NOT NULL DEFAULT (datetime('now'))
    );

    CREATE TABLE edit_plans (
        id TEXT PRIMARY KEY,
        run_id TEXT NOT NULL REFERENCES director_runs(id),
        version INTEGER NOT NULL,
        plan_json TEXT NOT NULL,
        created_at TEXT NOT NULL DEFAULT (datetime('now'))
    );

    CREATE TABLE edit_decisions (
        plan_id TEXT NOT NULL REFERENCES edit_plans(id),
        idx INTEGER NOT NULL,
        decision_json TEXT NOT NULL,
        PRIMARY KEY (plan_id, idx)
    );

    CREATE TABLE user_feedback (
        id INTEGER PRIMARY KEY AUTOINCREMENT,
        plan_id TEXT NOT NULL REFERENCES edit_plans(id),
        decision_idx INTEGER,
        action TEXT NOT NULL,             -- accept | reject | trim | extend | shorten | reorder | replace | analyze | review
        reason TEXT,
        created_at TEXT NOT NULL DEFAULT (datetime('now'))
    );
    """,
    # v2 — per-segment vision analysis status (AGENT.md §66/§78)
    """
    CREATE TABLE IF NOT EXISTS segment_vision_status (
        segment_id TEXT PRIMARY KEY REFERENCES segments(id),
        vision_status TEXT NOT NULL DEFAULT 'failed',     -- success | RETRYING | failed | needs_review | cancelled
        updated_at TEXT NOT NULL DEFAULT (datetime('now'))
    );
    """,
    # v3 — director run checkpoints for resume / checkpoint-based progress (AGENT.md §78)
    """
    CREATE TABLE IF NOT EXISTS director_checkpoints (
        id INTEGER PRIMARY KEY AUTOINCREMENT,
        project_id TEXT NOT NULL REFERENCES projects(id),
        phase TEXT NOT NULL,              -- ingest | speech | vision | embedding | director
        done INTEGER NOT NULL,            -- number of segments/completed items
        item TEXT,                        -- last item processed
        created_at TEXT NOT NULL DEFAULT (datetime('now'))
    );
    """,
    # v4 — user-editable display name for edit plans
    """
    ALTER TABLE edit_plans ADD COLUMN name TEXT;
    """,
    # v5 — global music-library analysis cache, keyed by content hash so it
    # survives renames and is shared across projects. CLAP vectors live in
    # the embeddings table (owner_type='music', owner_id=music_tracks.id).
    """
    CREATE TABLE music_tracks (
        id TEXT PRIMARY KEY,              -- mus_<sha1(partial_hash:size)[:16]>
        path TEXT NOT NULL,               -- last-seen absolute path
        file_name TEXT NOT NULL,
        duration REAL,
        analysis_version INTEGER NOT NULL DEFAULT 1,
        features_json TEXT,               -- bpm / key / energy facts
        tags_json TEXT,                   -- [{tag, category, score}]
        lyrics_json TEXT,                 -- {language, is_vocal, speech_ratio, excerpt}
        description TEXT,                 -- audio-LLM free-text description
        provenance_json TEXT NOT NULL DEFAULT '{}',
        analyzed_at TEXT,                 -- NULL until every enabled component ran
        created_at TEXT NOT NULL DEFAULT (datetime('now'))
    );
    """,
    # v6 — repair schema drift from pre-existing FRAME Studio builds. Some
    # earlier releases created these tables outside the versioned migration
    # sequence, while schema_version advanced. Keep this migration additive.
    """
    CREATE TABLE IF NOT EXISTS segment_vision_status (
        segment_id TEXT NOT NULL REFERENCES segments(id),
        vision_status TEXT NOT NULL DEFAULT 'failed',
        updated_at TEXT NOT NULL DEFAULT (datetime('now'))
    );

    CREATE TABLE IF NOT EXISTS director_checkpoints (
        id INTEGER PRIMARY KEY AUTOINCREMENT,
        project_id TEXT NOT NULL REFERENCES projects(id),
        phase TEXT NOT NULL,
        done INTEGER NOT NULL,
        item TEXT,
        created_at TEXT NOT NULL DEFAULT (datetime('now'))
    );

    DELETE FROM segment_vision_status AS older
    WHERE EXISTS (
        SELECT 1 FROM segment_vision_status AS newer
        WHERE newer.segment_id = older.segment_id
          AND (
            COALESCE(newer.updated_at, '') > COALESCE(older.updated_at, '')
            OR (
              COALESCE(newer.updated_at, '') = COALESCE(older.updated_at, '')
              AND newer.rowid > older.rowid
            )
          )
    );

    DELETE FROM director_checkpoints AS older
    WHERE EXISTS (
        SELECT 1 FROM director_checkpoints AS newer
        WHERE newer.project_id = older.project_id
          AND newer.phase = older.phase
          AND (
            COALESCE(newer.created_at, '') > COALESCE(older.created_at, '')
            OR (
              COALESCE(newer.created_at, '') = COALESCE(older.created_at, '')
              AND newer.rowid > older.rowid
            )
          )
    );

    CREATE UNIQUE INDEX IF NOT EXISTS idx_segment_vision_status_segment_id
        ON segment_vision_status(segment_id);
    CREATE UNIQUE INDEX IF NOT EXISTS idx_director_checkpoints_project_phase
        ON director_checkpoints(project_id, phase);
    """,
]


def _table_exists(conn: sqlite3.Connection, table: str) -> bool:
    row = conn.execute(
        "SELECT 1 FROM sqlite_master WHERE type = 'table' AND name = ?",
        (table,),
    ).fetchone()
    return row is not None


def _column_exists(conn: sqlite3.Connection, table: str, column: str) -> bool:
    if not _table_exists(conn, table):
        return False
    return any(row["name"] == column for row in conn.execute(
        f"PRAGMA table_info({table})"
    ))


def apply_migrations(conn: sqlite3.Connection) -> None:
    """Apply numbered migrations and tolerate known legacy schema drift.

    FRAME Studio has had additive features introduced by separate sprints.
    Older databases can therefore contain a column/table before the matching
    migration number was recorded. Treat those objects as already applied,
    then use v6 to repair the missing reliability tables/indexes.
    """
    conn.execute(
        "CREATE TABLE IF NOT EXISTS schema_version (version INTEGER NOT NULL)"
    )
    row = conn.execute("SELECT MAX(version) AS v FROM schema_version").fetchone()
    current = row["v"] or 0

    for version, script in enumerate(_MIGRATIONS, start=1):
        if version <= current:
            continue

        # v4 was shipped before all installations recorded it. Never try to
        # add edit_plans.name twice when a sprint already created the column.
        if version == 4 and _column_exists(conn, "edit_plans", "name"):
            pass
        # v5's table may likewise have been created by the music sprint.
        elif version == 5 and _table_exists(conn, "music_tracks"):
            pass
        else:
            conn.executescript(script)

        conn.execute(
            "INSERT INTO schema_version (version) VALUES (?)", (version,)
        )
        current = version

    conn.commit()
