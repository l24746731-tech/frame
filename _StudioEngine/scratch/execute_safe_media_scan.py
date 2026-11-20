"""Execution script for Phase 1: Safe Media Scanner over C:\davinci ai\."""

import json
import logging
import os
import sqlite3
import time
from pathlib import Path

logging.basicConfig(level=logging.INFO, format="%(asctime)s [%(levelname)s] %(message)s")
log = logging.getLogger("phase1_scan")

WORKSPACE = Path(r"C:\davinci ai\_VideoProductionStudio")
DB_PATH = WORKSPACE / "_StudioEngine" / "workspace" / "AI_Director" / "media_memory.sqlite3"
THUMBS_DIR = WORKSPACE / "_StudioEngine" / "workspace" / "AI_Director" / "cache" / "thumbnails"

from aidirector.studio.db import init_studio_db
from aidirector.studio.media_scanner import SafeMediaScanner


def main():
    log.info("Connecting to SQLite WAL database at %s...", DB_PATH)
    conn = sqlite3.connect(str(DB_PATH))
    init_studio_db(conn)
    conn.close()

    scanner = SafeMediaScanner(
        db_path=DB_PATH,
        thumbnail_cache_dir=THUMBS_DIR,
    )

    source_root = Path(r"C:\davinci ai")
    log.info("Starting safe recursive media scan of '%s'...", source_root)

    t0 = time.time()
    summary = scanner.scan_directory(
        root_path=source_root,
        generate_thumbnails=True,
        max_thumbnails=300,
    )
    scan_duration = time.time() - t0

    # Query duplicates and stats
    dup_groups = scanner.query_duplicate_groups(DB_PATH)
    
    # Calculate disk usage
    db_size_bytes = DB_PATH.stat().st_size if DB_PATH.is_file() else 0
    wal_size_bytes = (DB_PATH.parent / "media_memory.sqlite3-wal").stat().st_size if (DB_PATH.parent / "media_memory.sqlite3-wal").is_file() else 0
    thumb_size_bytes = sum(f.stat().st_size for f in THUMBS_DIR.glob("*.jpg"))

    report = {
        "phase": "Phase 1: Safe Media Scanner",
        "scan_id": summary.scan_id,
        "root_scanned": summary.root_path,
        "performance": {
            "duration_seconds": round(scan_duration, 2),
            "total_files_examined": summary.total_files_scanned,
        },
        "inventory_counts": {
            "total_indexed_media": summary.total_indexed,
            "videos": summary.total_videos,
            "images": summary.total_images,
            "audio": summary.total_audio,
            "total_media_size_mb": summary.total_size_mb,
            "total_media_size_gb": round(summary.total_size_bytes / (1024**3), 3),
        },
        "exclusion_statistics": {
            "total_excluded_items": summary.total_excluded_items,
            "strictly_excluded_directories": summary.exclusions,
        },
        "duplicate_analysis": {
            "total_duplicate_files": summary.total_duplicates,
            "total_duplicate_clusters": len(dup_groups),
            "duplicate_space_wasted_mb": summary.total_duplicate_mb,
            "top_duplicate_clusters": dup_groups[:5],
        },
        "storage_consumption": {
            "thumbnail_cache_bytes": thumb_size_bytes,
            "thumbnail_cache_mb": round(thumb_size_bytes / (1024**2), 2),
            "thumbnail_cache_dir": str(THUMBS_DIR),
            "database_size_mb": round((db_size_bytes + wal_size_bytes) / (1024**2), 2),
            "database_path": str(DB_PATH),
            "estimated_proxy_storage_mb": summary.estimated_proxy_storage_mb,
        },
        "health_and_errors": {
            "corrupted_or_error_files": summary.total_errors,
        },
        "output_locations": {
            "sqlite_table_inventory": "user_media_inventory",
            "sqlite_table_runs": "media_scan_runs",
            "thumbnail_cache": str(THUMBS_DIR),
        }
    }

    report_path = WORKSPACE / "_StudioEngine" / "scratch" / "phase1_media_scan_report.json"
    report_path.write_text(json.dumps(report, indent=2), encoding="utf-8")
    log.info("Phase 1 scan report saved to %s", report_path)
    print("\n" + "="*70)
    print("PHASE 1 SAFE MEDIA SCAN COMPLETED")
    print(json.dumps(report, indent=2))
    print("="*70 + "\n")


if __name__ == "__main__":
    main()
