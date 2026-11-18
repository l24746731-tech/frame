import os,json,sqlite3,urllib.request,urllib.error,sys
from pathlib import Path
sys.stdout.reconfigure(encoding="utf-8",errors="replace")
app=Path(os.environ["APPDATA"]); co=app/"cowork-os"; db=co/"cowork-os.db"
c=sqlite3.connect(db); c.row_factory=sqlite3.Row
tables=[r["name"] for r in c.execute("select name from sqlite_master where type='table'")]
print("TABLES_WITH_MCP_OR_INTEGRATION",[x for x in tables if any(w in x.lower() for w in ("mcp","integration","connector","server_registry","tool_registry"))])
for name in ("secure_settings","managed_agents","skills","projects","workspaces","workspace_permission_rules"):
 if name in tables:
  cols=[r["name"] for r in c.execute(f'pragma table_info("{name}")')]
  print("DB_SCHEMA",name,cols)
  if name=="secure_settings":
   for row in c.execute(f'SELECT * FROM "{name}" LIMIT 100'):
    d=dict(row); print("SETTING_META", {k:("[REDACTED]" if any(s in k.lower() for s in ("value","secret","token","payload","blob")) else str(v)[:120]) for k,v in d.items()})
  elif name in ("managed_agents","skills","projects","workspaces"):
   for row in c.execute(f'SELECT * FROM "{name}" LIMIT 25'):
    d=dict(row); safe={}
    for k,v in d.items():
     lk=k.lower()
     if any(s in lk for s in ("secret","token","password","key","credential")): safe[k]="[REDACTED]"
     elif isinstance(v,str) and len(v)>180: safe[k]=v[:180]+"…"
     else: safe[k]=v
    print("DB_ROW",name,json.dumps(safe,ensure_ascii=False,default=str))
def get(url):
 try:
  req=urllib.request.Request(url,headers={"User-Agent":"FRAME-Studio-Audit"})
  with urllib.request.urlopen(req,timeout=30) as r:return json.loads(r.read().decode("utf-8"))
 except Exception as e:return {"_error":repr(e)}
cof=get("http://127.0.0.1:8188/object_info")
for n in ["UNETLoader","CLIPLoader","VAELoader","Wan22ImageToVideoLatent","KSampler","ModelSamplingSD3","VAEDecode","SaveVideo","EmptySD3LatentImage","CheckpointLoaderSimple","CLIPTextEncode","VAEDecodeTiled","ImageScale"]:
 if n in cof:
  v=cof[n]
  print("COMFY_NODE",n,"INPUT",json.dumps(v.get("input"),ensure_ascii=False)[:12000],"OUTPUTS",v.get("output"),v.get("output_name"))
print("COMFY_SYSTEM",get("http://127.0.0.1:8188/system_stats").get("devices"))
print("COMFY_QUEUE",get("http://127.0.0.1:8188/queue"))
ad=get("http://127.0.0.1:8484/openapi.json")
print("AI_DIRECTOR",ad.get("info"),"PATHS",list(ad.get("paths",{}))[:200])
print("AI_DIRECTOR_PROJECTS",get("http://127.0.0.1:8484/api/projects"))
print("OLLAMA_MODELS",[(m.get("name"),m.get("size"),m.get("details",{}).get("parameter_size")) for m in get("http://127.0.0.1:11434/api/tags").get("models",[])])
overview=Path(r"C:\davinci ai\_VideoProductionStudio\01_Analysis\analysis_overview.json")
if overview.exists():
 d=json.loads(overview.read_text(encoding="utf-8"))
 print("ASSET_SUMMARY",{k:d.get(k) for k in ("asset_count","video_count","photo_count","total_video_duration_s","total_video_duration_min")})
 vids=d.get("video_manifest",[])
 print("VIDEOS_SORTED",[(v.get("filename"),round(v.get("duration_s",0),1),v.get("width"),v.get("height"),v.get("rotation")) for v in sorted(vids,key=lambda x:x.get("duration_s",0),reverse=True)])
 print("PHOTO_SAMPLE",[(x.get("filename"),x.get("path")) for x in d.get("photo_manifest",[])[:20]])
# MCP-related config names from entire CoWork profile, but no secrets / content dump.
print("MCP_CONFIG_CANDIDATES")
for p in co.rglob("*"):
 if p.is_file() and p.stat().st_size<3000000 and (p.name.lower().find("mcp")>=0 or p.name.lower() in ("settings.json","config.json","config.toml")):
  if any(x in str(p).lower() for x in ("cache","code cache","gpu","blob_storage","plugin-data","skills","whatsapp-auth","session storage","network")): continue
  print(str(p),p.stat().st_size)
