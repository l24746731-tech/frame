from __future__ import annotations
import json, os, subprocess, time, urllib.request
from pathlib import Path

engine = Path(r"C:\davinci ai\_VideoProductionStudio\_StudioEngine")
server = engine / "studio_server.py"
old = '"v3_final_exports":sum(1 for p in V3_EXPORT_ROOT.rglob("*") if p.is_file() and p.suffix.lower()==".mp4") if V3_EXPORT_ROOT.exists() else 0,'
new = '"v3_final_exports":sum(1 for folder in (V3_EXPORT_ROOT/"Longform_16x9_Final",V3_EXPORT_ROOT/"Shorts_9x16_Final") for p in folder.glob("*.mp4") if p.is_file()),'
text = server.read_text(encoding="utf-8")
if old in text:
    server.write_text(text.replace(old, new, 1), encoding="utf-8")
elif new not in text:
    raise SystemExit("Could not patch the V3 canonical master count.")

compile_py = engine / "ComfyUI" / ".venv" / "Scripts" / "python.exe"
subprocess.run([str(compile_py), "-m", "py_compile", str(server)], check=True, timeout=30)

# The prior verified FRAME Studio listener was PID 45728.
subprocess.run(["taskkill", "/PID", "45728", "/F"], capture_output=True, text=True)
time.sleep(1)

py = Path(r"C:\Users\AMITH REDDY YANALA\AppData\Local\Programs\Python\Python312\python.exe")
logs = engine / "workspace" / "logs"
logs.mkdir(parents=True, exist_ok=True)
stdout = (logs / "frame_studio_server.stdout.log").open("w", encoding="utf-8")
stderr = (logs / "frame_studio_server.stderr.log").open("w", encoding="utf-8")
proc = subprocess.Popen([str(py), str(server)], cwd=str(engine), stdout=stdout,
                        stderr=stderr, creationflags=getattr(subprocess, "CREATE_NO_WINDOW", 0))
time.sleep(2.5)
if proc.poll() is not None:
    stderr.flush()
    raise SystemExit("FRAME Studio server exited at launch: " + (logs / "frame_studio_server.stderr.log").read_text(encoding="utf-8", errors="replace")[-3000:])

def get(url: str, read_limit: int | None = None):
    req = urllib.request.Request(url, headers={"Cache-Control":"no-cache"})
    with urllib.request.urlopen(req, timeout=15) as response:
        data = response.read() if read_limit is None else response.read(read_limit)
        return response.status, response.headers, data

status_code, _, raw = get("http://127.0.0.1:8777/api/status")
status = json.loads(raw)
if status.get("v3_final_exports") != 4 or not status.get("v3_package_ready"):
    raise SystemExit("Dashboard V3 status wrong: " + json.dumps({k:status.get(k) for k in ("v3_final_exports","v3_package_ready","v3_package_bytes")}))

zip_code, zip_headers, magic = get("http://127.0.0.1:8777/download/v3-package", 4)
if zip_code != 200 or magic != b"PK\x03\x04" or zip_headers.get_content_type() != "application/zip":
    raise SystemExit("Package download route failed: " + repr((zip_code, dict(zip_headers), magic)))

report_code, report_headers, report_data = get("http://127.0.0.1:8777/download/v3-report")
if report_code != 200 or b"197 passed" not in report_data:
    raise SystemExit("Completion report download route failed.")

html_code, _, html = get("http://127.0.0.1:8777/")
html_text = html.decode("utf-8", errors="replace")
if not all(token in html_text for token in ("/download/v3-package", "/download/v3-report", "/api/open-v3-folder")):
    raise SystemExit("Dashboard download/open-folder controls missing.")

ai_code, _, ai_data = get("http://127.0.0.1:8484/api/projects")
comfy_code, _, comfy_data = get("http://127.0.0.1:8188/system_stats")

print("FRAME_STUDIO_PID", proc.pid)
print("DASHBOARD_HTTP", status_code)
print("V3_CANONICAL_MASTERS", status["v3_final_exports"])
print("V3_PACKAGE_BYTES", status["v3_package_bytes"])
print("PACKAGE_DOWNLOAD", zip_code, zip_headers.get_content_type(), zip_headers.get("Content-Length"), magic.hex())
print("REPORT_DOWNLOAD", report_code, report_headers.get_content_type(), len(report_data))
print("DASHBOARD_CONTROLS", "PASS")
print("AI_DIRECTOR_HTTP", ai_code, "projects", len(json.loads(ai_data).get("projects", [])))
print("COMFYUI_HTTP", comfy_code, "system_stats_bytes", len(comfy_data))
print("VERIFY_COMPLETE")
