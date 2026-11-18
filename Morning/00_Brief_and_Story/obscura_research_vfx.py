import subprocess,json,threading,queue,time
python=r"C:\Users\AMITH REDDY YANALA\miniconda3\python.exe"
wrapper=r"C:\Tools\Obscura\obscura_readonly_mcp.py"
p=subprocess.Popen([python,wrapper],stdin=subprocess.PIPE,stdout=subprocess.PIPE,stderr=subprocess.PIPE,text=True,encoding="utf-8",errors="replace",bufsize=1)
def recv(timeout=120):
 q=queue.Queue();threading.Thread(target=lambda:q.put(p.stdout.readline()),daemon=True).start()
 try:s=q.get(timeout=timeout)
 except queue.Empty:raise TimeoutError("Obscura call timeout")
 if not s:raise RuntimeError("Obscura stdout closed")
 return json.loads(s)
counter=0
def send(o):p.stdin.write(json.dumps(o)+"\n");p.stdin.flush()
def call(name,args):
 global counter
 counter+=1;i=counter+1
 send({"jsonrpc":"2.0","id":i,"method":"tools/call","params":{"name":name,"arguments":args}})
 return recv(180)
send({"jsonrpc":"2.0","id":1,"method":"initialize","params":{"protocolVersion":"2025-11-25","capabilities":{},"clientInfo":{"name":"MorningStudio-Obscura-Research","version":"1"}}})
init=recv();send({"jsonrpc":"2.0","method":"notifications/initialized","params":{}})
queries=[
 ("Video2X repository and supported RIFE/upscaling engines","https://github.com/k4yt3x/video2x"),
 ("Video2X Windows installation and desktop usage","https://docs.video2x.org/installing/windows-qt6.html"),
 ("ComfyUI official RIFE/FILM frame interpolation model pack","https://huggingface.co/Comfy-Org/Frame-Interpolation")
]
results=[]
for title,url in queries:
 nav=call("browser_navigate",{"url":url,"waitUntil":"domcontentloaded"})
 snap=call("browser_snapshot",{"max_chars":6500})
 results.append({"title":title,"url":url,"navigate":nav,"snapshot":snap})
 print("OBSCURA_RESEARCH",title,json.dumps(snap,ensure_ascii=False)[:3500],flush=True)
out={"server":init.get("result",{}).get("serverInfo"),"results":results,"captured_at":time.strftime("%Y-%m-%dT%H:%M:%S")}
path=r"C:\davinci ai\_VideoProductionStudio\Morning\12_Reports\obscura_vfx_research.json"
open(path,"w",encoding="utf-8").write(json.dumps(out,indent=2,ensure_ascii=False))
try:p.stdin.close()
except:pass
p.terminate()
