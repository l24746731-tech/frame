import json, urllib.request, time, uuid, shutil
from pathlib import Path
base="http://127.0.0.1:8188"
def get(path):
 with urllib.request.urlopen(base+path,timeout=30) as r:return json.loads(r.read().decode())
def post(path,obj):
 req=urllib.request.Request(base+path,data=json.dumps(obj).encode(),headers={"Content-Type":"application/json"})
 with urllib.request.urlopen(req,timeout=60) as r:return json.loads(r.read().decode())
prompt={
 "1":{"class_type":"VHS_LoadVideoFFmpeg","inputs":{
  "video":"Morning_SlowMo_Source.mp4","force_rate":30.0,"custom_width":1280,"custom_height":720,
  "frame_load_cap":120,"start_time":0.0,"format":"None"
 }},
 "2":{"class_type":"RTXVideoFrameGeneration","inputs":{
  "images":["1",0],
  "generation_type":{"generation_type":"frame rate multiplier","multiplier":2},
  "mode":"MEDIUM","automatic_shot_change_detection":True,"shot_change":False,"image_encoding":"8-bit RGB"
 }},
 "3":{"class_type":"VHS_VideoCombine","inputs":{
  "images":["2",0],"frame_rate":30.0,"loop_count":0,
  "filename_prefix":"Morning/VFX_SlowMotion_2x",
  "format":"video/nvenc_h264-mp4","pix_fmt":"yuv420p","bitrate":12,"megabit":True,
  "save_metadata":True,"pingpong":False,"save_output":True
 }}
}
report=Path(r"C:\davinci ai\_VideoProductionStudio\Morning\12_Reports\comfy_slowmo_run_v4.json")
state={"status":"submitting","workflow":prompt}
try:res=post("/prompt",{"prompt":prompt,"client_id":str(uuid.uuid4())})
except Exception as e:
 state.update({"status":"submit_failed","error":repr(e)})
 report.write_text(json.dumps(state,indent=2),encoding="utf-8")
 raise
pid=res["prompt_id"];state.update({"status":"queued","prompt_id":pid,"submitted_at":time.strftime("%Y-%m-%dT%H:%M:%S")})
report.write_text(json.dumps(state,indent=2),encoding="utf-8")
print("SLOWMO_PROMPT",pid,flush=True)
for i in range(300):
 time.sleep(2)
 try:hist=get("/history/"+pid)
 except Exception:continue
 entry=hist.get(pid)
 if not entry:continue
 st=entry.get("status",{});ss=st.get("status_str","")
 if st.get("completed") or ss in ("success","completed"):
  saved=[]
  for node in entry.get("outputs",{}).values():
   for group in ("gifs","videos","images"):
    for item in node.get(group,[]):
     fn=item.get("filename")
     if not fn:continue
     f=Path(r"C:\davinci ai\_VideoProductionStudio\_StudioEngine\ComfyUI")/item.get("type","output")/item.get("subfolder","")/fn
     if f.exists():
      dst=Path(r"C:\davinci ai\_VideoProductionStudio\Morning\05_VFX_and_Generative\Frame_Generated")/("Morning_SlowMotion_2x"+f.suffix)
      shutil.copy2(f,dst);saved.append({"path":str(dst),"bytes":dst.stat().st_size})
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
