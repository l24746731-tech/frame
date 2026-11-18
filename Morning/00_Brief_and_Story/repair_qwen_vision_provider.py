import os,sys,json,shutil,time,sqlite3,asyncio,subprocess,traceback
from pathlib import Path
from datetime import datetime
AI=Path(r"C:\davinci ai\_VideoProductionStudio\_StudioEngine\AI_Director")
DB=Path(r"C:\davinci ai\_VideoProductionStudio\_StudioEngine\workspace\AI_Director\media_memory.sqlite3")
CFG=AI/"config"/"local.yaml"
VISION=AI/"src"/"aidirector"/"ai"/"providers"/"vision.py"
REPORT=Path(r"C:\davinci ai\_VideoProductionStudio\Morning\12_Reports\qwen3vl_provider_repair_test.json")
BACKUPS=AI/"_backups"; BACKUPS.mkdir(parents=True,exist_ok=True)
backup=BACKUPS/("qwen_json_mode_workaround_"+time.strftime("%Y%m%d_%H%M%S"));backup.mkdir(parents=True)
# Stop only a prior one-shot diagnostic script if still running; never stop Ollama or the AI Director service.
try:
 import psutil
 for proc in psutil.process_iter(["pid","name","cmdline"]):
  try:
   cmd=" ".join(proc.info.get("cmdline") or [])
   if "diagnose_qwen3vl_native_api.py" in cmd and proc.pid!=os.getpid():
    proc.terminate()
    try:proc.wait(4)
    except psutil.TimeoutExpired:proc.kill()
  except (psutil.NoSuchProcess,psutil.AccessDenied):pass
except Exception:pass

def save_report(obj):
 REPORT.parent.mkdir(parents=True,exist_ok=True)
 REPORT.write_text(json.dumps(obj,indent=2,ensure_ascii=False,default=str),encoding="utf-8")
state={"started_at":datetime.now().astimezone().isoformat(),"backup":str(backup)}
# Find one real representative frame and associated segment row from the existing DB.
con=sqlite3.connect(DB);con.row_factory=sqlite3.Row
def cols(t):return [r[1] for r in con.execute("pragma table_info("+t+")")]
framecols=cols("frames");segcols=cols("segments");assetcols=cols("assets")
state["db_columns"]={"frames":framecols,"segments":segcols,"assets":assetcols}
fr=con.execute("select * from frames order by rowid limit 1").fetchone()
if fr is None:raise RuntimeError("Media Memory has no extracted frames to test.")
fr=dict(fr);path_key=next((k for k in ("path","file_path","image_path") if k in fr),None)
if not path_key:raise RuntimeError("No frame path column in DB: "+repr(framecols))
framepath=Path(fr[path_key])
if not framepath.exists():raise RuntimeError("Stored frame path is offline: "+str(framepath))
seg=None
if "segment_id" in fr:
 segrow=con.execute("select * from segments where id=?",(fr["segment_id"],)).fetchone()
 if segrow:seg=dict(segrow)
asset=None
if seg and "asset_id" in seg:
 ar=con.execute("select * from assets where id=?",(seg["asset_id"],)).fetchone()
 if ar:asset=dict(ar)
state["selected_sample"]={"frame_id":fr.get("id"),"segment_id":fr.get("segment_id"),"asset_id":seg.get("asset_id") if seg else None,"frame_path":str(framepath),"segment":seg,"asset":asset}
before=con.execute("select count(*) from semantic_annotations").fetchone()[0]
state["semantic_annotations_before"]=before
con.close()
# Back up and patch only the vision request logic + local config.
shutil.copy2(CFG,backup/"local.yaml")
shutil.copy2(VISION,backup/"vision.py")
import yaml
cfg=yaml.safe_load(CFG.read_text(encoding="utf-8"))
vextra=cfg["models"]["vision"].setdefault("extra",{})
vextra["json_mode"]=False
vextra["think"]=False
vextra["temperature"]=0.0
vextra["max_new_tokens"]=768
vextra["request_timeout"]=900
CFG.write_text(yaml.safe_dump(cfg,sort_keys=False,allow_unicode=True),encoding="utf-8")
src=VISION.read_text(encoding="utf-8")
old='''        if extra.get("reasoning_effort") is not None:
            extra_fields["reasoning_effort"] = extra["reasoning_effort"]
        content = await chat_completion('''
new='''        if extra.get("reasoning_effort") is not None:
            extra_fields["reasoning_effort"] = extra["reasoning_effort"]
        # Ollama Qwen3-VL JSON-mode is known to route constrained JSON into
        # its thinking/reasoning channel instead of the final content field.
        # We never read or promote that private reasoning trace as an answer.
        # Ask for JSON in the system prompt and read only final message.content.
        if extra.get("think") is not None:
            extra_fields["think"] = bool(extra["think"])
        content = await chat_completion('''
if old not in src:raise RuntimeError("Expected vision provider code block not found; no code change made.")
src=src.replace(old,new,1)
VISION.write_text(src,encoding="utf-8")
state["patch"]={"json_mode":False,"think":False,"request_format":None,"response_source":"message.content only"}
# Compile and load actual project config.
pyexe=AI/".venv"/"Scripts"/"python.exe"
if not pyexe.exists():pyexe=Path(r"C:\Users\AMITH REDDY YANALA\AppData\Local\Programs\Python\Python312\python.exe")
compilep=subprocess.run([str(pyexe),"-m","py_compile",str(VISION)],capture_output=True,text=True,encoding="utf-8",errors="replace",timeout=30)
state["compile"]={"exit":compilep.returncode,"stderr":compilep.stderr}
if compilep.returncode:
 shutil.copy2(backup/"vision.py",VISION);shutil.copy2(backup/"local.yaml",CFG)
 raise RuntimeError("Vision provider compile failed; restored backup. "+compilep.stderr)
# Test the real provider through its configured OpenAI-compatible /v1 route against one extracted frame.
testcode=r'''
import asyncio,json,sys
from pathlib import Path
sys.path.insert(0,str(Path(r"C:\davinci ai\_VideoProductionStudio\_StudioEngine\AI_Director\src")))
from aidirector.config import load_config
from aidirector.ai.providers.vision import OpenAICompatibleVisionProvider
from aidirector.ai.schemas import ImageInput,VisionContext
async def main():
 root=Path(r"C:\davinci ai\_VideoProductionStudio\_StudioEngine\AI_Director")
 cfg=load_config(project_root=root)
 provider=OpenAICompatibleVisionProvider(cfg.models.vision)
 await provider.load()
 try:
  analysis=await provider.analyze_segment(
   [ImageInput(path=Path(sys.argv[1]),timestamp=0.0)],
   VisionContext(segment_id=sys.argv[2],asset_name=sys.argv[3],duration=float(sys.argv[4]))
  )
  print("VISION_RESULT_JSON="+analysis.model_dump_json())
 finally:
  await provider.unload()
asyncio.run(main())
'''
testfile=backup/"provider_smoke_test.py";testfile.write_text(testcode,encoding="utf-8")
assetname=(asset or {}).get("file_name","unknown")
duration=(seg or {}).get("duration",0.0) or 0.0
sid=(seg or {}).get("id","provider-smoke-test")
env=os.environ.copy();env["PYTHONPATH"]=str(AI/"src")
start=time.time()
try:
 proc=subprocess.run([str(pyexe),str(testfile),str(framepath),str(sid),str(assetname),str(duration)],
  capture_output=True,text=True,encoding="utf-8",errors="replace",timeout=1200,env=env,cwd=str(AI))
 state["provider_test"]={"exit":proc.returncode,"seconds":round(time.time()-start,1),"stdout":proc.stdout[-12000:],"stderr":proc.stderr[-5000:]}
except subprocess.TimeoutExpired as e:
 state["provider_test"]={"exit":None,"seconds":round(time.time()-start,1),"timeout":True,"stdout":str(e.stdout)[-5000:],"stderr":str(e.stderr)[-3000:]}
# Persist a real successful sample annotation with provenance through the repository API.
result_line=next((line.split("=",1)[1] for line in state["provider_test"].get("stdout","").splitlines() if line.startswith("VISION_RESULT_JSON=")),None)
if result_line and sid!="provider-smoke-test":
 try:
  payload=json.loads(result_line)
  # Add a standalone, reversible smoke result; normal analysis can later reanalyze/replace it.
  con=sqlite3.connect(DB)
  con.execute("""insert into semantic_annotations(segment_id,description,subjects,actions,mood,camera_motion,notable_events,story_roles,narrative_values,provenance_json)
  values(?,?,?,?,?,?,?,?,?,?)""",(
   sid,payload.get("description",""),json.dumps(payload.get("subjects",[])),json.dumps(payload.get("actions",[])),
   json.dumps(payload.get("mood",[])),payload.get("camera_motion"),json.dumps(payload.get("notable_events",[])),
   json.dumps(payload.get("story_roles",[])),json.dumps(payload.get("narrative_values",[])),
   json.dumps({"provider":"openai-compatible:qwen3-vl:8b","prompt_version":"vision-v1","repair_test":"json_mode_disabled","created_at":datetime.now().astimezone().isoformat()})))
  con.commit();state["annotation_persisted"]=True;con.close()
 except Exception as e:state["annotation_persisted_error"]=repr(e)
con=sqlite3.connect(DB)
state["semantic_annotations_after"]=con.execute("select count(*) from semantic_annotations").fetchone()[0]
con.close()
state["completed_at"]=datetime.now().astimezone().isoformat()
save_report(state)
print(json.dumps(state,indent=2,ensure_ascii=False,default=str)[:26000])
