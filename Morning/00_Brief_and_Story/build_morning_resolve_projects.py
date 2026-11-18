import os,json,subprocess,threading,queue,time,traceback
from pathlib import Path
from fractions import Fraction

HOME=Path.home()
MCP_HOME=HOME/"AppData/Local/davinci-resolve-mcp"
PY=MCP_HOME/"venv/Scripts/python.exe"
SERVER=MCP_HOME/"src/server.py"
ROOT=Path(r"C:\davinci ai\_VideoProductionStudio")
MORNING=ROOT/"Morning"
EXPORT=MORNING/"09_Exports"/"FFmpeg_StudioEngine"
OUT=MORNING/"02_Resolve_Project"/"Morning_V2_Native"
OUT.mkdir(parents=True,exist_ok=True)
FFPROBE=r"C:\Users\AMITH REDDY YANALA\AppData\Local\Microsoft\WinGet\Links\ffprobe.exe"
env=os.environ.copy()
env.update({
 "RESOLVE_SCRIPT_API":r"C:\ProgramData\Blackmagic Design\DaVinci Resolve\Support\Developer\Scripting",
 "RESOLVE_SCRIPT_LIB":r"C:\Program Files\Blackmagic Design\DaVinci Resolve\fusionscript.dll",
 "PYTHONPATH":r"C:\ProgramData\Blackmagic Design\DaVinci Resolve\Support\Developer\Scripting\Modules",
 "PYTHONHOME":str(HOME/"AppData/Local/Programs/Python/Python312")
})
p=subprocess.Popen([str(PY),str(SERVER)],stdin=subprocess.PIPE,stdout=subprocess.PIPE,stderr=subprocess.DEVNULL,text=True,encoding="utf-8",bufsize=1,env=env,cwd=str(OUT))
def recv(timeout=240):
 q=queue.Queue()
 threading.Thread(target=lambda:q.put(p.stdout.readline()),daemon=True).start()
 try:s=q.get(timeout=timeout)
 except queue.Empty:raise TimeoutError("Resolve MCP response timeout")
 if not s:raise RuntimeError("Resolve MCP stdout closed")
 return json.loads(s)
p.stdin.write(json.dumps({"jsonrpc":"2.0","id":1,"method":"initialize","params":{"protocolVersion":"2025-11-25","capabilities":{},"clientInfo":{"name":"Morning-V2-Resolve-Project-Builder","version":"1.0"}}})+"\n");p.stdin.flush()
init=recv()
if "error" in init:raise RuntimeError(init["error"])
p.stdin.write(json.dumps({"jsonrpc":"2.0","method":"notifications/initialized","params":{}})+"\n");p.stdin.flush()
next_id=2
def call(tool,args):
 global next_id
 i=next_id;next_id+=1
 p.stdin.write(json.dumps({"jsonrpc":"2.0","id":i,"method":"tools/call","params":{"name":tool,"arguments":args}})+"\n");p.stdin.flush()
 while True:
  x=recv()
  if x.get("id")==i:
   if "error" in x:raise RuntimeError(x["error"])
   res=x.get("result",{})
   if res.get("isError"):raise RuntimeError((res.get("content") or [{}])[0].get("text","MCP isError"))
   sc=res.get("structuredContent")
   if sc is not None:return sc.get("result",sc)
   for c in res.get("content",[]):
    if c.get("type")=="text":
     try:return json.loads(c["text"])
     except:return c["text"]
   return res

def meta(f):
 r=subprocess.run([FFPROBE,"-v","error","-show_entries","format=duration:stream=codec_type,avg_frame_rate,width,height","-of","json",str(f)],capture_output=True,text=True,timeout=60)
 if r.returncode:raise RuntimeError(r.stderr)
 d=json.loads(r.stdout);v=next(x for x in d["streams"] if x.get("codec_type")=="video")
 a=next((x for x in d["streams"] if x.get("codec_type")=="audio"),None)
 fps=float(Fraction(v["avg_frame_rate"]))
 dur=float(d["format"]["duration"])
 return {"fps":fps,"duration":dur,"frames":round(dur*fps),"width":v["width"],"height":v["height"],"audio":bool(a)}

def build(group,files,fps,width,height):
 name=f"_mcp_morning_v2_{group.lower()}_20261117"
 log={"project":name,"group":group,"fps":fps,"canvas":[width,height],"timelines":[]}
 # Save current active project before creating a new project.
 log["save_previous"]=call("project_manager",{"action":"save","params":{}})
 cr=call("project_manager",{"action":"safe_project_create","params":{"name":name}})
 log["create_project"]=cr
 if not cr.get("success"):raise RuntimeError("Resolve project creation failed: "+json.dumps(cr))
 settings=[
  ("timelineFrameRate",str(fps)),("timelinePlaybackFrameRate",str(fps)),
  ("timelineResolutionWidth",str(width)),("timelineResolutionHeight",str(height)),
  ("timelineOutputResolutionWidth",str(width)),("timelineOutputResolutionHeight",str(height)),
  ("colorScienceMode","davinciYRGBColorManaged"),("isAutoColorManage","1"),
  ("colorSpaceOutput","Rec.709 Gamma 2.4")
 ]
 log["settings"]={}
 for k,v in settings:
  try:log["settings"][k]=call("project_settings",{"action":"set_setting","params":{"name":k,"value":v}})
  except Exception as e:log["settings"][k]={"error":repr(e)}
 paths=[str(f) for f in files]
 imp=call("media_pool",{"action":"safe_import_media","params":{"paths":paths}})
 log["import"]=imp
 clips=imp.get("clips",[])
 mapping={str(Path(x.get("file_path","")).resolve()).casefold():x.get("id") for x in clips if x.get("id")}
 log["imported_count"]=len(mapping)
 for f in files:
  m=meta(f);cid=mapping.get(str(f.resolve()).casefold())
  row={"file":f.name,"media_pool_id":cid,"media":m}
  if not cid:
   row["error"]="Media pool import returned no ID";log["timelines"].append(row);continue
  try:
   tn=f.stem
   tc=call("media_pool",{"action":"create_timeline","params":{"name":tn}})
   row["create_timeline"]=tc
   if not tc.get("success"):raise RuntimeError("create_timeline failed")
   cur=call("timeline",{"action":"set_current","params":{"name":tn}})
   row["set_current"]=cur
   end=max(1,m["frames"])-1
   infos=[
    {"clip_id":cid,"start_frame":0,"end_frame":end,"record_frame":0,"track_index":1,"media_type":1},
    {"clip_id":cid,"start_frame":0,"end_frame":end,"record_frame":0,"track_index":1,"media_type":2}
   ]
   app=call("media_pool",{"action":"append_to_timeline","params":{"clip_infos":infos}})
   row["append"]=app
   v=call("timeline",{"action":"get_items","params":{"track_type":"video","index":1}})
   a=call("timeline",{"action":"get_items","params":{"track_type":"audio","index":1}})
   row["readback"]={"video_count":len(v.get("items",[])),"audio_count":len(a.get("items",[])),"video_names":[x.get("name") for x in v.get("items",[])],"audio_names":[x.get("name") for x in a.get("items",[])]}
   row["verified"]=row["readback"]["video_count"]>=1 and row["readback"]["audio_count"]>=1
  except Exception as e:
   row["error"]=repr(e);traceback.print_exc()
  log["timelines"].append(row)
  print("RESOLVE_TIMELINE",json.dumps({"file":f.name,"verified":row.get("verified"),"error":row.get("error")}),flush=True)
 log["save"]=call("project_manager",{"action":"save","params":{}})
 drp=OUT/(name+".drp")
 log["export_project"]=call("project_manager",{"action":"export_project","params":{"name":name,"path":str(drp),"with_stills_and_luts":True}})
 log["drp"]={"path":str(drp),"exists":drp.exists(),"bytes":drp.stat().st_size if drp.exists() else 0}
 log["verified_count"]=sum(bool(x.get("verified")) for x in log["timelines"])
 log["total"]=len(log["timelines"])
 (MORNING/"12_Reports"/f"{group.lower()}_resolve_project.json").write_text(json.dumps(log,indent=2,default=str),encoding="utf-8")
 print("RESOLVE_PROJECT_DONE",json.dumps({"project":name,"verified":log["verified_count"],"total":log["total"],"drp":log["drp"]}),flush=True)
 return log

try:
 longs=sorted((EXPORT/"Longform_16x9").glob("*.mp4"))
 shorts=sorted((EXPORT/"Shorts_9x16").glob("*.mp4"))
 results=[]
 results.append(build("Longform",longs,24,1920,1080))
 results.append(build("Shorts",shorts,30,1080,1920))
 (MORNING/"12_Reports"/"resolve_projects_summary.json").write_text(json.dumps(results,indent=2,default=str),encoding="utf-8")
 print("RESOLVE_ALL_PROJECTS_DONE",flush=True)
finally:
 try:p.stdin.close()
 except:pass
 p.terminate()
