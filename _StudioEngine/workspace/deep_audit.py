import os,json,sqlite3,urllib.request,urllib.error,subprocess
from pathlib import Path
base=Path(os.environ['APPDATA'])/'cowork-os'
db=base/'cowork-os.db'
print("DB_EXISTS",db.exists(),db.stat().st_size if db.exists() else 0)
if db.exists():
 c=sqlite3.connect(db); c.row_factory=sqlite3.Row
 print("TABLES",[(r["name"],) for r in c.execute("select name from sqlite_master where type='table'")])
 for r in c.execute("select name from sqlite_master where type='table'"):
  name=r["name"]
  if any(k in name.lower() for k in ("mcp","server","tool","agent","skill","workspace","setting","plugin")):
   print("SCHEMA",name, c.execute(f'pragma table_info("{name}")').fetchall())
   try:
    rows=c.execute(f'SELECT * FROM "{name}" LIMIT 10').fetchall()
    for row in rows:
     d=dict(row)
     # Redact any sensitive keys/tokens/secrets and omit full content values.
     safe={}
     for k,v in d.items():
      lk=k.lower()
      if any(s in lk for s in ("token","secret","password","cookie","credential","key")): safe[k]="[REDACTED]"
      elif isinstance(v,str) and len(v)>200: safe[k]=v[:200]+"…[truncated]"
      else: safe[k]=v
     print("ROW",name,json.dumps(safe,default=str,ensure_ascii=False))
   except Exception as e: print("READERR",name,repr(e))
print("CONFIG_FILES")
for p in base.rglob("*"):
 if p.is_file() and (p.name.lower().endswith((".json",".toml",".yaml",".yml")) or "mcp" in p.name.lower()):
  if any(x in str(p).lower() for x in ("cache","plugin-data","skills","blob_storage","whatsapp-auth","node_modules")): continue
  if p.stat().st_size<2_000_000:
   try:
    txt=p.read_text(encoding="utf-8",errors="ignore")
    if any(s in txt.lower() for s in ("davinci","frame-studio","mcpservers","mcp_servers")):
     print("CONFIG_MATCH",str(p),txt[:1500].replace("\n"," "))
   except: pass
def get(url):
 try:
  req=urllib.request.Request(url,headers={"User-Agent":"FRAME-Studio-Audit"})
  with urllib.request.urlopen(req,timeout=20) as r:return json.loads(r.read().decode("utf-8"))
 except Exception as e:return {"_error":repr(e)}
for baseurl in ("http://127.0.0.1:8188","http://127.0.0.1:8484"):
 print("API",baseurl)
 if "8188" in baseurl:
  d=get(baseurl+"/object_info")
  wanted=["UNETLoader","CLIPLoader","VAELoader","Wan22ImageToVideoLatent","KSampler","ModelSamplingSD3","VAEDecode","SaveVideo","EmptySD3LatentImage","CheckpointLoaderSimple","CLIPTextEncode","VAEDecodeTiled","ImageScale"]
  for n in wanted:
   if n in d: print("NODE",n,json.dumps(d[n].get("input"),ensure_ascii=False)[:8000])
  print("COMFY_OUTPUTS",get(baseurl+"/system_stats").get("devices"))
 else:
  d=get(baseurl+"/openapi.json")
  print("AI_DIRECTOR_OPENAPI_TITLE",d.get("info",{}).get("title"),"PATHS",list(d.get("paths",{}))[:150])
  print("PROJECTS",get(baseurl+"/api/projects"))
print("OLLAMA")
print(get("http://127.0.0.1:11434/api/tags"))
