import asyncio,json,os,sys
from pathlib import Path
from mcp import ClientSession, StdioServerParameters
from mcp.client.stdio import stdio_client
REPO=Path(r"C:\Users\AMITH REDDY YANALA\AppData\Local\davinci-resolve-mcp")
PY=REPO/"venv"/"Scripts"/"python.exe"; SERVER=REPO/"src"/"server.py"
async def main():
    params=StdioServerParameters(command=str(PY),args=[str(SERVER)],cwd=str(REPO),env={**os.environ,"PYTHONIOENCODING":"utf-8","PYTHONUTF8":"1"})
    async with stdio_client(params) as (read,write):
      async with ClientSession(read,write) as session:
        await session.initialize(); tools=await session.list_tools()
        wanted={"resolve_control","project_manager","project_settings","media_pool","timeline","render","media_storage"}
        for t in tools.tools:
          if t.name in wanted:
            print("\nTOOL",t.name)
            print("DESCRIPTION",(t.description or "")[:5000])
            print("SCHEMA",json.dumps(t.inputSchema,ensure_ascii=False,indent=2)[:12000])
        for name,args in [
          ("resolve_control",{"action":"get_version"}),
          ("project_manager",{"action":"get_current"}),
          ("project_settings",{"action":"get_name"}),
        ]:
          try:
            r=await session.call_tool(name,args)
            print("\nCALL",name,"error",r.isError)
            for c in r.content:
              if getattr(c,"text",None): print(c.text[:6000])
          except Exception as e: print("CALL_FAILED",name,repr(e))
asyncio.run(main())
