from pathlib import Path
import importlib.util,subprocess,json,math,sys,os
WORK=Path(r"C:\davinci ai\_VideoProductionStudio"); SCRIPT=WORK/"tools"/"render_travel_edits.py"
sp=importlib.util.spec_from_file_location("edits",SCRIPT); m=importlib.util.module_from_spec(sp); sp.loader.exec_module(m)
FF=r"C:\Users\AMITH REDDY YANALA\AppData\Local\Microsoft\WinGet\Links\ffmpeg.exe"
FP=r"C:\Users\AMITH REDDY YANALA\AppData\Local\Microsoft\WinGet\Links\ffprobe.exe"
P=m.PHOTO_DIR
PROXY=WORK/"05_MakeMyClip"/"photo_proxies"
items={}
for edit in m.EDITS:
 for s in edit["segments"]:
  if s["kind"]=="photo": items[Path(s["file"]).stem]=s
print("Unique photos required",len(items),flush=True)
results=[]
for idx,(stem,s) in enumerate(items.items(),1):
 src=P/(stem+".jpg")
 if not src.exists():
  copied=P/(stem+" - Copy.jpg")
  if copied.exists(): src=copied
 if not src.exists(): print("MISSING",stem,flush=True); continue
 for kind,W,H,FPS in [("landscape",1920,1080,24),("portrait",1080,1920,30)]:
  d=PROXY/kind; d.mkdir(parents=True,exist_ok=True); out=d/(stem+".mp4")
  dur=float(s["duration"])
  if out.exists() and out.stat().st_size>50000:
   continue
  if W>H:
   vf=(f"split=2[bg][fg];[bg]scale={W}:{H}:force_original_aspect_ratio=increase,crop={W}:{H},gblur=sigma=22,eq=brightness=-0.15:saturation=0.78[bb];"
       f"[fg]scale={W-80}:{H-80}:force_original_aspect_ratio=decrease[ff];[bb][ff]overlay=(W-w)/2:(H-h)/2,setsar=1,fps={FPS},format=yuv420p")
  else:
   vf=(f"split=2[bg][fg];[bg]scale={W}:{H}:force_original_aspect_ratio=increase,crop={W}:{H},gblur=sigma=26,eq=brightness=-0.16:saturation=0.75[bb];"
       f"[fg]scale={W-44}:{H-80}:force_original_aspect_ratio=decrease[ff];[bb][ff]overlay=(W-w)/2:(H-h)/2,setsar=1,fps={FPS},format=yuv420p")
  cmd=[FF,"-y","-hide_banner","-loglevel","error","-loop","1","-framerate",str(FPS),"-t",f"{dur:.3f}","-i",str(src),"-vf",vf,"-an","-c:v","h264_nvenc","-preset","p4","-cq","25","-b:v","0","-pix_fmt","yuv420p","-movflags","+faststart",str(out)]
  r=subprocess.run(cmd,capture_output=True,text=True,timeout=180)
  if r.returncode: print("ERR",stem,kind,r.stderr[-500:],flush=True); continue
  results.append({"stem":stem,"kind":kind,"path":str(out),"duration":dur,"bytes":out.stat().st_size})
 print(f"[{idx}/{len(items)}] {stem}",flush=True)
( WORK/"05_MakeMyClip"/"photo_proxy_manifest.json").write_text(json.dumps(results,indent=2),encoding="utf-8")
print("DONE",len(results),"proxy files",flush=True)
