import subprocess,json,threading,queue,time
python=r"C:\Users\AMITH REDDY YANALA\miniconda3\python.exe"
wrapper=r"C:\Tools\Obscura\obscura_readonly_mcp.py"
p=subprocess.Popen([python,wrapper],stdin=subprocess.PIPE,stdout=subprocess.PIPE,stderr=subprocess.PIPE,text=True,encoding="utf-8",bufsize=1)
def recv(timeout=120):
 q=queue.Queue();threading.Thread(target=lambda:q.put(p.stdout.readline()),daemon=True).start()
 try:s=q.get(timeout=timeout)
 except queue.Empty:raise TimeoutError("Obscura MCP timeout")
 if not s:raise RuntimeError("Obscura MCP stdout closed")
 return json.loads(s)
def send(o):p.stdin.write(json.dumps(o)+"\n");p.stdin.flush()
send({"jsonrpc":"2.0","id":1,"method":"initialize","params":{"protocolVersion":"2025-11-25","capabilities":{},"clientInfo":{"name":"Morning-Studio-Research","version":"1.0"}}})
init=recv()
send({"jsonrpc":"2.0","method":"notifications/initialized","params":{}})
send({"jsonrpc":"2.0","id":2,"method":"tools/list","params":{}})
tools=recv()
out={"initialize":init.get("result",{}).get("serverInfo"),"tools":tools.get("result",{}).get("tools",[])}
dest=r"C:\davinci ai\_VideoProductionStudio\Morning\12_Reports\obscura_research_tools.json"
open(dest,"w",encoding="utf-8").write(json.dumps(out,indent=2,ensure_ascii=False))
print(json.dumps(out,indent=2,ensure_ascii=False)[:14000],flush=True)
try:p.stdin.close()
except:pass
p.terminate()
