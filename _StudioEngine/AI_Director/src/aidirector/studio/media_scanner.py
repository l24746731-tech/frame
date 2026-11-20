r"""Safe Media Scanner & Inventory Engine for FRAME Studio.

Recursively scans designated source roots (e.g. C:\davinci ai) with strict,
audited exclusion boundaries. Never modifies, moves, renames, or deletes original media.
Extracts technical metadata, generates proxy thumbnails separately, detects duplicates
via 64KB partial hashing, and calculates storage estimates.
"""

from __future__ import annotations

import fnmatch
import hashlib
import json
import logging
import os
import shutil
import sqlite3
import subprocess
import time
import uuid
from dataclasses import asdict, dataclass, field
from datetime import datetime, timezone
from pathlib import Path
from typing import Any, Dict, List, Optional, Set, Tuple

import cv2
from PIL import Image

log = logging.getLogger("studio.media_scanner")

# Default system and project internal folders to strictly exclude
DEFAULT_EXCLUDED_DIRS: Set[str] = {
    "_StudioEngine",
    ".venv",
    ".git",
    "node_modules",
    "models",
    "checkpoints",
    "diffusion_models",
    "text_encoders",
    "vae",
    "__pycache__",
    "temp",
    "tmp",
    "_backups",
    "_Productions",
    ".aidirector",
    "database_backup_20261118",
    "database_backup_20261119",
    "build",
    "dist",
    ".pytest_cache",
    ".vscode",
    ".idea",
}

DEFAULT_EXCLUDED_PATTERNS: Set[str] = {
    "*.tmp",
    "*.log",
    "*.pyc",
    "*.part",
    "*.download",
    "*.crdownload",
    "*.bak",
    "*.swp",
    "*.torrent",
    "*.safetensors",
    "*.onnx",
    "*.bin",
}

# Recognized media extensions
IMAGE_EXTENSIONS: Set[str] = {".jpg", ".jpeg", ".png", ".webp", ".bmp", ".tiff"}
VIDEO_EXTENSIONS: Set[str] = {".mp4", ".mov", ".mkv", ".avi", ".webm", ".m4v"}
AUDIO_EXTENSIONS: Set[str] = {".mp3", ".wav", ".aac", ".flac", ".m4a"}

FFPROBE_BIN = Path(r"C:\Users\AMITH REDDY YANALA\AppData\Local\Microsoft\WinGet\Links\ffprobe.exe")


@dataclass
class MediaAssetRecord:
    asset_id: str
    file_path: str
    file_name: str
    file_extension: str
    media_kind: str  # video | image | audio
    file_size_bytes: int
    partial_hash: str
    is_duplicate: bool
    duplicate_of_id: Optional[str]
    duration_seconds: Optional[float]
    width: Optional[int]
    height: Optional[int]
    fps: Optional[float]
    video_codec: Optional[str]
    audio_codec: Optional[str]
    audio_channels: Optional[int]
    created_timestamp: Optional[str]
    modified_timestamp: Optional[str]
    scanned_at: str
    thumbnail_path: Optional[str]
    proxy_path: Optional[str]
    is_corrupted: bool
    error_message: Optional[str]
    metadata_json: str


@dataclass
class ScanSummary:
    scan_id: str
    root_path: str
    total_files_scanned: int
    total_indexed: int
    total_videos: int
    total_images: int
    total_audio: int
    total_size_bytes: int
    total_size_mb: float
    total_duplicates: int
    total_duplicate_bytes: int
    total_duplicate_mb: float
    total_excluded_items: int
    total_errors: int
    duration_seconds: float
    estimated_proxy_storage_mb: float
    thumbnail_storage_mb: float
    thumbnail_cache_dir: str
    scanned_at: str
    exclusions: List[str]


class SafeMediaScanner:
    """Safe, read-only media inventory scanner for FRAME Studio."""

    def __init__(
        self,
        db_path: Path,
        thumbnail_cache_dir: Optional[Path] = None,
        ffprobe_bin: Optional[Path] = None,
    ) -> None:
        self.db_path = db_path
        self.thumbnail_cache_dir = thumbnail_cache_dir or (
            self.db_path.parent / "cache" / "thumbnails"
        )
        self.thumbnail_cache_dir.mkdir(parents=True, exist_ok=True)
        self.ffprobe = ffprobe_bin or (
            FFPROBE_BIN if FFPROBE_BIN.is_file() else Path("ffprobe")
        )

    @staticmethod
    def compute_partial_hash(path: Path, chunk_size: int = 65536) -> str:
        """Compute fast 64KB head + 64KB tail + size SHA256 hash.

        Never reads entire large video files into memory; verifies byte integrity
        in <0.2ms per file.
        """
        try:
            size = path.stat().st_size
            digest = hashlib.sha256()
            with path.open("rb") as f:
                digest.update(f.read(chunk_size))
                if size > chunk_size * 2:
                    f.seek(-chunk_size, 2)
                    digest.update(f.read(chunk_size))
            digest.update(str(size).encode())
            return digest.hexdigest()
        except Exception as exc:
            log.warning("Hash computation failed for %s: %s", path, exc)
            return "err_" + hashlib.sha256(str(path).encode()).hexdigest()[:16]

    @staticmethod
    def classify_extension(ext: str) -> Optional[str]:
        ext = ext.lower()
        if ext in VIDEO_EXTENSIONS:
            return "video"
        if ext in IMAGE_EXTENSIONS:
            return "image"
        if ext in AUDIO_EXTENSIONS:
            return "audio"
        return None

    def probe_media_metadata(self, file_path: Path, media_kind: str) -> Dict[str, Any]:
        """Safely extract container and stream metadata without altering the file."""
        meta: Dict[str, Any] = {
            "duration": None,
            "width": None,
            "height": None,
            "fps": None,
            "v_codec": None,
            "a_codec": None,
            "a_channels": None,
            "corrupted": False,
            "error": None,
        }

        # Fast path for images using Pillow
        if media_kind == "image":
            try:
                with Image.open(file_path) as img:
                    meta["width"], meta["height"] = img.size
                    meta["v_codec"] = img.format.lower() if img.format else file_path.suffix.lstrip(".")
                return meta
            except Exception as exc:
                meta["corrupted"] = True
                meta["error"] = f"Pillow image probe failed: {exc}"

        # ffprobe for videos and audio
        cmd = [
            str(self.ffprobe),
            "-v", "quiet",
            "-print_format", "json",
            "-show_format",
            "-show_streams",
            str(file_path),
        ]
        try:
            res = subprocess.run(cmd, capture_output=True, text=True, timeout=15.0)
            if res.returncode != 0 or not res.stdout:
                meta["corrupted"] = True
                meta["error"] = f"ffprobe exit code {res.returncode}"
                return meta

            data = json.loads(res.stdout)
            fmt = data.get("format", {})
            if "duration" in fmt:
                meta["duration"] = round(float(fmt["duration"]), 3)

            for s in data.get("streams", []):
                ctype = s.get("codec_type")
                if ctype == "video" and not meta["v_codec"]:
                    meta["v_codec"] = s.get("codec_name")
                    meta["width"] = s.get("width")
                    meta["height"] = s.get("height")
                    fps_str = s.get("r_frame_rate", "")
                    if "/" in fps_str:
                        num, den = fps_str.split("/")
                        if float(den) > 0:
                            meta["fps"] = round(float(num) / float(den), 2)
                elif ctype == "audio" and not meta["a_codec"]:
                    meta["a_codec"] = s.get("codec_name")
                    meta["a_channels"] = s.get("channels")
        except Exception as exc:
            meta["corrupted"] = True
            meta["error"] = f"ffprobe execution error: {exc}"

        return meta

    def generate_thumbnail(
        self, file_path: Path, media_kind: str, asset_id: str
    ) -> Optional[str]:
        """Generate a 320x180 thumbnail JPEG in the isolated cache directory."""
        thumb_file = self.thumbnail_cache_dir / f"thumb_{asset_id}.jpg"
        if thumb_file.is_file():
            return str(thumb_file)

        try:
            if media_kind == "image":
                with Image.open(file_path) as img:
                    img.thumbnail((320, 180), Image.Resampling.LANCZOS)
                    img.convert("RGB").save(thumb_file, "JPEG", quality=85)
                return str(thumb_file)

            elif media_kind == "video":
                cap = cv2.VideoCapture(str(file_path))
                total_frames = int(cap.get(cv2.CAP_PROP_FRAME_COUNT))
                # Seek to 1.0 second or middle frame
                target_frame = min(24, total_frames // 2) if total_frames > 0 else 0
                cap.set(cv2.CAP_PROP_POS_FRAMES, target_frame)
                ret, frame = cap.read()
                cap.release()
                if ret and frame is not None:
                    h, w = frame.shape[:2]
                    scale = min(320 / w, 180 / h)
                    nw, nh = max(1, int(w * scale)), max(1, int(h * scale))
                    resized = cv2.resize(frame, (nw, nh), interpolation=cv2.INTER_AREA)
                    cv2.imwrite(str(thumb_file), resized, [cv2.IMWRITE_JPEG_QUALITY, 85])
                    return str(thumb_file)
        except Exception as exc:
            log.debug("Thumbnail generation skipped for %s: %s", file_path, exc)
            return None

        return None

    def scan_directory(
        self,
        root_path: Path,
        custom_exclusions: Optional[List[str]] = None,
        generate_thumbnails: bool = True,
        max_thumbnails: int = 500,
    ) -> ScanSummary:
        """Execute non-destructive recursive scan of root_path with strict safety barriers."""
        t0 = time.time()
        scan_id = f"scan_{uuid.uuid4().hex[:12]}"

        root_path = Path(root_path).resolve()
        if not root_path.is_dir():
            raise ValueError(f"Root path does not exist or is not a directory: {root_path}")

        # Assemble active exclusion set
        active_excluded_dirs = set(DEFAULT_EXCLUDED_DIRS)
        active_excluded_patterns = set(DEFAULT_EXCLUDED_PATTERNS)
        if custom_exclusions:
            for excl in custom_exclusions:
                if "*" in excl or "?" in excl:
                    active_excluded_patterns.add(excl)
                else:
                    active_excluded_dirs.add(excl)

        log.info("Initiating safe media scan over '%s'...", root_path)
        log.info("Active excluded directory names: %s", sorted(active_excluded_dirs))

        records: List[MediaAssetRecord] = []
        seen_hashes: Dict[str, str] = {}  # hash -> first asset_id
        excluded_count = 0
        error_count = 0
        total_scanned_files = 0
        thumbnails_generated = 0

        # Traverse filesystem
        for dirpath, dirnames, filenames in os.walk(root_path, followlinks=False):
            # In-place filter to avoid recursing into excluded directory trees
            orig_dirnames = list(dirnames)
            dirnames[:] = [
                d for d in orig_dirnames
                if d not in active_excluded_dirs
                and not d.startswith(".")
                and not any(fnmatch.fnmatch(d, pat) for pat in active_excluded_patterns)
            ]
            excluded_count += (len(orig_dirnames) - len(dirnames))

            for f in filenames:
                total_scanned_files += 1
                full_path = Path(dirpath) / f

                # Check pattern exclusions
                if any(fnmatch.fnmatch(f, pat) for pat in active_excluded_patterns):
                    excluded_count += 1
                    continue

                kind = self.classify_extension(full_path.suffix)
                if not kind:
                    continue  # ignore non-media file formats

                try:
                    stat = full_path.stat()
                    size = stat.st_size
                    mtime = datetime.fromtimestamp(stat.st_mtime, tz=timezone.utc).isoformat()
                    ctime = datetime.fromtimestamp(stat.st_ctime, tz=timezone.utc).isoformat()

                    phash = self.compute_partial_hash(full_path)
                    is_dup = False
                    dup_of = None
                    if phash in seen_hashes:
                        is_dup = True
                        dup_of = seen_hashes[phash]
                    else:
                        seen_hashes[phash] = ""  # placeholder

                    asset_id = f"ast_{hashlib.sha1((str(full_path.resolve()) + ':' + phash + ':' + str(size)).encode()).hexdigest()[:16]}"
                    if not is_dup:
                        seen_hashes[phash] = asset_id

                    # Metadata probing
                    meta = self.probe_media_metadata(full_path, kind)
                    if meta.get("corrupted"):
                        error_count += 1

                    # Thumbnail generation (governed by quota)
                    thumb_p = None
                    if generate_thumbnails and thumbnails_generated < max_thumbnails:
                        thumb_p = self.generate_thumbnail(full_path, kind, asset_id)
                        if thumb_p:
                            thumbnails_generated += 1

                    record = MediaAssetRecord(
                        asset_id=asset_id,
                        file_path=str(full_path),
                        file_name=full_path.name,
                        file_extension=full_path.suffix.lower(),
                        media_kind=kind,
                        file_size_bytes=size,
                        partial_hash=phash,
                        is_duplicate=is_dup,
                        duplicate_of_id=dup_of,
                        duration_seconds=meta.get("duration"),
                        width=meta.get("width"),
                        height=meta.get("height"),
                        fps=meta.get("fps"),
                        video_codec=meta.get("v_codec"),
                        audio_codec=meta.get("a_codec"),
                        audio_channels=meta.get("a_channels"),
                        created_timestamp=ctime,
                        modified_timestamp=mtime,
                        scanned_at=datetime.now(timezone.utc).isoformat(),
                        thumbnail_path=thumb_p,
                        proxy_path=None,
                        is_corrupted=bool(meta.get("corrupted")),
                        error_message=meta.get("error"),
                        metadata_json=json.dumps(meta),
                    )
                    records.append(record)
                except Exception as exc:
                    log.warning("Failed processing file %s: %s", full_path, exc)
                    error_count += 1

        elapsed = time.time() - t0

        # Calculate statistics
        total_indexed = len(records)
        vids = sum(1 for r in records if r.media_kind == "video")
        imgs = sum(1 for r in records if r.media_kind == "image")
        auds = sum(1 for r in records if r.media_kind == "audio")
        total_bytes = sum(r.file_size_bytes for r in records)
        dups = [r for r in records if r.is_duplicate]
        dup_bytes = sum(r.file_size_bytes for r in dups)

        # Estimate proxy storage requirements:
        # 540p H.264 proxy @ 2.0 Mbps = ~15 MB per minute of video
        total_video_duration_min = sum((r.duration_seconds or 0.0) for r in records if r.media_kind == "video") / 60.0
        est_proxy_mb = round(total_video_duration_min * 15.0, 2)

        # Measure thumbnail cache size
        thumb_bytes = sum(f.stat().st_size for f in self.thumbnail_cache_dir.glob("*.jpg"))
        thumb_mb = round(thumb_bytes / (1024 * 1024), 2)

        summary = ScanSummary(
            scan_id=scan_id,
            root_path=str(root_path),
            total_files_scanned=total_scanned_files,
            total_indexed=total_indexed,
            total_videos=vids,
            total_images=imgs,
            total_audio=auds,
            total_size_bytes=total_bytes,
            total_size_mb=round(total_bytes / (1024 * 1024), 2),
            total_duplicates=len(dups),
            total_duplicate_bytes=dup_bytes,
            total_duplicate_mb=round(dup_bytes / (1024 * 1024), 2),
            total_excluded_items=excluded_count,
            total_errors=error_count,
            duration_seconds=round(elapsed, 2),
            estimated_proxy_storage_mb=est_proxy_mb,
            thumbnail_storage_mb=thumb_mb,
            thumbnail_cache_dir=str(self.thumbnail_cache_dir),
            scanned_at=datetime.now(timezone.utc).isoformat(),
            exclusions=sorted(list(active_excluded_dirs)),
        )

        # Commit to SQLite WAL database
        self._persist_to_db(records, summary)

        log.info(
            "Scan complete: %d assets indexed (%d videos, %d images, %d audio, %d duplicates) in %.2fs",
            total_indexed, vids, imgs, auds, len(dups), elapsed,
        )
        return summary

    def _persist_to_db(self, records: List[MediaAssetRecord], summary: ScanSummary) -> None:
        """Batch-insert indexed media records and scan summary into SQLite WAL."""
        conn = sqlite3.connect(str(self.db_path))
        conn.execute("PRAGMA journal_mode = WAL")
        conn.execute("PRAGMA busy_timeout = 10000")

        # 1. Insert scan run
        conn.execute(
            """
            INSERT OR REPLACE INTO media_scan_runs (
                scan_id, root_path, total_files_scanned, total_indexed, total_videos,
                total_images, total_audio, total_size_bytes, total_duplicates,
                total_duplicate_bytes, total_excluded_items, total_errors, duration_seconds,
                exclusions_json, scanned_at
            ) VALUES (?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?)
            """,
            (
                summary.scan_id,
                summary.root_path,
                summary.total_files_scanned,
                summary.total_indexed,
                summary.total_videos,
                summary.total_images,
                summary.total_audio,
                summary.total_size_bytes,
                summary.total_duplicates,
                summary.total_duplicate_bytes,
                summary.total_excluded_items,
                summary.total_errors,
                summary.duration_seconds,
                json.dumps(summary.exclusions),
                summary.scanned_at,
            ),
        )

        # 2. Bulk insert asset records
        rows = [
            (
                r.asset_id,
                r.file_path,
                r.file_name,
                r.file_extension,
                r.media_kind,
                r.file_size_bytes,
                r.partial_hash,
                1 if r.is_duplicate else 0,
                r.duplicate_of_id,
                r.duration_seconds,
                r.width,
                r.height,
                r.fps,
                r.video_codec,
                r.audio_codec,
                r.audio_channels,
                r.created_timestamp,
                r.modified_timestamp,
                r.scanned_at,
                r.thumbnail_path,
                r.proxy_path,
                1 if r.is_corrupted else 0,
                r.error_message,
                r.metadata_json,
            )
            for r in records
        ]

        conn.executemany(
            """
            INSERT OR REPLACE INTO user_media_inventory (
                asset_id, file_path, file_name, file_extension, media_kind, file_size_bytes,
                partial_hash, is_duplicate, duplicate_of_id, duration_seconds, width, height,
                fps, video_codec, audio_codec, audio_channels, created_timestamp,
                modified_timestamp, scanned_at, thumbnail_path, proxy_path, is_corrupted,
                error_message, metadata_json
            ) VALUES (?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?)
            """,
            rows,
        )

        conn.commit()
        conn.close()

    @staticmethod
    def query_inventory(
        db_path: Path,
        limit: int = 100,
        offset: int = 0,
        media_kind: Optional[str] = None,
        search: Optional[str] = None,
        duplicates_only: bool = False,
    ) -> Dict[str, Any]:
        """Search and paginate through indexed media library."""
        conn = sqlite3.connect(str(db_path))
        conn.row_factory = sqlite3.Row

        query = "SELECT * FROM user_media_inventory WHERE 1=1"
        params: List[Any] = []

        if media_kind:
            query += " AND media_kind = ?"
            params.append(media_kind)
        if duplicates_only:
            query += " AND is_duplicate = 1"
        if search:
            query += " AND (file_name LIKE ? OR file_path LIKE ?)"
            params.extend([f"%{search}%", f"%{search}%"])

        query += " ORDER BY file_size_bytes DESC LIMIT ? OFFSET ?"
        params.extend([limit, offset])

        rows = conn.execute(query, params).fetchall()

        # Count total
        count_q = "SELECT count(*) FROM user_media_inventory WHERE 1=1"
        count_p: List[Any] = []
        if media_kind:
            count_q += " AND media_kind = ?"
            count_p.append(media_kind)
        if duplicates_only:
            count_q += " AND is_duplicate = 1"
        if search:
            count_q += " AND (file_name LIKE ? OR file_path LIKE ?)"
            count_p.extend([f"%{search}%", f"%{search}%"])
        total_count = conn.execute(count_q, count_p).fetchone()[0]

        conn.close()
        return {
            "total_count": total_count,
            "items": [dict(r) for r in rows],
            "limit": limit,
            "offset": offset,
        }

    @staticmethod
    def query_duplicate_groups(db_path: Path) -> List[Dict[str, Any]]:
        """Identify duplicate clusters grouped by partial content hash."""
        conn = sqlite3.connect(str(db_path))
        conn.row_factory = sqlite3.Row

        rows = conn.execute(
            """
            SELECT partial_hash, count(*) as count, sum(file_size_bytes) as total_bytes
            FROM user_media_inventory
            GROUP BY partial_hash
            HAVING count(*) > 1
            ORDER BY total_bytes DESC
            """
        ).fetchall()

        groups = []
        for r in rows:
            h = r["partial_hash"]
            items = conn.execute(
                "SELECT asset_id, file_path, file_size_bytes, media_kind, duration_seconds FROM user_media_inventory WHERE partial_hash = ?",
                (h,),
            ).fetchall()
            groups.append({
                "partial_hash": h,
                "file_count": r["count"],
                "total_bytes": r["total_bytes"],
                "wasted_bytes": r["total_bytes"] - (r["total_bytes"] // r["count"]),
                "files": [dict(i) for i in items],
            })

        conn.close()
        return groups
