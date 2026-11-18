import subprocess, json, time, uuid, shutil, urllib.request, re
from pathlib import Path
root=Path(r"C:\davinci ai\_VideoProductionStudio")
comfy=root/"_StudioEngine"/"ComfyUI"
morning=root/"Morning"
ffmpeg=r"C:\Users\AMITH REDDY YANALA\AppData\Local\Microsoft\WinGet\Links\ffmpeg.exe"
source=morning/"09_Exports"/"FFmpeg_StudioEngine"/"Longform_16x9"/"03_Monsoon_Miles.mp4"
inp=comfy/"input"/"Morning_SlowMo_Source.mp4"
outdir=morning/"05_VFX_and_Generative"/"Frame_Generated";outdir.mkdir(parents=True,exist_ok=True)
report=morning/"12_Reports"/"comfy_slowmo_run_v2.json"
# Make a short clean H.264 30fps SDR sample from an already rendered output.
cmd=[ffmpeg,"-hide_banner","-loglevel","error","-ss","12","-i",str(source),"-t","4","-vf","fps=30,scale=1280:720:flags=lanczos","-an","-c:v","libx264","-preset","fast","-crf","18","-pix_fmt","yuv420p","-movflags","+faststart","-y",str(inp)]
cp=subprocess.run(cmd,capture_output=True,text=True,timeout=180)
if cp.returncode: raise RuntimeError(cp.stderr)
probe=subprocess.run([r"C:\Users\AMITH REDDY YANALA\AppData\Local\Microsoft\WinGet\Links\ffprobe.exe","-v","error","-show_entries","format=duration:stream=codec_name,width,height,avg_frame_rate","-of","json",str(inp)],capture_output=True,text=True,timeout=30)
if probe.returncode: raise RuntimeError(probe.stderr)
meta=json.loads(probe.stdout)
(base:=morning/"12_Reports"/"slowmo_source_probe.json").write_text(json.dumps(meta,indent=2),encoding="utf-8")
baseurl="http://127.0.0.1:8188"
def post(path,obj):
 req=urllib.request.Request(baseurl+path,data=json.dumps(obj).encode(),headers={"Content-Type":"application/json"})
 with urllib.request.urlopen(req,timeout=60) as r:return json.loads(r.read().decode())
def get(path):
 with urllib.request.urlopen(baseurl+path,timeout=60) as r:return json.loads(r.read().decode())
# LoadVideo -> frames/audio/fps -> NVIDIA frame generation -> MP4 at original fps (2x playback duration).
prompt={
 "1":{"class_type":"LoadVideo","inputs":{"file":"Morning_SlowMo_Source.mp4"}},
 "2":{"class_type":"GetVideoComponents","inputs":{"video":["1",0]}},
 "3":{"class_type":"RTXVideoFrameGeneration","inputs":{
  "images":["2",0],
  "generation_type":{"type":"frame rate multiplier","multiplier":2},
  "mode":"MEDIUM","automatic_shot_change_detection":True,"shot_change":False,"image_encoding":"8-bit RGB"
 }},
 "4":{"class_type":"VHS_VideoCombine","inputs":{
  "images":["3",0],"frame_rate":30.0,"loop_count":0,
  "filename_prefix":"Morning/VFX_SlowMotion_2x",
  "format":"video/nvenc_h264-mp4","pix_fmt":"yuv420p","bitrate":12,"megabit":True,
  "save_metadata":True,"pingpong":False,"save_output":True
 }}
}
state={"status":"prepared","source":str(source),"input":str(inp),"input_probe":meta,"graph":prompt,"submitted_at":time.strftime("%Y-%m-%dT%H:%M:%S")}
try:
 res=post("/prompt",{"prompt":prompt,"client_id":str(uuid.uuid4())})
except Exception as e:
 state.update({"status":"submit_failed","error":repr(e)})
 report.write_text(json.dumps(state,indent=2),encoding="utf-8");raise
pid=res["prompt_id"];state.update({"status":"queued","prompt_id":pid})
report.write_text(json.dumps(state,indent=2),encoding="utf-8")
print("SLOWMO_PROMPT",pid,flush=True)
for i in range(300):
 time.sleep(2)
 try: hist=get("/history/"+pid)
 except Exception:continue
 entry=hist.get(pid)
 if not entry:continue
 st=entry.get("status",{}); ss=st.get("status_str","")
 if st.get("completed") or ss in ("success","completed"):
  saved=[]
  for node in entry.get("outputs",{}).values():
   for group in ("gifs","videos","images"):
    for item in node.get(group,[]):
     fn=item.get("filename")
     if not fn:continue
     f=comfy/item.get("type","output")/item.get("subfolder","")/fn
     if f.exists():
      dst=outdir/("Morning_SlowMotion_2x"+f.suffix);shutil.copy2(f,dst)
      saved.append({"path":str(dst),"bytes":dst.stat().st_size})
  state.update({"status":"completed","saved":saved,"finished_at":time.strftime("%Y-%m-%dT%H:%M:%S")})
  report.write_text(json.dumps(state,indent=2),encoding="utf-8")
  print("SLOWMO_COMPLETED",json.dumps(saved),flush=True);break
 if ss in ("error","failed"):
  state.update({"status":"failed","messages":entry.get("messages"),"outputs":entry.get("outputs")})
  report.write_text(json.dumps(state,indent=2),encoding="utf-8")
  print("SLOWMO_FAILED",json.dumps(state),flush=True);break
else:
 state["status"]="pending_timeout";report.write_text(json.dumps(state,indent=2),encoding="utf-8")
 print("SLOWMO_PENDING",pid,flush=True)
