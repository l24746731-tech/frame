import os
import sys
import json
import sqlite3
import subprocess

report = {}

# 1. Process and Ports
netstat = subprocess.getoutput("netstat -ano -p tcp")
ports_of_interest = ["8484", "8188", "11434", "8777"]
report["listeners"] = []
for line in netstat.splitlines():
    if "LISTENING" in line:
        parts = line.split()
        if len(parts) >= 5:
            proto, local_addr, foreign_addr, state, pid = parts[0], parts[1], parts[2], parts[3], parts[4]
            port = local_addr.split(":")[-1]
            if port in ports_of_interest:
                report["listeners"].append({"port": port, "local": local_addr, "pid": pid})

# 2. Check duplicate processes
procs = subprocess.getoutput('powershell -Command "Get-CimInstance Win32_Process | Select-Object ProcessId, ParentProcessId, Name, CommandLine, WorkingSet64 | ConvertTo-Json"')
try:
    proc_list = json.loads(procs)
    relevant = []
    for p in proc_list:
        name = p.get("Name", "")
        cmd = p.get("CommandLine", "") or ""
        if any(x in cmd.lower() or x in name.lower() for x in ["ollama", "comfy", "studio_server", "aidirector", "davinci-resolve-mcp", "obscura", "nexus", "frame_studio"]):
            relevant.append({
                "pid": p.get("ProcessId"),
                "ppid": p.get("ParentProcessId"),
                "name": name,
                "cmd": cmd,
                "ram_mb": round((p.get("WorkingSet64") or 0) / (1024*1024), 2)
            })
    report["relevant_processes"] = relevant
except Exception as e:
    report["proc_err"] = str(e)

# 3. Database details
db_path = r"C:\davinci ai\_VideoProductionStudio\_StudioEngine\workspace\AI_Director\media_memory.sqlite3"
conn = sqlite3.connect(f"file:{db_path}?mode=ro", uri=True)
cur = conn.cursor()

cur.execute("SELECT count(*) FROM segments")
report["total_segments"] = cur.fetchone()[0]

cur.execute("SELECT count(*) FROM semantic_annotations")
report["total_semantic_annotations"] = cur.fetchone()[0]

cur.execute("SELECT count(*) FROM technical_features")
report["total_technical_features"] = cur.fetchone()[0]

cur.execute("SELECT count(*) FROM transcripts")
report["total_transcripts"] = cur.fetchone()[0]

cur.execute("SELECT count(*) FROM frames")
report["total_frames"] = cur.fetchone()[0]

# Check segments without annotations
cur.execute("""
    SELECT s.id, a.file_name, s.start, s.end 
    FROM segments s 
    JOIN assets a ON s.asset_id = a.id 
    LEFT JOIN semantic_annotations sa ON s.id = sa.segment_id 
    WHERE sa.segment_id IS NULL
""")
missing_annotations = cur.fetchall()
report["segments_missing_annotations_count"] = len(missing_annotations)
report["segments_missing_annotations_sample"] = missing_annotations[:10]

conn.close()

# 4. Find startup scripts and configs
engine_path = r"C:\davinci ai\_VideoProductionStudio\_StudioEngine"
scripts = []
for root, dirs, files in os.walk(engine_path):
    for f in files:
        if f.endswith((".bat", ".ps1", ".sh", ".py", ".yaml", ".json", ".toml")):
            if any(k in f.lower() for k in ["start", "run", "launch", "serve", "config", "director"]):
                scripts.append(os.path.join(root, f))
report["startup_candidates"] = scripts[:30]

print(json.dumps(report, indent=2))
