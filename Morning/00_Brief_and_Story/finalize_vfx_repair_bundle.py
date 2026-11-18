import json,subprocess,threading,queue,os,time,zipfile,hashlib,shutil
from pathlib import Path
root=Path(r"C:\davinci ai\_VideoProductionStudio\Morning")
delivery=root/"00_Delivery";reports=root/"12_Reports"
base=Path(r"C:\Tools\Obscura\VideoProductionStudio")
tool=base/"tools"/"mcp-for-blender-venv"/"Scripts"/"mcp-for-blender.exe"
env=os.environ.copy();env.update({"BLENDER_HOST":"127.0.0.1","BLENDER_PORT":"9876","BLENDER_MCP_SAFE_MODE":"1","PYTHONUTF8":"1","PYTHONIOENCODING":"utf-8"})
mcp_test={"server_executable":str(tool),"exists":tool.exists(),"safe_mode":True,"host":"127.0.0.1","port":9876}
# Smoke-test the MCP stdio transport without invoking a mutating tool.
if tool.exists():
 p=subprocess.Popen([str(tool),"--host","127.0.0.1","--port","9876"],stdin=subprocess.PIPE,stdout=subprocess.PIPE,stderr=subprocess.PIPE,text=True,encoding="utf-8",errors="replace",bufsize=1,env=env)
 def recv(timeout=25):
  q=queue.Queue();threading.Thread(target=lambda:q.put(p.stdout.readline()),daemon=True).start()
  try:s=q.get(timeout=timeout)
  except queue.Empty:raise TimeoutError("MCP stdio reply timeout")
  if not s:raise RuntimeError("MCP process closed stdout")
  return json.loads(s)
 def send(x):p.stdin.write(json.dumps(x)+"\n");p.stdin.flush()
 try:
  send({"jsonrpc":"2.0","id":1,"method":"initialize","params":{"protocolVersion":"2025-11-25","capabilities":{},"clientInfo":{"name":"Morning-Blender-MCP-test","version":"1"}}})
  mcp_test["initialize"]=recv(30)
  send({"jsonrpc":"2.0","method":"notifications/initialized","params":{}})
  send({"jsonrpc":"2.0","id":2,"method":"tools/list","params":{}})
  listing=recv(30)
  mcp_test["tools_list"]=listing
  mcp_test["tools"]=[x.get("name") for x in listing.get("result",{}).get("tools",[])]
  mcp_test["status"]="passed" if "result" in listing and len(mcp_test["tools"])>0 else "failed"
 except Exception as e:mcp_test["status"]="failed";mcp_test["error"]=repr(e)
 finally:
  try:p.stdin.close()
  except:pass
  try:p.terminate()
  except:pass
# Save MCP stdio report.
reports.mkdir(parents=True,exist_ok=True)
(reports/"blender_mcp_smoke_test.json").write_text(json.dumps(mcp_test,indent=2,ensure_ascii=False),encoding="utf-8")
# Read installed software report and update Morning docs.
blender=json.loads((reports/"blender_install_and_capabilities.json").read_text(encoding="utf-8-sig"))
vfx=json.loads((reports/"vfx_repair_summary.json").read_text(encoding="utf-8-sig"))
addon=vfx["blender"]
addon["mcp_stdio_test"]=mcp_test.get("status")
addon["mcp_stdio_tool_count"]=len(mcp_test.get("tools",[]))
vfx["blender"]=addon
vfx["completed_at"]=time.strftime("%Y-%m-%dT%H:%M:%S")
(reports/"vfx_repair_summary.json").write_text(json.dumps(vfx,indent=2),encoding="utf-8")
addendum=delivery/"VFX_Repair_and_Free_Alternatives_Addendum.md"
addendum.write_text("""# VFX Repair and Free Alternatives — 17 November 2026

## Working slow-motion pipeline

The proprietary NVIDIA Video Effects runtime was unavailable on this machine, so two free/open pipelines were installed:

1. ComfyUI built-in RIFE 4.26: official Comfy-Org checkpoint, SHA-256 checked, sample interpolated and full-decode verified.
2. Video2X 6.4.0: official Windows package SHA-256 checked, NVIDIA RTX 5070 detected through Vulkan (device index 1), RIFE 4.26 sample generated, FFprobe and FFmpeg full decode verified. Video2X's process exits with Windows code 0xC0000005 after writing valid output; our MCP wrapper accepts a non-zero exit only after independent file and full-decode validation. This is recorded as a shutdown defect, not hidden.

Verified examples are in Morning/05_VFX_and_Generative/Frame_Generated.

## Blender 5.2.4 LTS

Installed in portable form under C:/Tools/Obscura/VideoProductionStudio/tools/blender-5.2.4-lts. Official ZIP SHA-256 was verified. Headless startup confirmed Cycles, CPU compositor, FFmpeg, OpenColorIO, Movie Tracking and video editing support.

MCP for Blender 2.3.0 was installed in an isolated Python virtual environment. Add-on protocol 16 is installed for Blender 5.2 and the localhost socket handshake returns Blender 5.2.4 LTS. A safe-mode-only MCP entry called blender-vfx is registered in the CoWork local MCP configuration. Restart/reload CoWork OS to discover it. Keep the socket localhost-only; the add-on socket itself has no auth.

## Upstream project/licensing notes

- Video2X: GPL-3.0-or-later project, plus bundled processor libraries with their own licences; see upstream dependency notices.
- Comfy-Org Frame-Interpolation/RIFE weights: MIT and Apache-2.0 licensing stated on the model repository.
- MCP for Blender: MIT.
- Blender: GPL.
- NVIDIA's proprietary Video Effects SDK runtime is optional; do not attempt to fetch or bypass NGC-gated components.

## Not yet verified

- Video2X RealESRGAN upscaling did not produce a valid MP4 in the test. Do not use this path for production until a model-specific test passes.
- Blender is installed, its add-on socket is verified, and the MCP server is registered. CoWork itself must be restarted to load the new MCP entry; its in-client tool discovery is not claimed as complete until after reload.
- Blender's compositor/tracking capabilities were checked through its build flags, but no shot-specific Blender VFX composite has yet been rendered and approved.
- The complete source-footage AI-selected Resolve multi-cut editorial pipeline remains a separate unfinished task.
""",encoding="utf-8")
main=delivery/"Morning_Studio_Production_Report.md"
text=main.read_text(encoding="utf-8")
if "VFX repair addendum — 17 November 2026" not in text:
 text += "\n\n## VFX repair addendum — 17 November 2026\n\n"
 text += "- **ComfyUI RIFE 4.26:** installed with verified SHA-256; 2x slow-motion sample produced with audio slowed to match and full-decode verified.\n"
 text += "- **Video2X 6.4.0:** installed; NVIDIA RTX 5070 detected via Vulkan; RIFE v4.26 2x sample passed FFprobe and full FFmpeg decode. The executable exits with 0xC0000005 after output writing; wrapper validation guards delivery. RealESRGAN test failed and remains disabled.\n"
 text += "- **Blender 5.2.4 LTS:** installed; ZIP checksum verified; headless startup confirms Cycles, compositor, FFmpeg and tracking support.\n"
 text += "- **MCP for Blender 2.3.0:** MIT package installed in isolated venv; protocol-v16 add-on installed; localhost socket handshake verified. CoWork config registers blender-vfx with safe mode enabled; reload CoWork OS to load the new server. The final stdio tools/list smoke result is recorded separately.\n"
 text += "- **Blender VFX rendering:** no finished production composite has yet been approved. Blender is an additional compositor/tracker/VSE tool, not a replacement for Resolve.\n"
 text += "- See VFX_Repair_and_Free_Alternatives_Addendum.md for installation, verification and remaining blockers.\n"
 main.write_text(text,encoding="utf-8")
# Add asset hashes for both RIFE outputs.
assets=[
 root/"05_VFX_and_Generative"/"Frame_Generated"/"Morning_RIFE_SlowMotion_2x.mp4",
 root/"05_VFX_and_Generative"/"Frame_Generated"/"Morning_Video2X_RIFE_Validation_2xSlowMotion_Video2X.mp4",
 root/"11_Comparison_and_Review"/"rife_slowmotion_before_after.jpg"
]
hashreport=reports/"vfx_sample_sha256.csv"
with hashreport.open("w",encoding="utf-8-sig",newline="") as h:
 import csv
 w=csv.writer(h);w.writerow(["file","bytes","sha256"])
 for f in assets:
  if f.exists():
   dig=hashlib.sha256()
   with f.open("rb") as stream:
    for chunk in iter(lambda:stream.read(4*1024*1024),b""):dig.update(chunk)
   w.writerow([str(f),f.stat().st_size,dig.hexdigest()])
# Append unique members only.
zip_path=delivery/"Morning_Studio_Deliverables_20261117.zip"
entries=[]
with zipfile.ZipFile(zip_path,"a",compression=zipfile.ZIP_STORED,allowZip64=True) as z:
 existing=set(z.namelist())
 def add(path,arc):
  if path.exists() and arc not in existing:
   z.write(path,arc);existing.add(arc);entries.append(arc)
 for f in assets:
  if f.exists():add(f,"VFX_Samples/"+f.name)
 add(addendum,"Reports/VFX_Repair_and_Free_Alternatives_Addendum.md")
 add(main,"Reports/Morning_Studio_Production_Report.md")
 for name in ["vfx_repair_summary.json","rife_install_and_test.json","video2x_install.json","video2x_help.txt","video2x_rife_test.json","video2x_extended_tests.json","vfx_repair_integration_validation.json","blender_install_and_capabilities.json","blender_mcp_smoke_test.json","vfx_sample_sha256.csv"]:
  f=reports/name;add(f,"Reports/"+name)
 add(base/"tools"/"rife_slow_motion.py","Tools/rife_slow_motion.py")
 add(base/"tools"/"video2x-6.4.0"/"video2x.exe","Tools/video2x-6.4.0/video2x.exe")
 add(base/"tools"/"mcp-for-blender-venv"/"Scripts"/"mcp-for-blender.exe","Tools/mcp-for-blender.exe")
 # Blender installation manifest but not the 405MB portable archive
 add(reports/"blender_install_and_capabilities.json","Reports/Blender_Installation.json")
with zipfile.ZipFile(zip_path,"r") as z:
 bad=z.testzip();count=len(z.namelist());size=sum(x.file_size for x in z.infolist())
final={"zip_path":str(zip_path),"zip_bytes":zip_path.stat().st_size,"zip_entries":count,"zip_uncompressed_bytes":size,"zip_integrity":"PASS" if bad is None else "FAIL: "+str(bad),"new_entries":entries,"blender_mcp_smoke_test":mcp_test,"vfx_summary":vfx,"completed_at":time.strftime("%Y-%m-%dT%H:%M:%S")}
(delivery/"vfx_repair_package_verification.json").write_text(json.dumps(final,indent=2,ensure_ascii=False),encoding="utf-8")
print(json.dumps(final,indent=2,ensure_ascii=False)[:24000])
