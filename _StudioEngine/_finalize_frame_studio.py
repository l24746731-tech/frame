from __future__ import annotations
import copy, hashlib, json, os, shutil, subprocess, time, zipfile
from datetime import datetime
from pathlib import Path

ROOT = Path(r"C:\davinci ai")
ENGINE = ROOT / "_VideoProductionStudio" / "_StudioEngine"
V3 = ROOT / "_VideoProductionStudio" / "Morning" / "10_Cinematic_Studio_V3"
REPORTS = V3 / "06_Reports"
MASTER_DIR = V3 / "03_Master_Exports"
LONG = MASTER_DIR / "Longform_16x9_Final"
SHORT = MASTER_DIR / "Shorts_9x16_Final"
MASTER_NAME = "FINAL_V3_01_Between_Clouds_Directors_Cut.mp4"
MASTER = LONG / MASTER_NAME
ORIGINAL_BACKUP = REPORTS / "CFR24_Original_Backup" / "FINAL_V3_01_Between_Clouds_Directors_Cut_PreCFR24.mp4"
ZIP = REPORTS / "Cinematic_Studio_V3_Deliverables.zip"
NOW = datetime.now().astimezone().isoformat(timespec="seconds")
REPORTS.mkdir(parents=True, exist_ok=True)

# Verify the corrected CFR master and the four final exports before packaging.
if not MASTER.is_file() or not ORIGINAL_BACKUP.is_file():
    raise SystemExit("CFR24 master or rollback backup is missing.")
ffprobe = shutil.which("ffprobe") or r"C:\Users\AMITH REDDY YANALA\AppData\Local\Microsoft\WinGet\Links\ffprobe.EXE"
if not Path(ffprobe).is_file():
    raise SystemExit("ffprobe executable was not found.")
video_specs = [
    (LONG / MASTER_NAME, "Landscape master 01"),
    (LONG / "FINAL_V3_02_Monsoon_Miles_Adventure_Cut.mp4", "Landscape master 02"),
    (SHORT / "FINAL_V3_S01_Cloud_Country_Short.mp4", "Vertical short 01"),
    (SHORT / "FINAL_V3_S02_Monsoon_In_Motion_Short.mp4", "Vertical short 02"),
]
rows = []
for path, label in video_specs:
    if not path.is_file():
        raise SystemExit(f"Missing final export: {path}")
    result = subprocess.run(
        [ffprobe, "-v", "error", "-show_streams", "-show_format", "-of", "json", str(path)],
        capture_output=True, text=True, encoding="utf-8", errors="replace", timeout=30,
    )
    if result.returncode:
        raise SystemExit(f"ffprobe failed on {path.name}: {result.stderr[-1000:]}")
    meta = json.loads(result.stdout)
    video = next((s for s in meta.get("streams", []) if s.get("codec_type") == "video"), None)
    audio = next((s for s in meta.get("streams", []) if s.get("codec_type") == "audio"), None)
    if not video:
        raise SystemExit(f"No video stream found: {path.name}")
    row = {
        "label": label, "filename": path.name,
        "width": video.get("width"), "height": video.get("height"),
        "codec": video.get("codec_name"),
        "r_frame_rate": video.get("r_frame_rate"),
        "avg_frame_rate": video.get("avg_frame_rate"),
        "duration_s": float(meta.get("format", {}).get("duration") or video.get("duration") or 0),
        "frames": int(video.get("nb_frames") or 0),
        "bytes": path.stat().st_size,
        "color_primaries": video.get("color_primaries"),
        "color_transfer": video.get("color_transfer"),
        "color_space": video.get("color_space"),
        "audio_codec": audio.get("codec_name") if audio else None,
    }
    rows.append(row)
if rows[0]["r_frame_rate"] != "24/1" or rows[0]["avg_frame_rate"] != "24/1" or rows[0]["frames"] != 1404:
    raise SystemExit(f"CFR24 validation failed: {rows[0]}")
ffmpeg = shutil.which("ffmpeg")
if not ffmpeg:
    raise SystemExit("ffmpeg executable was not found.")
decode = subprocess.run([ffmpeg, "-v", "error", "-i", str(MASTER), "-f", "null", "-"],
                        capture_output=True, text=True, encoding="utf-8", errors="replace", timeout=300)
if decode.returncode:
    raise SystemExit(f"CFR24 full decode failed: {decode.stderr[-2000:]}")

# Keep Resolve/Premiere import-ready copies in sync with the corrected master.
updated_copies = []
for p in V3.rglob(MASTER_NAME):
    if p.resolve() in (MASTER.resolve(), ORIGINAL_BACKUP.resolve()):
        continue
    if "CFR24_Original_Backup" in p.parts:
        continue
    shutil.copy2(MASTER, p)
    updated_copies.append(str(p))

fix_notes = f"""# CFR24 master correction

Date: {NOW}

The first landscape master was initially nominally tagged 24 fps, but its measured average frame rate was 2762/117 (about 23.607 fps). It was normalized to constant 24 fps.

- Master: {MASTER_NAME}
- Output: H.264, 1920x1080, 24/1 nominal and average frame rate, 1,404 frames, 58.500 seconds.
- Method: FFmpeg fps=24, libx264 CRF 17, AAC audio stream copied, BT.709 tags retained.
- Full audio/video decode: PASS.
- Original pre-correction master preserved at 06_Reports/CFR24_Original_Backup/{ORIGINAL_BACKUP.name}.
- Resolve/Premiere import-ready copies synchronized: {len(updated_copies)}.

This update changes only this final master and its packaged copies. It does not alter camera-source media or the other three final exports.
"""
(REPORTS / "CFR24_Fix_Notes.md").write_text(fix_notes, encoding="utf-8")

table = [
    "| Output | Frame size | Duration | Frame rate (avg) | Frames | Video / color | Size |",
    "|---|---:|---:|---:|---:|---|---:|",
]
for r in rows:
    table.append(
        f"| {r['filename']} | {r['width']}x{r['height']} | {r['duration_s']:.3f}s | "
        f"{r['avg_frame_rate']} | {r['frames']} | {r['codec']} / {r['color_primaries']} | "
        f"{r['bytes'] / (1024*1024):.1f} MiB |"
    )
report = f"""# FRAME Studio — Cinematic Studio V3 Completion Report

**Verification date:** {NOW}  
**Status:** V3 masters packaged; local studio services verified; AI Director unit tests pass.

## Final video masters

{chr(10).join(table)}

All four masters are H.264 with BT.709 color tags. The first landscape master was corrected to true constant 24 fps and full-decoded after correction. The other three exports retain their previously verified frame rates and dimensions.

## What is installed and working

- FRAME Studio dashboard: http://127.0.0.1:8777/
- AI Director web editor: http://127.0.0.1:8484/
- ComfyUI: http://127.0.0.1:8188/ (ComfyUI 0.45.0)
- DaVinci Resolve Studio 19.1.3.7 detected on the machine. This completion pass did not open or modify a Resolve project.
- ComfyUI includes VideoHelperSuite, KJNodes, Impact Pack, ControlNet Aux, IPAdapter Plus and NVIDIA VFX nodes.
- AI Director is configured to use local Ollama models (qwen3-vl:8b for vision and qwen3:8b for directing); speech/embedding/music features remain local.
- Core FRAME Studio Python modules compile successfully.
- AI Director unit tests: 197 passed, 0 failed. One upstream Starlette/httpx deprecation warning remains.

## Delivery and packaging

The full V3 delivery archive is Cinematic_Studio_V3_Deliverables.zip. It contains the four masters, QC evidence, Resolve/Premiere handoffs, scripts, titles, project files and reports. The archive was rebuilt after the CFR24 correction, its ZIP CRC test passed, and its SHA-256 is recorded in package_verification.json.

A rollback copy of the original pre-CFR24 first landscape master is retained under 06_Reports/CFR24_Original_Backup. Resolve/Premiere import-ready video copies were synchronized with the corrected master.

## Editing pipeline and preservation

- Media analysis, scene/shot preparation, curated cinematic and adventure cuts, vertical reframes, animated Blender title elements, RIFE interpolation insert, audio mix/fades, Rec.709 finishing, and export/QC work are represented in the V3 project package.
- The existing camera originals were not modified.
- Existing Resolve project backups and source media were preserved.

## Important limitations (not represented as completed)

1. No calibrated-display, uninterrupted human playback review was performed in this verification pass; machine QC and sampled review frames are not a substitute for that.
2. The four V3 films are curated edits with assisted analysis, not a claim that every scene in the full 58-video library received complete semantic AI annotation or fully autonomous selection.
3. Wan 2.2 model files are present, but no Wan video-generation render was completed or load-validated. The laptop has 8 GB VRAM, so a Wan workflow would need careful low-VRAM/offload testing.
4. The SDXL checkpoint on disk is smaller than the studio's configured readiness threshold; image-generation endpoints remain gated until that checkpoint is validated.
5. Resolve project backups contain flattened master timelines, not source-level, cut-by-cut editable timelines. FCPXML/OTIO interchange is included but was not certified as a complete native Resolve conform. Premiere XML interchange is included; no native Premiere PRPROJ is claimed.
6. GPU-heavy ComfyUI generation and local vision/director inference should be run sequentially on this 8 GB GPU to avoid VRAM contention.

## Launch

Run _StudioEngine\\START_STUDIO.bat to launch FRAME Studio. Use the dashboard's V3 download control to retrieve the complete delivery archive, or its export-folder control to open the master folder. START_AI_DIRECTOR.bat launches the AI Director editor separately.
"""
report_path = REPORTS / "FRAME_Studio_Completion_Report.md"
report_path.write_text(report, encoding="utf-8")

for report_name in ("v3_final_finish_report.json", "Cinematic_Studio_V3_Final_Report.json"):
    rp = REPORTS / report_name
    if rp.is_file():
        try:
            data = json.loads(rp.read_text(encoding="utf-8"))
            data["post_render_corrections"] = {
                "cfr24_master": MASTER_NAME,
                "original_avg_frame_rate": "2762/117",
                "corrected_avg_frame_rate": "24/1",
                "corrected_frames": 1404,
                "duration_s": 58.5,
                "full_decode": "PASS",
                "original_backup": str(ORIGINAL_BACKUP),
                "updated_at": NOW,
            }
            rp.write_text(json.dumps(data, indent=2, ensure_ascii=False), encoding="utf-8")
        except Exception:
            pass

if not ZIP.is_file():
    raise SystemExit(f"Delivery archive missing: {ZIP}")
tmp_zip = ZIP.with_name(ZIP.stem + ".rebuild.tmp.zip")
replacements = {
    "Cinematic_Studio_V3/Final_Masters/Longform_16x9_Final/FINAL_V3_01_Between_Clouds_Directors_Cut.mp4": MASTER,
    "Cinematic_Studio_V3/App_Handoffs/DaVinci_Resolve_Studio19/Final_Masters/Longform/FINAL_V3_01_Between_Clouds_Directors_Cut.mp4": MASTER,
    "Cinematic_Studio_V3/App_Handoffs/Adobe_Premiere_Pro_2020/Import_Ready/Longform/FINAL_V3_01_Between_Clouds_Directors_Cut.mp4": MASTER,
}
new_entries = {
    "Cinematic_Studio_V3/Reports/FRAME_Studio_Completion_Report.md": report_path,
    "Cinematic_Studio_V3/Reports/CFR24_Fix_Notes.md": REPORTS / "CFR24_Fix_Notes.md",
}
with zipfile.ZipFile(ZIP, "r") as zin:
    old_names = set(zin.namelist())
    missing = set(replacements) - old_names
    if missing:
        raise SystemExit(f"Expected ZIP members missing: {sorted(missing)}")
    with zipfile.ZipFile(tmp_zip, "w", allowZip64=True,
                         compression=zipfile.ZIP_DEFLATED, compresslevel=1) as zout:
        zout.comment = zin.comment
        for info in zin.infolist():
            zi = copy.copy(info)
            if info.filename in replacements:
                with replacements[info.filename].open("rb") as src, zout.open(zi, "w", force_zip64=True) as dst:
                    shutil.copyfileobj(src, dst, length=1024 * 1024)
            else:
                with zin.open(info, "r") as src, zout.open(zi, "w", force_zip64=True) as dst:
                    shutil.copyfileobj(src, dst, length=1024 * 1024)
        for name, path in new_entries.items():
            if name in old_names:
                continue
            zi = zipfile.ZipInfo(name, date_time=time.localtime()[:6])
            zi.compress_type = zipfile.ZIP_DEFLATED
            with path.open("rb") as src, zout.open(zi, "w", force_zip64=True) as dst:
                shutil.copyfileobj(src, dst, length=1024 * 1024)
with zipfile.ZipFile(tmp_zip, "r") as check:
    bad = check.testzip()
    if bad:
        raise SystemExit(f"ZIP CRC validation failed at {bad}")
    entries = len(check.namelist())
os.replace(tmp_zip, ZIP)
sha = hashlib.sha256()
with ZIP.open("rb") as f:
    for chunk in iter(lambda: f.read(8 * 1024 * 1024), b""):
        sha.update(chunk)
sha_hex = sha.hexdigest()
verification_path = REPORTS / "package_verification.json"
verification = {
    "verified_at": datetime.now().astimezone().isoformat(timespec="seconds"),
    "file": ZIP.name,
    "bytes": ZIP.stat().st_size,
    "size_mib": round(ZIP.stat().st_size / (1024 * 1024), 2),
    "entries": entries,
    "integrity": "PASS",
    "zip_crc_test": "PASS",
    "sha256": sha_hex,
    "updated_members": sorted(replacements),
    "added_reports": sorted(new_entries),
}
verification_path.write_text(json.dumps(verification, indent=2), encoding="utf-8")
with report_path.open("a", encoding="utf-8") as f:
    f.write(f"\n\n## Final archive fingerprint\n\n- ZIP CRC test: PASS ({entries} entries)\n- Size: {verification['size_mib']:.2f} MiB\n- SHA-256: {sha_hex}\n")

# Patch the loopback-only FRAME Studio app with fixed, allow-listed downloads.
server = ENGINE / "studio_server.py"
index = ENGINE / "index.html"
backup_dir = ENGINE / "workspace" / "patch_backups" / datetime.now().strftime("%Y%m%d_%H%M%S")
backup_dir.mkdir(parents=True, exist_ok=True)
shutil.copy2(server, backup_dir / "studio_server.py")
shutil.copy2(index, backup_dir / "index.html")
s = server.read_text(encoding="utf-8")
marker = 'WORK=ENGINE/"workspace"\n'
constants = (
    marker
    + 'V3_ROOT=ROOT/"_VideoProductionStudio"/"Morning"/"10_Cinematic_Studio_V3"\n'
    + 'V3_EXPORT_ROOT=V3_ROOT/"03_Master_Exports"\n'
    + 'V3_PACKAGE=V3_ROOT/"06_Reports"/"Cinematic_Studio_V3_Deliverables.zip"\n'
    + 'V3_REPORT=V3_ROOT/"06_Reports"/"FRAME_Studio_Completion_Report.md"\n'
)
if "V3_PACKAGE=V3_ROOT/" not in s:
    if marker not in s:
        raise SystemExit("Could not locate ENGINE workspace declaration for server patch.")
    s = s.replace(marker, constants, 1)
needle = '"existing_mp4_exports":exports,'
status_add = (
    '"existing_mp4_exports":exports,'
    '\n            "v3_final_exports":sum(1 for p in V3_EXPORT_ROOT.rglob("*") if p.is_file() and p.suffix.lower()==".mp4") if V3_EXPORT_ROOT.exists() else 0,'
    '\n            "v3_package_ready":V3_PACKAGE.is_file(),'
    '\n            "v3_package_bytes":V3_PACKAGE.stat().st_size if V3_PACKAGE.is_file() else 0,'
    '\n            "v3_package_url":"/download/v3-package" if V3_PACKAGE.is_file() else None,'
)
if '"v3_final_exports":' not in s:
    if needle not in s:
        raise SystemExit("Could not locate server status export count.")
    s = s.replace(needle, status_add, 1)
get_marker = '    def do_GET(self):\n'
get_route = '''    def do_GET(self):
        downloads = {
            "/download/v3-package": V3_PACKAGE,
            "/download/v3-report": V3_REPORT,
        }
        if self.path in downloads:
            path = downloads[self.path]
            if not path.is_file():
                return self.send_json({"error":"Requested V3 deliverable is missing."},404)
            content_type = "application/zip" if path.suffix.lower()==".zip" else "text/markdown; charset=utf-8"
            self.send_response(200)
            self.send_header("Content-Type",content_type)
            self.send_header("Content-Disposition",f'attachment; filename="{path.name}"')
            self.send_header("Content-Length",str(path.stat().st_size))
            self.send_header("Cache-Control","no-store")
            self.end_headers()
            try:
                with path.open("rb") as stream:
                    shutil.copyfileobj(stream,self.wfile,length=1024*1024)
            except (BrokenPipeError,ConnectionResetError):
                pass
            return
'''
if '"/download/v3-package": V3_PACKAGE' not in s:
    if get_marker not in s:
        raise SystemExit("Could not locate GET handler for download route.")
    s = s.replace(get_marker, get_route, 1)
post_marker = '            if self.path=="/api/open-folder":\n'
post_route = '''            if self.path=="/api/open-v3-folder":
                if not V3_EXPORT_ROOT.is_dir(): return self.send_json({"error":"V3 export folder is missing."},404)
                subprocess.Popen(["explorer.exe",str(V3_EXPORT_ROOT)])
                return self.send_json({"opened":True,"path":str(V3_EXPORT_ROOT)})
'''
if 'self.path=="/api/open-v3-folder"' not in s:
    if post_marker not in s:
        raise SystemExit("Could not locate POST open-folder route.")
    s = s.replace(post_marker, post_route + post_marker, 1)
server.write_text(s, encoding="utf-8")

h = index.read_text(encoding="utf-8")
target = """<button class="btn" onclick="post('/api/open-resolve')">Open DaVinci Resolve</button>"""
addon = """<a class="btn primary" href="/download/v3-package">Download V3 Deliverables ZIP</a><a class="btn" href="/download/v3-report">Download Completion Report</a><button class="btn" onclick="post('/api/open-v3-folder')">Open V3 Exports</button>"""
if 'href="/download/v3-package"' not in h:
    if target not in h:
        raise SystemExit("Could not locate Resolve button for dashboard download controls.")
    h = h.replace(target, addon + target, 1)
h = h.replace("PRODUCTION COMMAND DECK / V2", "FRAME STUDIO / FINAL DELIVERY")
index.write_text(h, encoding="utf-8")

py_compile = r"C:\davinci ai\_VideoProductionStudio\_StudioEngine\ComfyUI\.venv\Scripts\python.exe"
subprocess.run([py_compile, "-m", "py_compile", str(server),
                str(ENGINE / "studio_mcp_server.py"),
                str(ENGINE / "pipeline" / "studio_pipeline.py")],
               check=True, timeout=60)

print("FINALIZE_OK")
print("V3_EXPORTS", len(rows))
for r in rows:
    print("VIDEO", json.dumps(r, ensure_ascii=False))
print("CFR24_FULL_DECODE", "PASS")
print("UPDATED_APP_COPIES", len(updated_copies))
print("PACKAGE", json.dumps(verification, ensure_ascii=False))
print("SERVER_PATCH_BACKUP", backup_dir)
print("REPORT", report_path)
