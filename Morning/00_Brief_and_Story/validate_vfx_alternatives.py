import os,subprocess,json,time,threading,queue
from pathlib import Path
base=Path(r"C:\davinci ai\_VideoProductionStudio")
morning=base/"Morning";reports=morning/"12_Reports"
video2x=Path(r"C:\Tools\Obscura\VideoProductionStudio\tools\video2x-6.4.0\video2x.exe")
rife=Path(r"C:\Tools\Obscura\VideoProductionStudio\tools\rife_slow_motion.py")
ffprobe=r"C:\Users\AMITH REDDY YANALA\AppData\Local\Microsoft\WinGet\Links\ffprobe.exe"
sample=morning/"_StudioEngine"/"ComfyUI"/"input"/"Morning_RIFE_Test_Source.mp4"
rife_out=morning/"05_VFX_and_Generative"/"Frame_Generated"/"Morning_RIFE_SlowMotion_2x.mp4"
res={"video2x_exe_exists":video2x.exists(),"rife_mcp_script_exists":rife.exists()}
for name,args in [("version",["--version"]),("devices",["--list-devices"])]:
 try:
  p=subprocess.run([str(video2x)]+args,capture_output=True,text=True,encoding="utf-8",errors="replace",timeout=45)
  res["video2x_"+name]={"exit":p.returncode,"stdout":p.stdout[:5000],"stderr":p.stderr[:2500]}
 except Exception as e:res["video2x_"+name]={"error":repr(e)}
# Verify RIFE delivered sample: probe and full decode.
if rife_out.exists():
 probe=subprocess.run([ffprobe,"-v","error","-show_entries","format=duration,size:stream=codec_type,codec_name,width,height,avg_frame_rate,sample_rate,channels","-of","json",str(rife_out)],capture_output=True,text=True,timeout=30)
 res["rife_sample_probe"]=json.loads(probe.stdout) if probe.returncode==0 else {"error":probe.stderr}
 ffmpeg=r"C:\Users\AMITH REDDY YANALA\AppData\Local\Microsoft\WinGet\Links\ffmpeg.exe"
 dec=subprocess.run([ffmpeg,"-hide_banner","-v","error","-i",str(rife_out),"-f","null","-"],capture_output=True,text=True,timeout=180)
 res["rife_sample_decode"]={"returncode":dec.returncode,"stderr":dec.stderr[:1500]}
 # Contact sheet original vs interpolated sample.
 contact=morning/"11_Comparison_and_Review"/"rife_slowmotion_before_after.jpg"
 snaps=[]
 for k,t in enumerate([0.5,2.0,4.0,6.0],1):
  for suffix,f in [("source",sample),("rife",rife_out)]:
   jpg=contact.parent/f"rife_{k}_{suffix}.jpg"
   subprocess.run([ffmpeg,"-hide_banner","-loglevel","error","-ss",str(t if suffix=="rife" else min(t/2,3.8)),"-i",str(f),"-frames:v","1","-vf","scale=480:270:force_original_aspect_ratio=decrease,pad=480:270:(ow-iw)/2:(oh-ih)/2","-y",str(jpg)],capture_output=True,timeout=60)
   if jpg.exists():snaps.append(str(jpg))
 try:
  from PIL import Image,ImageDraw
  w,h=980,4*300
  sheet=Image.new("RGB",(w,h),(20,22,26));d=ImageDraw.Draw(sheet)
  for i,t in enumerate([0.5,2.0,4.0,6.0]):
   for j,suffix in enumerate(["source","rife"]):
    f=contact.parent/f"rife_{i+1}_{suffix}.jpg"
    if f.exists():
     im=Image.open(f).convert("RGB");sheet.paste(im,(j*490,i*300+25))
     d.text((j*490+8,i*300+5),f"{suffix.upper()} @ {t if suffix=='rife' else t/2:.1f}s",fill="white")
  sheet.save(contact,quality=92)
  res["rife_contact_sheet"]=str(contact)
 except Exception as e:res["contact_error"]=repr(e)
# Probe VFX MCP stdio. Set UTF-8 so Windows console can serialize glyphs.
env=os.environ.copy();env["PYTHONIOENCODING"]="utf-8";env["PYTHONUTF8"]="1"
p=subprocess.Popen([r"C:\Users\AMITH REDDY YANALA\miniconda3\python.exe",str(rife),"--mcp"],stdin=subprocess.PIPE,stdout=subprocess.PIPE,stderr=subprocess.PIPE,text=True,encoding="utf-8",errors="replace",bufsize=1,env=env)
def recv(timeout=45):
 q=queue.Queue()
 threading.Thread(target=lambda:q.put(p.stdout.readline()),daemon=True).start()
 try:s=q.get(timeout=timeout)
 except queue.Empty:raise TimeoutError("RIFE MCP timed out")
 if not s:raise RuntimeError("RIFE MCP closed stdout")
 return json.loads(s)
def send(obj):p.stdin.write(json.dumps(obj)+"\n");p.stdin.flush()
try:
 send({"jsonrpc":"2.0","id":1,"method":"initialize","params":{"protocolVersion":"2025-11-25","capabilities":{},"clientInfo":{"name":"VFX-MCP-smoke-test","version":"1"}}})
 res["vfx_mcp_initialize"]=recv()
 send({"jsonrpc":"2.0","method":"notifications/initialized","params":{}})
 send({"jsonrpc":"2.0","id":2,"method":"tools/list","params":{}})
 listing=recv();res["vfx_mcp_tools"]=[t.get("name") for t in listing.get("result",{}).get("tools",[])]
 send({"jsonrpc":"2.0","id":3,"method":"tools/call","params":{"name":"vfx_capabilities","arguments":{}}})
 res["vfx_mcp_capabilities"]=recv()
except Exception as e:res["vfx_mcp_error"]=repr(e)
finally:
 try:p.stdin.close()
 except:pass
 p.terminate()
reports.mkdir(parents=True,exist_ok=True)
(reports/"vfx_alternative_validation.json").write_text(json.dumps(res,indent=2,ensure_ascii=False),encoding="utf-8")
print(json.dumps(res,indent=2,ensure_ascii=False)[:22000])
