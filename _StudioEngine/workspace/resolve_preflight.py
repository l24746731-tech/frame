import asyncio,os,sys,json
from pathlib import Path
sys.stdout.reconfigure(encoding="utf-8",errors="replace")
repo=Path(r"C:\Users\AMITH REDDY YANALA\AppData\Local\davinci-resolve-mcp")
async def main():
 from mcp import ClientSession,StdioServerParameters
 from mcp.client.stdio import stdio_client
 env=dict(os.environ)
 env.update({"RESOLVE_SCRIPT_API":r"C:\ProgramData\Blackmagic Design\DaVinci Resolve\Support\Developer\Scripting",
 "RESOLVE_SCRIPT_LIB":r"C:\Program Files\Blackmagic Design\DaVinci Resolve\fusionscript.dll",
 "PYTHONPATH":r"C:\ProgramData\Blackmagic Design\DaVinci Resolve\Support\Developer\Scripting\Modules"})
 params=StdioServerParameters(command=str(repo/"venv"/"Scripts"/"python.exe"),args=[str(repo/"src"/"server.py")],cwd=str(repo),env=env)
 async with stdio_client(params) as (read,write):
  async with ClientSession(read,write) as s:
   await s.initialize()
   calls=[
    ("project_manager","list",{}),
    ("project_manager","get_current",{}),
    ("project_manager","project_capabilities",{}),
    ("project_manager","probe_project_lifecycle",{}),
    ("media_pool","ingest_capabilities",{}),
    ("media_pool","probe_media_pool",{"depth":2}),
    ("render","list_delivery_targets",{"check_availability":True}),
    ("render","render_capabilities",{}),
   ]
   for tool,action,params in calls:
    try:
     r=await s.call_tool(tool,{"action":action,"params":params})
     print("RESULT",tool,action,"ERROR",r.isError)
     for c in r.content:
      if getattr(c,"type",None)=="text":
       t=c.text
       try:
        d=json.loads(t)
        print(json.dumps(d,ensure_ascii=False,indent=2)[:10000])
       except:print(t[:10000])
    except Exception as e: print("CALL_EXCEPTION",tool,action,repr(e))
asyncio.run(main())
