import json,subprocess,time
from pathlib import Path
root=Path(r"C:\davinci ai\_VideoProductionStudio")
exe=Path(r"C:\Tools\Obscura\VideoProductionStudio\tools\video2x-6.4.0\video2x.exe")
src=root/"_StudioEngine"/"ComfyUI"/"input"/"Morning_RIFE_Test_Source.mp4"
out=root/"Morning"/"05_VFX_and_Generative"/"Frame_Generated"/"Video2X_RIFE_2x_60fps.mp4"
report=root/"Morning"/"12_Reports"/"video2x_rife_test.json"
if not exe.exists() or not src.exists():raise SystemExit("Video2X executable or test clip missing")
cmd=[str(exe),"-i",str(src),"-o",str(out),"-m","2","-p","rife","--rife-model","rife-v4.26","-d","1","-c","libx264","-e","crf=17","-e","preset=fast"]
state={"command":cmd,"source":str(src),"output":str(out),"gpu_index":1,"start":time.strftime("%Y-%m-%dT%H:%M:%S")}
p=subprocess.run(cmd,capture_output=True,text=True,encoding="utf-8",errors="replace",timeout=600)
state.update({"exit_code":p.returncode,"stdout":p.stdout[-7000:],"stderr":p.stderr[-7000:],"completed":time.strftime("%Y-%m-%dT%H:%M:%S")})
if out.exists():
 ffprobe=r"C:\Users\AMITH REDDY YANALA\AppData\Local\Microsoft\WinGet\Links\ffprobe.exe"
 q=subprocess.run([ffprobe,"-v","error","-show_entries","format=duration,size:stream=codec_type,codec_name,width,height,avg_frame_rate,sample_rate","-of","json",str(out)],capture_output=True,text=True,timeout=45)
 state["probe"]=json.loads(q.stdout) if q.returncode==0 else {"error":q.stderr}
 ffmpeg=r"C:\Users\AMITH REDDY YANALA\AppData\Local\Microsoft\WinGet\Links\ffmpeg.exe"
 d=subprocess.run([ffmpeg,"-hide_banner","-v","error","-i",str(out),"-f","null","-"],capture_output=True,text=True,timeout=180)
 state["decode"]={"returncode":d.returncode,"stderr":d.stderr[:2000]}
state["status"]="passed" if p.returncode==0 and out.exists() and state.get("decode",{}).get("returncode")==0 else "failed"
report.write_text(json.dumps(state,indent=2),encoding="utf-8")
print(json.dumps(state,indent=2)[:18000])
