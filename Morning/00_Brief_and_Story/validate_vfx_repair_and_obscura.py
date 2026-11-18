import os,sys,json,subprocess,threading,queue,time,hashlib
from pathlib import Path
sys.stdout.reconfigure(encoding="utf-8",errors="replace")
root=Path(r"C:\davinci ai\_VideoProductionStudio\Morning")
tool=Path(r"C:\Tools\Obscura\VideoProductionStudio\tools\rife_slow_motion.py")
obscura=Path(r"C:\davinci ai\_VideoProductionStudio\Morning\00_Brief_and_Story\obscura_research_vfx.py")
report=root/"12_Reports"/"vfx_repair_integration_validation.json"
out={"rife_tool":str(tool),"tool_exists":tool.exists(),"video2x_version":"6.4.0","started":time.strftime("%Y-%m-%dT%H:%M:%S")}
# Bytecode compile to catch syntax errors before starting the MCP server.
cp=subprocess.run([r"C:\Users\AMITH REDDY YANALA\miniconda3\python.exe","-m","py_compile",str(tool)],capture_output=True,text=True,encoding="utf-8",errors="replace",timeout=45)
out["py_compile"]={"exit":cp.returncode,"stderr":cp.stderr}
if cp.returncode:raise RuntimeError("RIFE/Video2X MCP Python compile failed: "+cp.stderr)
# Start stdio MCP and smoke-test tools/list, capabilities, then Video2X RIFE shot render.
env=os.environ.copy();env["PYTHONIOENCODING"]="utf-8";env["PYTHONUTF8"]="1"
p=subprocess.Popen([r"C:\Users\AMITH REDDY YANALA\miniconda3\python.exe",str(tool),"--mcp"],stdin=subprocess.PIPE,stdout=subprocess.PIPE,stderr=subprocess.PIPE,text=True,encoding="utf-8",errors="replace",bufsize=1,env=env)
def recv(timeout=120):
 q=queue.Queue();threading.Thread(target=lambda:q.put(p.stdout.readline()),daemon=True).start()
 try:s=q.get(timeout=timeout)
 except queue.Empty:raise TimeoutError("VFX MCP response timeout")
 if not s:raise RuntimeError("VFX MCP stdout closed")
 return json.loads(s)
counter=0
def send(obj):p.stdin.write(json.dumps(obj)+"\n");p.stdin.flush()
def call(i,name,args):
 send({"jsonrpc":"2.0","id":i,"method":"tools/call","params":{"name":name,"arguments":args}})
 return recv(1200)
try:
 send({"jsonrpc":"2.0","id":1,"method":"initialize","params":{"protocolVersion":"2025-11-25","capabilities":{},"clientInfo":{"name":"VFX-MCP-validation","version":"1.0"}}})
 out["initialize"]=recv()
 send({"jsonrpc":"2.0","method":"notifications/initialized","params":{}})
 send({"jsonrpc":"2.0","id":2,"method":"tools/list","params":{}})
 listed=recv();out["tools"]=[t["name"] for t in listed.get("result",{}).get("tools",[])]
 out["capabilities"]=call(3,"vfx_capabilities",{}).get("result",{})
 source=str(Path(r"C:\davinci ai\_VideoProductionStudio\_StudioEngine\ComfyUI\input\Morning_RIFE_Test_Source.mp4"))
 out["probe"]=call(4,"vfx_probe",{"source":source}).get("result",{})
 master=str(root/"09_Exports"/"FFmpeg_StudioEngine"/"Longform_16x9"/"03_Monsoon_Miles.mp4")
 out["video2x_rife_tool_call"]=call(5,"video2x_rife_slow_motion",{"source":master,"start_s":12.0,"duration_s":4.0,"output_name":"Morning_Video2X_RIFE_Validation","width":1280,"height":720})
except Exception as e:
 out["mcp_test_error"]=repr(e)
finally:
 try:p.stdin.close()
 except:pass
 try:p.terminate()
 except:pass
# collect file-level QC for the MCP-created Video2X file
try:
 r=out.get("video2x_rife_tool_call",{}).get("result",{})
 txt=(r.get("content") or [{}])[0].get("text","")
 try:data=json.loads(txt)
 except:data={}
 f=Path(data.get("final_output","")) if data.get("final_output") else None
 if f and f.exists():
  ffmpeg=r"C:\Users\AMITH REDDY YANALA\AppData\Local\Microsoft\WinGet\Links\ffmpeg.exe"
  dec=subprocess.run([ffmpeg,"-hide_banner","-v","error","-i",str(f),"-f","null","-"],capture_output=True,text=True,timeout=180)
  out["video2x_file_qc"]={"path":str(f),"bytes":f.stat().st_size,"decode_returncode":dec.returncode,"stderr":dec.stderr[:1000],"mcp_status":data.get("status")}
except Exception as e:out["video2x_qc_error"]=repr(e)
# Obscura research is a separate readonly browser tool, not a media editor. Run its official-docs research with UTF-8 enabled.
if obscura.exists():
 env2=os.environ.copy();env2["PYTHONIOENCODING"]="utf-8";env2["PYTHONUTF8"]="1"
 try:
  q=subprocess.run([r"C:\Users\AMITH REDDY YANALA\miniconda3\python.exe",str(obscura)],capture_output=True,text=True,encoding="utf-8",errors="replace",timeout=300,env=env2)
  out["obscura_research"]={"exit":q.returncode,"stdout":q.stdout[-4000:],"stderr":q.stderr[-2000:],"report_exists":(root/"12_Reports"/"obscura_vfx_research.json").exists()}
 except Exception as e:out["obscura_research_error"]=repr(e)
out["completed"]=time.strftime("%Y-%m-%dT%H:%M:%S")
report.write_text(json.dumps(out,indent=2,ensure_ascii=False),encoding="utf-8")
print(json.dumps(out,indent=2,ensure_ascii=False)[:26000])
