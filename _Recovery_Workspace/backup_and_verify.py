import os
import sys
import shutil
import hashlib
import sqlite3
import json

src_dir = r"C:\davinci ai\_VideoProductionStudio\_StudioEngine\workspace\AI_Director"
dst_dir = r"C:\davinci ai\_VideoProductionStudio\_Recovery_Workspace\database_backup_20261118"
os.makedirs(dst_dir, exist_ok=True)

db_files = ["media_memory.sqlite3", "media_memory.sqlite3-wal", "media_memory.sqlite3-shm"]
manifest = {"timestamp": "2026-11-18", "files": {}, "integrity": {}, "table_counts": {}}

print(f"=== STEP 1: Copying raw database files to {dst_dir} ===")
for f in db_files:
    s = os.path.join(src_dir, f)
    d = os.path.join(dst_dir, f)
    if os.path.exists(s):
        shutil.copy2(s, d)
        size = os.path.getsize(d)
        sha = hashlib.sha256(open(d, 'rb').read()).hexdigest()
        manifest["files"][f] = {"size": size, "sha256": sha}
        print(f"  Copied {f}: {size} bytes, SHA256={sha[:16]}...")
    else:
        print(f"  Note: {f} does not exist at source.")

print("\n=== STEP 2: Creating consolidated checkpointed backup via SQLite Backup API ===")
consolidated_path = os.path.join(dst_dir, "media_memory_consolidated.sqlite3")
src_conn = sqlite3.connect(f"file:{os.path.join(src_dir, 'media_memory.sqlite3')}?mode=ro", uri=True)
dst_conn = sqlite3.connect(consolidated_path)
with dst_conn:
    src_conn.backup(dst_conn)
dst_conn.close()
src_conn.close()

consolidated_size = os.path.getsize(consolidated_path)
consolidated_sha = hashlib.sha256(open(consolidated_path, 'rb').read()).hexdigest()
manifest["files"]["media_memory_consolidated.sqlite3"] = {"size": consolidated_size, "sha256": consolidated_sha}
print(f"  Consolidated backup created: {consolidated_size} bytes, SHA256={consolidated_sha[:16]}...")

print("\n=== STEP 3: Verifying backup integrity on consolidated database ===")
check_conn = sqlite3.connect(f"file:{consolidated_path}?mode=ro", uri=True)
cur = check_conn.cursor()

integrity = cur.execute("PRAGMA integrity_check;").fetchall()
manifest["integrity"]["check_result"] = [r[0] for r in integrity]
print(f"  PRAGMA integrity_check result: {manifest['integrity']['check_result']}")

tables = [r[0] for r in cur.execute("SELECT name FROM sqlite_master WHERE type='table'").fetchall()]
print(f"  Tables found: {len(tables)}")

critical_tables = ["projects", "assets", "segments", "frames", "transcripts", "technical_features", "semantic_annotations", "embeddings"]
for t in critical_tables:
    cnt = cur.execute(f"SELECT count(*) FROM {t}").fetchone()[0]
    manifest["table_counts"][t] = cnt
    print(f"  Table '{t}': {cnt} rows")

check_conn.close()

manifest_path = os.path.join(dst_dir, "BACKUP_MANIFEST.json")
with open(manifest_path, 'w', encoding='utf-8') as mf:
    json.dump(manifest, mf, indent=2)

print(f"\nManifest saved to {manifest_path}")
print("=== BACKUP AND VERIFICATION COMPLETED SUCCESSFULLY ===")
