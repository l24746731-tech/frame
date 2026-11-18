import json,sqlite3,urllib.request,time,base64,os
from pathlib import Path
root=Path(r"C:\davinci ai\_VideoProductionStudio\_StudioEngine\workspace\AI_Director")
db=root/"media_memory.sqlite3"
con=sqlite3.connect(db);con.row_factory=sqlite3.Row
tables=[r["name"] for r in con.execute("select name from sqlite_master where type='table'")]
out={"tables":tables,"db":str(db),"version":None,"model_info":None,"selected_segment":None}
def get(url):
 with urllib.request.urlopen(url,timeout=15) as r:return json.loads(r.read().decode())
try:out["version"]=get("http://127.0.0.1:11434/api/version")
except Exception as e:out["version_error"]=repr(e)
try:
 req=urllib.request.Request("http://127.0.0.1:11434/api/show",data=json.dumps({"model":"qwen3-vl:8b"}).encode(),headers={"Content-Type":"application/json"})
 with urllib.request.urlopen(req,timeout=60) as r:out["model_info"]=json.loads(r.read().decode())
except Exception as e:out["model_info_error"]=repr(e)
for t in tables:
 try:
  cols=[r[1] for r in con.execute(f"pragma table_info({t})")]
  out.setdefault("schemas",{})[t]=cols
 except:pass
# Print recent/available segments and find a representative frame.
try:
 assets=con.execute("select id,file_name,duration,kind from assets where kind='video' limit 8").fetchall()
 out["assets"]=[dict(r) for r in assets]
 segcols=out.get("schemas",{}).get("segments",[])
 if "segments" in tables:
  segs=con.execute("select * from segments limit 20").fetchall()
  out["segment_sample"]=[dict(r) for r in segs]
 if "frames" in tables:
  fr=con.execute("select * from frames limit 20").fetchall()
  out["frame_sample"]=[dict(r) for r in fr]
except Exception as e:out["db_query_error"]=repr(e)
# Locate a frame path from DB, do not copy or change it.
selected=None
if "frames" in tables:
 for r in con.execute("select * from frames"):
  d=dict(r)
  p=Path(d.get("path",""))
  if p.exists():
   selected={"frame":d,"path":str(p)}
   break
out["selected_frame"]=selected
con.close()
# Native Ollama request, capture BOTH content and thinking (no response is treated as valid unless JSON parses).
if selected:
 prompt="""You are a factual video-shot analyst. Describe only visible evidence in the attached frame. Return one JSON object with:
description (1-2 factual sentences), subjects (array of strings), actions (array), mood (array), camera_motion (one of static/pan/tilt/handheld/walking/gimbal/unknown), notable_events (array), story_roles (array selected from establishing/detail/transition/action/ending/b-roll), narrative_values (array).
Do not include reasoning. Return only JSON."""
 data={"model":"qwen3-vl:8b","messages":[{"role":"system","content":"Return only valid JSON, no markdown or prose."},{"role":"user","content":prompt,"images":[base64.b64encode(Path(selected["path"]).read_bytes()).decode("ascii")]}],
       "format":"json","stream":False,"think":False,"options":{"temperature":0,"num_ctx":8192,"num_predict":512}}
 req=urllib.request.Request("http://127.0.0.1:11434/api/chat",data=json.dumps(data).encode(),headers={"Content-Type":"application/json"})
 start=time.time()
 try:
  with urllib.request.urlopen(req,timeout=900) as r:raw=json.loads(r.read().decode())
  m=raw.get("message",{})
  out["native_chat_test"]={"seconds":round(time.time()-start,1),"done_reason":raw.get("done_reason"),"content":m.get("content"),"thinking":m.get("thinking"),"has_images":len(m.get("images") or []),"eval_count":raw.get("eval_count")}
  import re
  text=m.get("content") or m.get("thinking") or ""
  try:
   j=json.loads(text)
   out["native_chat_test"]["json_valid"]=True
   out["native_chat_test"]["json_keys"]=list(j.keys()) if isinstance(j,dict) else str(type(j))
  except Exception as e:out["native_chat_test"]["json_valid"]=False;out["native_chat_test"]["json_error"]=str(e)
 except Exception as e:out["native_chat_test"]={"seconds":round(time.time()-start,1),"error":repr(e)}
path=Path(r"C:\davinci ai\_VideoProductionStudio\Morning\12_Reports\qwen3vl_native_endpoint_diagnostic.json")
path.write_text(json.dumps(out,indent=2,ensure_ascii=False,default=str),encoding="utf-8")
# Print compact diagnostics only; response bodies may include large data.
print(json.dumps({
 "db_tables":tables,"schemas":out.get("schemas"),"asset_samples":out.get("assets"),
 "segment_sample":out.get("segment_sample"),"frame_sample":out.get("frame_sample"),
 "selected_frame":selected,"ollama_version":out.get("version"),
 "model_info_summary":{k:out["model_info"].get(k) for k in ["details","model_info","capabilities"]} if isinstance(out.get("model_info"),dict) else out.get("model_info_error"),
 "native_chat_test":out.get("native_chat_test"),"report":str(path)
},indent=2,ensure_ascii=False,default=str)[:25000])
