import json, time, uuid, shutil, urllib.request, urllib.error
from pathlib import Path

base="http://127.0.0.1:8188"
comfy=Path(r"C:\davinci ai\_VideoProductionStudio\_StudioEngine\ComfyUI")
src=comfy/"input"/"Morning_SlowMo_Source.mp4"
outdir=Path(r"C:\davinci ai\_VideoProductionStudio\Morning\05_VFX_and_Generative\Frame_Generated")
outdir.mkdir(parents=True,exist_ok=True)
log=Path(r"C:\davinci ai\_VideoProductionStudio\Morning\12_Reports\comfy_slowmo_run.json")

prompt={
 "1":{"class_type":"LoadVideo","inputs":{"file":"Morning_SlowMo_Source.mp4"}},
 "2":{"class_type":"GetVideoComponents","inputs":{"video":["1",0]}},
 "3":{"class_type":"RTXVideoFrameGeneration","inputs":{
     "images":["2",0],
     "generation_type":{"type":"frame rate multiplier","multiplier":2},
     "mode":"MEDIUM",
     "automatic_shot_change_detection":True,
     "shot_change":False,
     "image_encoding":"8-bit RGB"
 }},
 "4":{"class_type":"VHS_VideoCombine","inputs":{
     "images":["3",0],
     "frame_rate":30.0,
     "loop_count":0,
     "filename_prefix":"Morning/VFX_SlowMotion_2x",
     "format":"video/nvenc_h264-mp4",
     "pix_fmt":"yuv420p",
     "bitrate":12,
     "megabit":True,
     "save_metadata":True,
     "pingpong":False,
     "save_output":True
 }}
}
def post(path,obj):
    data=json.dumps(obj).encode()
    req=urllib.request.Request(base+path,data=data,headers={"Content-Type":"application/json"})
    with urllib.request.urlopen(req,timeout=30) as r: return json.loads(r.read().decode())
def get(path):
    with urllib.request.urlopen(base+path,timeout=30) as r: return json.loads(r.read().decode())

if not src.exists(): raise SystemExit("Slow-motion sample source missing")
try:
    res=post("/prompt",{"prompt":prompt,"client_id":str(uuid.uuid4())})
except urllib.error.HTTPError as e:
    body=e.read().decode(errors="replace")
    log.write_text(json.dumps({"status":"submit_failed","http":e.code,"error":body},indent=2),encoding="utf-8")
    raise SystemExit(body)
pid=res["prompt_id"]
state={"status":"queued","prompt_id":pid,"source":str(src),"requested":"2x RTX frame interpolation; play interpolated frames at original 30 fps to double duration","submitted_at":time.strftime("%Y-%m-%dT%H:%M:%S")}
log.write_text(json.dumps(state,indent=2),encoding="utf-8")
print("COMFY_PROMPT_ID",pid,flush=True)
for i in range(240):
    time.sleep(2)
    try:
        hist=get("/history/"+pid)
    except Exception:
        continue
    entry=hist.get(pid)
    if not entry: continue
    status=entry.get("status",{})
    st=status.get("status_str","")
    if status.get("completed") or st in ("success","completed"):
        outputs=entry.get("outputs",{})
        saved=[]
        for node_id,node in outputs.items():
            for group in ("gifs","videos","images"):
                for item in node.get(group,[]):
                    fn=item.get("filename")
                    sub=item.get("subfolder","")
                    typ=item.get("type","output")
                    if not fn: continue
                    f=comfy/typ/sub/fn
                    if f.exists():
                        dst=outdir/("Morning_SlowMotion_2x"+f.suffix)
                        shutil.copy2(f,dst)
                        saved.append({"source":str(f),"output":str(dst),"bytes":dst.stat().st_size})
        state.update({"status":"completed","outputs":outputs,"copied":saved,"finished_at":time.strftime("%Y-%m-%dT%H:%M:%S")})
        log.write_text(json.dumps(state,indent=2),encoding="utf-8")
        print("COMFY_SLOWMO_DONE",json.dumps(saved),flush=True)
        break
    if st in ("error","failed"):
        state.update({"status":"failed","outputs":entry.get("outputs"),"messages":entry.get("messages")})
        log.write_text(json.dumps(state,indent=2),encoding="utf-8")
        print("COMFY_SLOWMO_FAILED",json.dumps(state),flush=True)
        break
else:
    state["status"]="pending_timeout"
    log.write_text(json.dumps(state,indent=2),encoding="utf-8")
    print("COMFY_SLOWMO_PENDING",pid,flush=True)
