import os
import sys
import json
import sqlite3

db_path = r"C:\davinci ai\_VideoProductionStudio\_StudioEngine\workspace\AI_Director\media_memory.sqlite3"
print(f"Checking database: {db_path}")
if not os.path.exists(db_path):
    print("Database file does not exist!")
    sys.exit(1)

conn = sqlite3.connect(f"file:{db_path}?mode=ro", uri=True)
cur = conn.cursor()

tables = [r[0] for r in cur.execute("SELECT name FROM sqlite_master WHERE type='table'").fetchall()]
print(f"Tables found ({len(tables)}): {tables}")

for t in tables:
    cnt = cur.execute(f"SELECT count(*) FROM {t}").fetchone()[0]
    print(f"\n--- Table: {t} (Count: {cnt}) ---")
    cols = [r[1] for r in cur.execute(f"PRAGMA table_info({t})").fetchall()]
    print(f"Columns: {cols}")
    rows = cur.execute(f"SELECT * FROM {t} LIMIT 3").fetchall()
    for row in rows:
        row_str = str(row)
        if len(row_str) > 200:
            row_str = row_str[:200] + "..."
        print(f"  Sample: {row_str}")

# Specific check for segments and vision analysis
print("\n=== DETAILED SEGMENT & VISION ANALYSIS ===")
for t in tables:
    cols = [r[1] for r in cur.execute(f"PRAGMA table_info({t})").fetchall()]
    if any(c in cols for c in ['vision_analysis', 'description', 'visual_summary', 'tags', 'metadata', 'status']):
        print(f"\nInspecting table {t} for vision fields:")
        cur.execute(f"SELECT * FROM {t} LIMIT 5")
        sample_rows = cur.fetchall()
        for r in sample_rows:
            d = dict(zip(cols, r))
            # print non-empty keys
            filtered = {k: v for k, v in d.items() if v is not None}
            print(json.dumps(filtered, default=str)[:300])

conn.close()
