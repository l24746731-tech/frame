import asyncio, os, sys, json
from pathlib import Path
sys.stdout.reconfigure(encoding="utf-8",errors="replace")
repo=Path(r"C:\Users\AMITH REDDY YANALA\AppData\Local\davinci-resolve-mcp")
py=Path(sys.executable)
server=repo/"src"/"server.py"
async def main():
 from mcp import ClientSession, StdioServerParameters
 from mcp.client.stdio import stdio_client
 env=dict(os.environ)
 env["RESOLVE_SCRIPT_API"]=r"C:\ProgramData\Blackmagic Design\DaVinci Resolve\Support\Developer\Scripting"
 env["RESOLVE_SCRIPT_LIB"]=r"C:\Program Files\Blackmagic Design\DaVinci Resolve\fusionscript.dll"
 env["PYTHONPATH"]=r"C:\ProgramData\Blackmagic Design\DaVinci Resolve\Support\Developer\Scripting\Modules"
 params=StdioServerParameters(command=str(py),args=[str(server)],cwd=str(repo),env=env)
 async with stdio_client(params) as (read,write):
  async with ClientSession(read,write) as session:
   init=await session.initialize()
   print("MCP_INITIALIZED",init.serverInfo.name,init.serverInfo.version)
   tools=await session.list_tools()
   print("TOOL_COUNT",len(tools.tools))
   print("TOOL_NAMES",[t.name for t in tools.tools])
   for name in ("resolve_control","project","media_pool","timeline","render","media_analysis"):
    t=next((x for x in tools.tools if x.name==name),None)
    if t: print("TOOL_SCHEMA",name,json.dumps(t.inputSchema,ensure_ascii=False)[:5000])
   res=await session.call_tool("resolve_control",{"action":"get_version"})
   print("RESOLVE_GET_VERSION",json.dumps([x.model_dump() for x in res.content],ensure_ascii=False)[:12000],"IS_ERROR",res.isError)
   res=await session.call_tool("resolve_control",{"action":"list_lifecycle_hooks"})
   print("LIFECYCLE_HOOKS",json.dumps([x.model_dump() for x in res.content],ensure_ascii=False)[:6000],"IS_ERROR",res.isError)
asyncio.run(main())
