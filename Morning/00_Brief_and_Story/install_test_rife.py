import hashlib,json,time,uuid,shutil,subprocess,urllib.request,urllib.error
from pathlib import Path
root=Path(r"C:\davinci ai\_VideoProductionStudio")
comfy=root/"_StudioEngine"/"ComfyUI"
modeldir=comfy/"models"/"frame_interpolation";modeldir.mkdir(parents=True,exist_ok=True)
model=modeldir/"rife_v4.26.safetensors"
url="https://huggingface.co/Comfy-Org/Frame-Interpolation/resolve/main/frame_interpolation/rife_v4.26.safetensors"
expected="151874592c877740e5db11522f4514df569eeafb0a0fcb2696f16e9e8d317c94"
report=root/"Morning"/"12_Reports"/"rife_install_and_test.json"
base="http://127.0.0.1:8188"
def get(path):
 with urllib.request.urlopen(base+path,timeout=30) as r:return json.loads(r.read().decode())
def post(path,obj):
 req=urllib.request.Request(base+path,data=json.dumps(obj).encode(),headers={"Content-Type":"application/json"})
 with urllib.request.urlopen(req,timeout=60) as r:return json.loads(r.read().decode())
def sha256(path):
 h=hashlib.sha256()
 with open(path,"rb") as f:
  for b in iter(lambda:f.read(4*1024*1024),b""):h.update(b)
 return h.hexdigest()
state={"status":"installing","model_url":url,"expected_sha256":expected}
if not model.exists() or model.stat().st_size<20_000_000:
 tmp=model.with_suffix(".download")
 try:
  req=urllib.request.Request(url,headers={"User-Agent":"MorningStudio/1.0"})
  with urllib.request.urlopen(req,timeout=180) as r,tmp.open("wb") as f:shutil.copyfileobj(r,f)
  digest=sha256(tmp)
  if digest!=expected:raise RuntimeError("RIFE model SHA-256 mismatch: "+digest)
  tmp.replace(model)
 except Exception as e:
  state.update({"status":"download_failed","error":repr(e)})
  report.write_text(json.dumps(state,indent=2),encoding="utf-8")
  raise
digest=sha256(model)
state.update({"status":"model_installed","model":str(model),"bytes":model.stat().st_size,"sha256":digest})
schema={}
for n in ["VHS_LoadVideoFFmpeg","FrameInterpolationModelLoader","FrameInterpolate","VHS_VideoCombine"]:
 d=get("/object_info/"+n)[n]
 schema[n]={"input_order":d.get("input_order"),"input":d.get("input"),"output":d.get("output"),"output_name":d.get("output_name")}
state["node_schema"]=schema
state["loader_options"]=schema["FrameInterpolationModelLoader"].get("input",{}).get("required",{}).get("model_name")
report.write_text(json.dumps(state,indent=2),encoding="utf-8")
# Prepare a source clip from existing Morning output; keep it as an independent VFX sample.
ffmpeg=r"C:\Users\AMITH REDDY YANALA\AppData\Local\Microsoft\WinGet\Links\ffmpeg.exe"
ffprobe=r"C:\Users\AMITH REDDY YANALA\AppData\Local\Microsoft\WinGet\Links\ffprobe.exe"
source=root/"Morning"/"09_Exports"/"FFmpeg_StudioEngine"/"Longform_16x9"/"03_Monsoon_Miles.mp4"
inp=comfy/"input"/"Morning_RIFE_Test_Source.mp4"
cmd=[ffmpeg,"-hide_banner","-loglevel","error","-ss","12","-i",str(source),"-t","4","-vf","fps=30,scale=1280:720:flags=lanczos","-an","-c:v","libx264","-preset","fast","-crf","18","-pix_fmt","yuv420p","-movflags","+faststart","-y",str(inp)]
cp=subprocess.run(cmd,capture_output=True,text=True,timeout=180)
if cp.returncode:raise RuntimeError(cp.stderr)
# Confirm selected model is exposed before submitting.
opt=schema["FrameInterpolationModelLoader"].get("input",{}).get("required",{}).get("model_name",[])
options=opt[1].get("options",[]) if isinstance(opt,list) and len(opt)>1 else []
if options and model.name not in options:raise RuntimeError("Model is not listed by the live ComfyUI loader: "+repr(options))
prompt={
 "1":{"class_type":"VHS_LoadVideoFFmpeg","inputs":{"video":inp.name,"force_rate":30.0,"custom_width":1280,"custom_height":720,"frame_load_cap":120,"start_time":0.0,"format":"None"}},
 "2":{"class_type":"FrameInterpolationModelLoader","inputs":{"model_name":model.name}},
 "3":{"class_type":"FrameInterpolate","inputs":{"interp_model":["2",0],"images":["1",0],"multiplier":2}},
 "4":{"class_type":"VHS_VideoCombine","inputs":{"images":["3",0],"frame_rate":30.0,"loop_count":0,"filename_prefix":"Morning/VFX_RIFE_SlowMotion_2x","format":"video/nvenc_h264-mp4","pix_fmt":"yuv420p","bitrate":15,"megabit":True,"save_metadata":True,"pingpong":False,"save_output":True}}
}
state.update({"status":"submitting","source":str(source),"test_input":str(inp),"workflow":prompt})
try:res=post("/prompt",{"prompt":prompt,"client_id":str(uuid.uuid4())})
except urllib.error.HTTPError as e:
 body=e.read().decode(errors="replace")
 state.update({"status":"submit_failed","http_error":e.code,"details":body})
 report.write_text(json.dumps(state,indent=2),encoding="utf-8")
 raise RuntimeError(body)
pid=res["prompt_id"]
state.update({"status":"queued","prompt_id":pid,"queued_at":time.strftime("%Y-%m-%dT%H:%M:%S")})
report.write_text(json.dumps(state,indent=2),encoding="utf-8")
print("RIFE_PROMPT",pid,flush=True)
for i in range(360):
 time.sleep(2)
 try:hist=get("/history/"+pid)
 except Exception:continue
 entry=hist.get(pid)
 if not entry:continue
 st=entry.get("status",{});ss=st.get("status_str","")
 if st.get("completed") or ss in ("success","completed"):
  raw=None
  for node in entry.get("outputs",{}).values():
   for group in ("gifs","videos","images"):
    for item in node.get(group,[]):
     fn=item.get("filename")
     if fn:
      f=comfy/item.get("type","output")/item.get("subfolder","")/fn
      if f.exists() and f.suffix.lower() in (".mp4",".mov",".mkv"):raw=f
  if not raw:
   state.update({"status":"completed_no_video_file","outputs":entry.get("outputs")})
   report.write_text(json.dumps(state,indent=2),encoding="utf-8")
   print("RIFE_DONE_NO_OUTPUT",json.dumps(state["outputs"]),flush=True);break
  outdir=root/"Morning"/"05_VFX_and_Generative"/"Frame_Generated";outdir.mkdir(parents=True,exist_ok=True)
  silent=outdir/"Morning_RIFE_SlowMotion_2x_silent.mp4";shutil.copy2(raw,silent)
  # Build the actual 2x slow-motion output: interpolated video remains at 30fps; source audio is slowed to half speed.
  final=outdir/"Morning_RIFE_SlowMotion_2x.mp4"
  merge=[ffmpeg,"-hide_banner","-loglevel","error","-i",str(silent),"-i",str(inp),"-filter:a","atempo=0.5","-map","0:v:0","-map","1:a:0?","-c:v","copy","-c:a","aac","-b:a","192k","-shortest","-movflags","+faststart","-y",str(final)]
  # Input sample is silent by construction; audio is taken instead from the matching four-second range of the source master.
  merge[-10:-9]=[] if False else merge[-10:-9]
  if subprocess.run([ffprobe,"-v","error","-show_entries","stream=codec_type","-of","json",str(inp)],capture_output=True,text=True).stdout.find("audio")==-1:
   merge=[ffmpeg,"-hide_banner","-loglevel","error","-i",str(silent),"-ss","12","-i",str(source),"-filter:a","atempo=0.5","-map","0:v:0","-map","1:a:0","-c:v","copy","-c:a","aac","-b:a","192k","-shortest","-movflags","+faststart","-y",str(final)]
  mcp=subprocess.run(merge,capture_output=True,text=True,timeout=240)
  if mcp.returncode:raise RuntimeError("Audio merge failed: "+mcp.stderr)
  v=json.loads(subprocess.check_output([ffprobe,"-v","error","-show_entries","format=duration:stream=codec_type,width,height,avg_frame_rate","-of","json",str(final)],text=True))
  state.update({"status":"completed","comfy_output":str(raw),"silent_interpolation_output":str(silent),"final_slowmotion_output":str(final),"final_bytes":final.stat().st_size,"final_probe":v,"expected_input_frames":120,"expected_output_frames":239,"finished_at":time.strftime("%Y-%m-%dT%H:%M:%S")})
  report.write_text(json.dumps(state,indent=2),encoding="utf-8")
  print("RIFE_COMPLETED",json.dumps({"file":str(final),"bytes":final.stat().st_size,"probe":v}),flush=True)
  break
 if ss in ("error","failed"):
  state.update({"status":"failed","outputs":entry.get("outputs"),"messages":entry.get("messages")})
  report.write_text(json.dumps(state,indent=2),encoding="utf-8")
  print("RIFE_FAILED",json.dumps(state),flush=True);break
else:
 state.update({"status":"pending_timeout"})
 report.write_text(json.dumps(state,indent=2),encoding="utf-8")
 print("RIFE_PENDING",pid,flush=True)
