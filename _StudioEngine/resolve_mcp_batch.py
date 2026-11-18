import asyncio,json,os,sys
from pathlib import Path
from mcp import ClientSession, StdioServerParameters
from mcp.client.stdio import stdio_client
REPO=Path(r"C:\Users\AMITH REDDY YANALA\AppData\Local\davinci-resolve-mcp")
PY=REPO/"venv"/"Scripts"/"python.exe"; SERVER=REPO/"src"/"server.py"
async def main():
    req=Path(sys.argv[1])
    requests=json.loads(req.read_text(encoding="utf-8-sig"))
    params=StdioServerParameters(command=str(PY),args=[str(SERVER)],cwd=str(REPO),env={**os.environ,"PYTHONIOENCODING":"utf-8","PYTHONUTF8":"1"})
    async with stdio_client(params) as (read,write):
        async with ClientSession(read,write) as session:
            await session.initialize()
            for index,item in enumerate(requests,1):
                tool=item["tool"]; args=item["args"]
                print(f"\n[{index}/{len(requests)}] {tool} {args}",flush=True)
                result=await session.call_tool(tool,args)
                print("IS_ERROR",result.isError,flush=True)
                for c in result.content:
                    if getattr(c,"text",None): print(c.text,flush=True)
                if result.isError: raise RuntimeError(f"MCP action failed: {tool}")
asyncio.run(main())
