import asyncio,json,os,sys
from pathlib import Path
from mcp import ClientSession, StdioServerParameters
from mcp.client.stdio import stdio_client
REPO=Path(r"C:\Users\AMITH REDDY YANALA\AppData\Local\davinci-resolve-mcp")
PY=REPO/"venv"/"Scripts"/"python.exe"; SERVER=REPO/"src"/"server.py"
async def main():
    if len(sys.argv)<3: raise SystemExit("Usage: resolve_mcp_action.py TOOL JSON_OR_FILE")
    tool=sys.argv[1]; arg=Path(sys.argv[2])
    raw=arg.read_text(encoding="utf-8-sig") if arg.is_file() else sys.argv[2]
    args=json.loads(raw)
    params=StdioServerParameters(command=str(PY),args=[str(SERVER)],cwd=str(REPO),env={**os.environ,"PYTHONIOENCODING":"utf-8","PYTHONUTF8":"1"})
    async with stdio_client(params) as (read,write):
        async with ClientSession(read,write) as session:
            await session.initialize()
            result=await session.call_tool(tool,args)
            print("IS_ERROR",result.isError)
            for c in result.content:
                if getattr(c,"text",None): print(c.text)
asyncio.run(main())
