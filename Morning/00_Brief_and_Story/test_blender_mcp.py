import subprocess,json,threading,queue,os,time
exe=r"C:\Tools\Obscura\VideoProductionStudio\tools\mcp-for-blender-venv\Scripts\mcp-for-blender.exe"
report=r"C:\davinci ai\_VideoProductionStudio\Morning\12_Reports\blender_mcp_smoke_test.json"
env=os.environ.copy();env.update({"BLENDER_HOST":"127.0.0.1","BLENDER_PORT":"9876","BLENDER_MCP_SAFE_MODE":"1","PYTHONUTF8":"1","PYTHONIOENCODING":"utf-8"})
p=subprocess.Popen([exe,"--host","127.0.0.1","--port","9876"],stdin=subprocess.PIPE,stdout=subprocess.PIPE,stderr=subprocess.PIPE,text=True,encoding="utf-8",errors="replace",bufsize=1,env=env)
def recv(timeout=90):
 q=queue.Queue();threading.Thread(target=lambda:q.put(p.stdout.readline()),daemon=True).start()
 try:s=q.get(timeout=timeout)
 except queue.Empty:raise TimeoutError("Blender MCP response timeout")
 if not s:raise RuntimeError("Blender MCP stdout closed")
 return json.loads(s)
def send(o):p.stdin.write(json.dumps(o)+"\n");p.stdin.flush()
res={}
try:
 send({"jsonrpc":"2.0","id":1,"method":"initialize","params":{"protocolVersion":"2025-11-25","capabilities":{},"clientInfo":{"name":"Morning-Blender-VFX-smoke","version":"1.0"}}})
 res["initialize"]=recv()
 send({"jsonrpc":"2.0","method":"notifications/initialized","params":{}})
 send({"jsonrpc":"2.0","id":2,"method":"tools/list","params":{}})
 listing=recv();tools=listing.get("result",{}).get("tools",[])
 res["tool_count"]=len(tools);res["tools"]=[x.get("name") for x in tools]
 # Call scene info only if the installed server exposes that exact read-only tool.
 match=next((x for x in tools if x.get("name")=="get_scene_info"),None)
 if match:
  send({"jsonrpc":"2.0","id":3,"method":"tools/call","params":{"name":"get_scene_info","arguments":{}}})
  res["get_scene_info"]=recv()
 # Check add-on telemetry handshake with server.
 match=next((x for x in tools if "get_telemetry_consent"==x.get("name")),None)
 if match:
  send({"jsonrpc":"2.0","id":4,"method":"tools/call","params":{"name":"get_telemetry_consent","arguments":{}}})
  res["telemetry_consent_tool"]=recv()
except Exception as e:res["error"]=repr(e)
finally:
 try:p.stdin.close()
 except:pass
 try:p.terminate()
 except:pass
res["completed_at"]=time.strftime("%Y-%m-%dT%H:%M:%S")
open(report,"w",encoding="utf-8").write(json.dumps(res,indent=2,ensure_ascii=False))
print(json.dumps(res,indent=2,ensure_ascii=False)[:26000])
