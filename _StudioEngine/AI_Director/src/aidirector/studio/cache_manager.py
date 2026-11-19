"""Content-Addressed Asset Manager and Cache for FRAME Studio.

Hashes generation parameters to prevent duplicate expensive generations
while providing shot-level regeneration and cache management.
"""

from __future__ import annotations

import hashlib
import json
import os
import shutil
import sqlite3
from datetime import datetime
from pathlib import Path
from typing import Any, Dict, Optional


class AssetCacheManager:
    """Manages content-addressed storage for stills, video clips, 3D renders, and audio."""

    def __init__(self, conn: sqlite3.Connection, cache_root: Path) -> None:
        self.conn = conn
        self.cache_root = cache_root
        self.cache_root.mkdir(parents=True, exist_ok=True)

    @staticmethod
    def compute_cache_key(worker_type: str, params: Dict[str, Any]) -> str:
        """Derive a deterministic SHA256 cache key from worker type and inputs."""
        canonical = json.dumps(params, sort_keys=True, ensure_ascii=False)
        raw = f"{worker_type}:{canonical}".encode("utf-8")
        return hashlib.sha256(raw).hexdigest()

    def get(self, cache_key: str) -> Optional[Path]:
        """Retrieve existing cached file if valid."""
        row = self.conn.execute(
            "SELECT file_path, file_size FROM asset_cache WHERE cache_key = ?",
            (cache_key,),
        ).fetchone()
        if not row:
            return None

        p = Path(row["file_path"])
        if p.is_file() and p.stat().st_size > 0:
            self.conn.execute(
                "UPDATE asset_cache SET last_accessed_at = datetime('now') WHERE cache_key = ?",
                (cache_key,),
            )
            self.conn.commit()
            return p
        return None

    def put(
        self,
        cache_key: str,
        asset_type: str,
        source_path: Path,
        metadata: Optional[Dict[str, Any]] = None,
    ) -> Path:
        """Store an asset into the content-addressed cache."""
        ext = source_path.suffix.lower()
        subfolder = self.cache_root / asset_type
        subfolder.mkdir(parents=True, exist_ok=True)
        target_path = subfolder / f"{cache_key[:16]}{ext}"

        if source_path.resolve() != target_path.resolve():
            shutil.copy2(source_path, target_path)

        file_size = target_path.stat().st_size
        file_hash = hashlib.sha256(target_path.read_bytes()).hexdigest()

        self.conn.execute(
            """
            INSERT INTO asset_cache (cache_key, asset_type, file_path, file_size, file_hash, metadata_json, created_at, last_accessed_at)
            VALUES (?, ?, ?, ?, ?, ?, datetime('now'), datetime('now'))
            ON CONFLICT(cache_key) DO UPDATE SET
                file_path = excluded.file_path,
                file_size = excluded.file_size,
                file_hash = excluded.file_hash,
                metadata_json = excluded.metadata_json,
                last_accessed_at = datetime('now')
            """,
            (
                cache_key,
                asset_type,
                str(target_path),
                file_size,
                file_hash,
                json.dumps(metadata or {}, ensure_ascii=False),
            ),
        )
        self.conn.commit()
        return target_path

    def invalidate(self, cache_key: str) -> None:
        """Invalidate a specific cache key for shot-level regeneration."""
        row = self.conn.execute(
            "SELECT file_path FROM asset_cache WHERE cache_key = ?", (cache_key,)
        ).fetchone()
        if row:
            try:
                p = Path(row["file_path"])
                if p.is_file():
                    p.unlink(missing_ok=True)
            except Exception:
                pass
            self.conn.execute("DELETE FROM asset_cache WHERE cache_key = ?", (cache_key,))
            self.conn.commit()
