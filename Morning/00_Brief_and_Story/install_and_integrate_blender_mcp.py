import os,sys,subprocess,json,hashlib,time,socket,urllib.request
from pathlib import Path
tools=Path(r"C:\Tools\Obscura\VideoProductionStudio\tools")
exe=tools/"blender-5.2.4-lts"/"blender-5.2.4-windows-x64"/"blender.exe"
zipfile=tools/"blender-5.2.4-windows-x64.zip"
expected="bbd78f8931dc940444da4ff2983374930f9f5c092ae0e330588e9760bb9d967c"
mcpvenv=tools/"mcp-for-blender-venv"
pyexe=mcpvenv/"Scripts"/"python.exe"
mcpbin=mcpvenv/"Scripts"/"mcp-for-blender.exe"
report=Path(r"C:\davinci ai\_VideoProductionStudio\Morning\12_Reports\blender_install_and_capabilities.json")
backup=Path(r"C:\Tools\Obscura\VideoProductionStudio\backups")
backup.mkdir(parents=True,exist_ok=True)
def run(cmd,timeout=600,env=None):
 return subprocess.run(cmd,capture_output=True,text=True,encoding="utf-8",errors="replace",timeout=timeout,env=env)
def sha(path):
 h=hashlib.sha256()
 with path.open("rb") as f:
  for b in iter(lambda:f.read(4*1024*1024),b""):h.update(b)
 return h.hexdigest()
state={"exe_exists":exe.exists(),"archive_exists":zipfile.exists(),"archive_bytes":zipfile.stat().st_size if zipfile.exists() else 0}
if not exe.exists():raise SystemExit("Blender binary missing")
if sha(zipfile)!=expected:raise SystemExit("Blender ZIP SHA256 mismatch; refusing to install")
# A safe, version-robust read-only Blender API test.
expr="import bpy; o={'version':bpy.app.version_string,'version_tuple':list(bpy.app.version),'build_options':{n:bool(getattr(bpy.app.build_options,n)) for n in dir(bpy.app.build_options) if not n.startswith('_') and isinstance(getattr(bpy.app.build_options,n),bool)}}; print('BLENDER_API_JSON='+__import__('json').dumps(o))"
bp=run([str(exe),"--background","--factory-startup","--python-expr",expr],180)
state["headless_test"]={"exit":bp.returncode,"stdout":bp.stdout[-5000:],"stderr":bp.stderr[-2000:]}
if bp.returncode!=0:raise RuntimeError("Blender headless startup failed: "+bp.stderr[-1500:])
# Ensure venv and install official PyPI package.
if not pyexe.exists():
 r=run([sys.executable,"-m","venv",str(mcpvenv)],180)
 if r.returncode!=0:raise RuntimeError("Could not create MCP venv: "+r.stderr)
pip=run([str(pyexe),"-m","pip","install","--disable-pip-version-check","mcp-for-blender==2.3.0"],900)
state["pypi_install"]={"exit":pip.returncode,"stdout":pip.stdout[-5000:],"stderr":pip.stderr[-3000:]}
if pip.returncode!=0:raise RuntimeError("mcp-for-blender install failed: "+pip.stderr[-2500:])
# Install addon to the dedicated Blender 5.2 scripts/addons path only.
addons=Path(os.environ["APPDATA"])/"Blender Foundation"/"Blender"/"5.2"/"scripts"/"addons"
addons.mkdir(parents=True,exist_ok=True)
env=os.environ.copy()
env.update({"BLENDERMCP_ADDONS_DIR":str(addons),"BLENDER_HOST":"127.0.0.1","BLENDER_PORT":"9876","BLENDER_MCP_SAFE_MODE":"1","PYTHONUTF8":"1","PYTHONIOENCODING":"utf-8"})
ins=run([str(mcpbin),"install-addon"],300,env)
state["addon_install"]={"exit":ins.returncode,"stdout":ins.stdout[-3000:],"stderr":ins.stderr[-2000:],"addons_dir":str(addons)}
if ins.returncode!=0:raise RuntimeError("Blender add-on install failed: "+ins.stderr[-1500:])
addon=addons/"blender_mcp.py"
if not addon.exists():raise RuntimeError("Installer reported success but blender_mcp.py is missing")
addontxt=addon.read_text(encoding="utf-8",errors="replace")
# Copy backups and update only the existing CoWork/Video Studio local config.
cfg=Path(r"C:\Tools\Obscura\VideoProductionStudio\mcp\video-production-studio.local.json")
cfgbak=backup/("video-production-studio.pre_blender_"+time.strftime("%Y%m%d_%H%M%S")+".json")
import shutil
shutil.copy2(cfg,cfgbak)
d=json.loads(cfg.read_text(encoding="utf-8-sig"))
servers=d.setdefault("mcpServers",{})
servers["blender-vfx"]={
 "command":str(mcpbin),
 "args":["--host","127.0.0.1","--port","9876"],
 "env":{"BLENDER_HOST":"127.0.0.1","BLENDER_PORT":"9876","BLENDER_MCP_SAFE_MODE":"1","PYTHONUTF8":"1"},
 "disabled":False
}
cfg.write_text(json.dumps(d,indent=2),encoding="utf-8")
state.setdefault("addon", {})["path"] = str(addon)
state["addon"]={"path":str(addon),"protocol":next((x.split("=")[1].strip() for x in addontxt.splitlines() if x.strip().startswith("ADDON_PROTOCOL_VERSION")),None),"bytes":addon.stat().st_size}
state["mcp_command"]=str(mcpbin)
state["config_backup"]=str(cfgbak)
state["config_path"]=str(cfg)
# launch Blender GUI with add-on enabled, no pre-existing project is opened or overwritten.
expr2="import bpy; bpy.ops.preferences.addon_enable(module='blender_mcp'); bpy.ops.wm.save_userpref(); print('BLENDER_MCP_ADDON_ENABLED')"
existing=run(["powershell.exe","-NoProfile","-Command","(Get-Process blender -ErrorAction SilentlyContinue | Select-Object -First 1 -ExpandProperty Id)"],20)
state["existing_blender_pid"]=existing.stdout.strip()
if not state["existing_blender_pid"]:
 launched=subprocess.Popen([str(exe),"--python-expr",expr2],stdout=subprocess.DEVNULL,stderr=subprocess.DEVNULL)
 state["blender_gui_pid"]=launched.pid
else:
 state["blender_gui_pid"]="already_running"
# check socket several times; only localhost.
status={"listening":False}
for i in range(12):
 time.sleep(2)
 try:
  with socket.create_connection(("127.0.0.1",9876),timeout=2) as s:
   s.sendall(json.dumps({"type":"get_addon_info","params":{}}).encode("utf-8"))
   s.settimeout(5); data=s.recv(65536)
   status={"listening":True,"response":data.decode("utf-8","replace")[:5000]}
   break
 except Exception as e:status={"listening":False,"last_error":repr(e)}
state["addon_socket_test"]=status
state["completed_at"]=time.strftime("%Y-%m-%dT%H:%M:%S")
report.write_text(json.dumps(state,indent=2,ensure_ascii=False),encoding="utf-8")
print(json.dumps(state,indent=2,ensure_ascii=False))
