"""Regression coverage for additive upgrades of older FRAME Studio databases."""
import sqlite3

from aidirector.memory.database import connect
from aidirector.memory.migrations import _MIGRATIONS
from aidirector.memory.repository import MediaMemory


def test_connect_repairs_legacy_sprint_schema_drift(tmp_path):
    db = tmp_path / "legacy.sqlite3"
    raw = sqlite3.connect(db)
    raw.executescript(_MIGRATIONS[0])
    raw.execute("CREATE TABLE schema_version (version INTEGER NOT NULL)")
    raw.executemany("INSERT INTO schema_version VALUES (?)", [(1,), (2,), (3,)])
    # These objects were created by separate feature sprints, ahead of the
    # migration ledger; the reliability tables were missing from that DB.
    raw.execute("ALTER TABLE edit_plans ADD COLUMN name TEXT")
    raw.execute("CREATE TABLE music_tracks (id TEXT PRIMARY KEY, path TEXT NOT NULL)")
    raw.commit()
    raw.close()

    conn = connect(db)
    try:
        tables = {r["name"] for r in conn.execute(
            "SELECT name FROM sqlite_master WHERE type='table'"
        )}
        assert {"segment_vision_status", "director_checkpoints", "music_tracks"} <= tables
        assert conn.execute("SELECT MAX(version) FROM schema_version").fetchone()[0] == 6
        indexes = {r["name"] for r in conn.execute(
            "PRAGMA index_list('director_checkpoints')"
        )}
        assert "idx_director_checkpoints_project_phase" in indexes

        conn.execute(
            "INSERT INTO projects(id,name,root_dir) VALUES ('p','test','C:/test')"
        )
        conn.execute(
            "INSERT INTO assets(id,project_id,path,file_name,kind,size,mtime,partial_hash) "
            "VALUES ('a','p','C:/test/a.mp4','a.mp4','video',1,1.0,'hash')"
        )
        conn.execute(
            "INSERT INTO segments(id,asset_id,idx,start,end) VALUES ('s','a',0,0,1)"
        )
        conn.commit()
        memory = MediaMemory(conn)
        memory.checkpoint_director_run("p", "vision", 1, "first")
        memory.checkpoint_director_run("p", "vision", 2, "second")
        memory.set_segment_vision_status("s", "success")
        assert memory.list_director_checkpoints("p")[0]["done"] == 2
        assert memory.get_segment_vision_status("s") == "success"
        assert conn.execute(
            "SELECT COUNT(*) FROM director_checkpoints WHERE project_id='p' AND phase='vision'"
        ).fetchone()[0] == 1
    finally:
        conn.close()


def test_connect_is_idempotent_after_schema_repair(tmp_path):
    db = tmp_path / "fresh.sqlite3"
    first = connect(db)
    first.close()
    second = connect(db)
    try:
        assert second.execute("SELECT MAX(version) FROM schema_version").fetchone()[0] == 6
    finally:
        second.close()
