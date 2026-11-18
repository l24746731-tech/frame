from __future__ import annotations
import json, os, shutil, subprocess, sys, threading, urllib.request, urllib.error, webbrowser
from pathlib import Path
from datetime import datetime
from http.server import ThreadingHTTPServer, BaseHTTPRequestHandler

ROOT=Path(r"C:\davinci ai").resolve()
ENGINE=ROOT/"_VideoProductionStudio"/"_StudioEngine"
COMFY=ENGINE/"ComfyUI"
PYTHON=COMFY/".venv"/"Scripts"/"python.exe"
COMFY_MAIN=COMFY/"main.py"
RESOLVE=Path(r"C:\Program Files\Blackmagic Design\DaVinci Resolve\Resolve.exe")
STUDIO_PYTHON=ENGINE/"studio_venv"/"Scripts"/"python.exe"
PIPELINE=ENGINE/"pipeline"/"studio_pipeline.py"
QUALITY_PIPELINE=ENGINE/"quality_pipeline.py"
WORK=ENGINE/"workspace"
V3_ROOT=ROOT/"_VideoProductionStudio"/"Morning"/"10_Cinematic_Studio_V3"
V3_EXPORT_ROOT=V3_ROOT/"03_Master_Exports"
V3_PACKAGE=V3_ROOT/"06_Reports"/"Cinematic_Studio_V3_Deliverables.zip"
V3_REPORT=V3_ROOT/"06_Reports"/"FRAME_Studio_Completion_Report.md"
INDEX=ENGINE/"index.html"
PORT=8777
state={"jobs":{},"last_analysis":None,"error":None}
lock=threading.RLock()

def local_json(url, timeout=3):
    try:
        with urllib.request.urlopen(url,timeout=timeout) as r: return json.loads(r.read().decode("utf-8"))
    except Exception: return None

def latest_report():
    base=WORK/"scans"
    if not base.exists(): return None
    dirs=sorted([p for p in base.iterdir() if p.is_dir()],key=lambda p:p.name,reverse=True)
    for folder in dirs:
        for name in ("studio_report.json","scan_report.json"):
            p=folder/name
            if p.exists():
                try:
                    d=json.loads(p.read_text(encoding="utf-8"))
                    return d
                except Exception: pass
    return None

def ollama_tags():
    d=local_json("http://127.0.0.1:11434/api/tags",3)
    return [m.get("name","") for m in d.get("models",[])] if d else []

def job_rows():
    rows={}
    for key,j in list(state["jobs"].items()):
        p=j.get("process")
        if p is not None:
            rc=p.poll()
            if rc is None: status="running"
            else:
                status="completed" if rc==0 else "failed"
                j["exit_code"]=rc
            j["status"]=status
        rows[key]={k:v for k,v in j.items() if k!="process"}
    return rows

def status():
    disk=shutil.disk_usage(ROOT)
    existing={}
    prior=ROOT/"_VideoProductionStudio"/"01_Analysis"/"analysis_overview.json"
    if prior.exists():
        try: existing=json.loads(prior.read_text(encoding="utf-8"))
        except Exception: pass
    deliverables=ROOT/"_VideoProductionStudio"/"06_Exports"
    if not deliverables.exists(): deliverables=ROOT/"_VideoProductionStudio"/"08_Deliverables"
    exports=sum(1 for p in deliverables.rglob("*") if p.is_file() and p.suffix.lower()==".mp4") if deliverables.exists() else 0
    comfy=local_json("http://127.0.0.1:8188/system_stats",3)
    tags=ollama_tags()
    latest=latest_report()
    wan_specs={"diffusion":(COMFY/"models"/"diffusion_models"/"wan2.2_ti2v_5B_fp16.safetensors",9.31*1024**3),
               "vae":(COMFY/"models"/"vae"/"wan2.2_vae.safetensors",1.31*1024**3),
               "text_encoder":(COMFY/"models"/"text_encoders"/"umt5_xxl_fp8_e4m3fn_scaled.safetensors",6.27*1024**3)}
    wan_details={}
    for key,(path,expected) in wan_specs.items():
        size=path.stat().st_size if path.exists() else 0
        wan_details[key]={"path":str(path),"bytes":size,"complete":size>=expected*0.995}
    wan_ready=all(x["complete"] for x in wan_details.values())
    import importlib.util
    packages=all(importlib.util.find_spec(x) is not None for x in ("scenedetect","cv2","faster_whisper","PIL","pillow_heif"))
    try:
        with lock: jobs=job_rows()
    except Exception: jobs={}
    resolve_mcp_package=Path(r"C:\Users\AMITH REDDY YANALA\AppData\Local\davinci-resolve-mcp\package.json")
    try: resolve_mcp_version=json.loads(resolve_mcp_package.read_text(encoding="utf-8")).get("version")
    except Exception: resolve_mcp_version=None
    sdxl=COMFY/"models"/"checkpoints"/"sd_xl_base_1.0.safetensors"
    sdxl_bytes=sdxl.stat().st_size if sdxl.exists() else 0
    return {"host":os.environ.get("COMPUTERNAME","Windows"),"free_gb":round(disk.free/1e9,1),
            "total_gb":round(disk.total/1e9,1),"resolve_version":"19.1.3.7 (installed; no project connected)",
            "resolve_touched":False,"resolve_mcp_installed":resolve_mcp_version is not None,
            "resolve_mcp_version":resolve_mcp_version,"resolve_mcp_registered_in_cowork":False,
            "sdxl_base_ready":sdxl_bytes>=6.8*1024**3,"sdxl_base_bytes":sdxl_bytes,
            "existing_analysis":{k:existing.get(k) for k in ("asset_count","video_count","photo_count","total_video_duration_min")},
            "existing_mp4_exports":exports,
            "v3_final_exports":sum(1 for folder in (V3_EXPORT_ROOT/"Longform_16x9_Final",V3_EXPORT_ROOT/"Shorts_9x16_Final") for p in folder.glob("*.mp4") if p.is_file()),
            "v3_package_ready":V3_PACKAGE.is_file(),
            "v3_package_bytes":V3_PACKAGE.stat().st_size if V3_PACKAGE.is_file() else 0,
            "v3_package_url":"/download/v3-package" if V3_PACKAGE.is_file() else None,"comfyui_installed":COMFY_MAIN.exists(),
            "comfyui_running":bool(comfy),"comfyui_version":(comfy or {}).get("system",{}).get("comfyui_version"),
            "comfyui_stats":(comfy or {}).get("devices",[]),"wan_models_ready":wan_ready,"wan_model_details":wan_details,"wan_downloaded_gb":round(sum(x["bytes"] for x in wan_details.values())/1e9,2),"videosuite_ready":(COMFY/"custom_nodes"/"ComfyUI-VideoHelperSuite").exists(),"kjnodes_ready":(COMFY/"custom_nodes"/"ComfyUI-KJNodes").exists(),"manager_blocked":True,"ollama_online":bool(tags),
            "ollama_models":tags,"vision_model_ready":any(x.startswith("qwen3.5:4b") or x.startswith("qwen3-vl:4b") for x in tags),
            "analysis_packages_ready":packages,"quality_pipeline_ready":QUALITY_PIPELINE.is_file(),
            "video2x_installed":(ENGINE/"tools"/"Video2X"/"runtime"/"video2x.exe").is_file(),
            "blender_installed":(ENGINE/"tools"/"Blender"/"runtime"/"blender-5.2.4-windows-x64"/"blender.exe").is_file(),
            "yunet_model_ready":(ENGINE/"models"/"face_detection_yunet_2023mar.onnx").is_file(),"last_analysis":latest,"jobs":jobs,
            "pipeline_path":str(PIPELINE),"workspace":str(WORK),"port":PORT}

def confined_folder(value):
    p=Path(value or ROOT).resolve()
    try: p.relative_to(ROOT)
    except ValueError: raise ValueError("Folder must be inside C:\\davinci ai.")
    if not p.exists() or not p.is_dir(): raise ValueError("Folder does not exist.")
    return p

def start_job(name, args):
    WORK.mkdir(parents=True,exist_ok=True); (WORK/"logs").mkdir(parents=True,exist_ok=True)
    with lock:
        old=state["jobs"].get(name)
        if old and old.get("process") and old["process"].poll() is None:
            raise RuntimeError(f"{name} is already running.")
        log=WORK/"logs"/f"{name}_{datetime.now().strftime('%Y%m%d_%H%M%S')}.log"
        stream=log.open("w",encoding="utf-8")
        cmd=[str(STUDIO_PYTHON),str(PIPELINE),*args]
        flags=getattr(subprocess,"CREATE_NO_WINDOW",0)
        proc=subprocess.Popen(cmd,cwd=str(ENGINE),stdout=stream,stderr=subprocess.STDOUT,
                              creationflags=flags,stdin=subprocess.DEVNULL)
        state["jobs"][name]={"name":name,"pid":proc.pid,"log":str(log),"started_at":datetime.now().isoformat(timespec="seconds"),
                             "status":"running","process":proc,"command":cmd}
        return {"started":True,"name":name,"pid":proc.pid,"log":str(log)}

def start_quality_job(args):
    WORK.mkdir(parents=True,exist_ok=True); (WORK/"logs").mkdir(parents=True,exist_ok=True)
    with lock:
        name="quality_reframe"
        old=state["jobs"].get(name)
        if old and old.get("process") and old["process"].poll() is None:
            raise RuntimeError("A quality/reframe batch is already running.")
        log=WORK/"logs"/f"{name}_{datetime.now().strftime('%Y%m%d_%H%M%S')}.log"
        stream=log.open("w",encoding="utf-8")
        cmd=[str(STUDIO_PYTHON),str(QUALITY_PIPELINE),*args]
        flags=getattr(subprocess,"CREATE_NO_WINDOW",0)
        proc=subprocess.Popen(cmd,cwd=str(ENGINE),stdout=stream,stderr=subprocess.STDOUT,
                              creationflags=flags,stdin=subprocess.DEVNULL)
        state["jobs"][name]={"name":name,"pid":proc.pid,"log":str(log),
             "started_at":datetime.now().isoformat(timespec="seconds"),"status":"running",
             "process":proc,"command":cmd}
        return {"started":True,"name":name,"pid":proc.pid,"log":str(log)}

def submit_comfy(workflow):
    body=json.dumps({"prompt":workflow,"client_id":"FRAME-STUDIO"}).encode("utf-8")
    req=urllib.request.Request("http://127.0.0.1:8188/prompt",data=body,
        headers={"Content-Type":"application/json"},method="POST")
    with urllib.request.urlopen(req,timeout=30) as r:
        return json.loads(r.read().decode("utf-8"))

def comfy_queue_busy():
    q=local_json("http://127.0.0.1:8188/queue",3) or {}
    return bool(q.get("queue_running") or q.get("queue_pending"))

class Handler(BaseHTTPRequestHandler):
    def log_message(self,*a): pass
    def send_json(self,obj,code=200):
        b=json.dumps(obj,ensure_ascii=False,default=str).encode("utf-8")
        self.send_response(code); self.send_header("Content-Type","application/json; charset=utf-8")
        self.send_header("Content-Length",str(len(b))); self.send_header("Cache-Control","no-store")
        self.end_headers(); self.wfile.write(b)
    def do_GET(self):
        downloads = {
            "/download/v3-package": V3_PACKAGE,
            "/download/v3-report": V3_REPORT,
        }
        if self.path in downloads:
            path = downloads[self.path]
            if not path.is_file():
                return self.send_json({"error":"Requested V3 deliverable is missing."},404)
            content_type = "application/zip" if path.suffix.lower()==".zip" else "text/markdown; charset=utf-8"
            self.send_response(200)
            self.send_header("Content-Type",content_type)
            self.send_header("Content-Disposition",f'attachment; filename="{path.name}"')
            self.send_header("Content-Length",str(path.stat().st_size))
            self.send_header("Cache-Control","no-store")
            self.end_headers()
            try:
                with path.open("rb") as stream:
                    shutil.copyfileobj(stream,self.wfile,length=1024*1024)
            except (BrokenPipeError,ConnectionResetError):
                pass
            return
        if self.path=="/api/status": return self.send_json(status())
        if self.path.startswith("/api/comfy-prompt/"):
            prompt_id=self.path.split("/api/comfy-prompt/",1)[1].split("?",1)[0]
            if not prompt_id or "/" in prompt_id: return self.send_json({"error":"A valid ComfyUI prompt id is required."},400)
            history=local_json("http://127.0.0.1:8188/history/"+prompt_id,8)
            if history is None: return self.send_json({"error":"ComfyUI history is not available."},503)
            return self.send_json(history)
        if self.path.startswith("/api/contact-sheet"):
            d=latest_report() or {}; p=Path(d.get("contact_sheet") or "")
            if p.is_file():
                b=p.read_bytes(); self.send_response(200); self.send_header("Content-Type","image/jpeg")
                self.send_header("Content-Length",str(len(b))); self.end_headers(); self.wfile.write(b); return
            return self.send_json({"error":"No contact sheet available yet."},404)
        if self.path=="/api/latest-edl":
            p=WORK/"latest_edl.json"
            return self.send_json(json.loads(p.read_text(encoding="utf-8")) if p.exists() else {"error":"No EDL yet"},404 if not p.exists() else 200)
        if self.path=="/":
            if not INDEX.exists(): return self.send_json({"error":"Studio dashboard index is missing."},404)
            b=INDEX.read_bytes(); self.send_response(200); self.send_header("Content-Type","text/html; charset=utf-8")
            self.send_header("Content-Length",str(len(b))); self.end_headers(); self.wfile.write(b); return
        return self.send_json({"error":"Not found"},404)
    def do_POST(self):
        try: data=json.loads(self.rfile.read(int(self.headers.get("Content-Length",0)) or 0) or b"{}")
        except Exception: return self.send_json({"error":"Invalid JSON"},400)
        try:
            if self.path=="/api/quality-render":
                p=Path(str(data.get("path",str(ROOT)))).resolve()
                try: p.relative_to(ROOT)
                except ValueError: return self.send_json({"error":"Source must be inside C:\\davinci ai."},400)
                video_exts={".mp4",".mov",".m4v",".mkv",".avi",".webm",".mts",".m2ts",".wmv"}
                if not p.exists() or (not p.is_dir() and (not p.is_file() or p.suffix.lower() not in video_exts)):
                    return self.send_json({"error":"Choose an existing folder or supported video file inside C:\\davinci ai."},400)
                targets=str(data.get("targets","both"))
                preset=str(data.get("preset","cinematic"))
                if targets not in {"both","landscape","portrait","match"}:
                    return self.send_json({"error":"Invalid aspect-ratio target."},400)
                if preset not in {"natural","cinematic","adventure","warm","social","monochrome"}:
                    return self.send_json({"error":"Invalid grading preset."},400)
                limit=max(1,min(30,int(data.get("limit",8))))
                output=ROOT/"_VideoProductionStudio"/"Morning"/"16_Quality_Reframe_Studio"/"Jobs"/datetime.now().strftime("%Y%m%d_%H%M%S")
                args=["--source",str(p),"--output",str(output),"--targets",targets,"--preset",preset,"--limit",str(limit)]
                if bool(data.get("stabilize")): args.append("--stabilize")
                result=start_quality_job(args)
                result.update({"output":str(output),"targets":targets,"preset":preset,"limit":limit})
                return self.send_json(result,202)
            if self.path=="/api/analyze-media":
                p=confined_folder(data.get("path",str(ROOT)))
                result=start_job("analysis",["analyze","--source",str(p),"--max-scenes-per-video",str(int(data.get("max_scenes_per_video",12)))])
                return self.send_json(result,202)
            if self.path=="/api/run-vision":
                if not status()["vision_model_ready"]: return self.send_json({"error":"A supported local vision model is not available. qwen3.5:4b is the configured default."},409)
                q=local_json("http://127.0.0.1:8188/queue",3) or {}
                if q.get("queue_running"): return self.send_json({"error":"ComfyUI is processing a generation. Wait until its queue is empty to protect VRAM."},409)
                result=start_job("vision",["vision","--model",data.get("model","qwen3.5:4b"),
                                           "--max-scenes",str(int(data.get("max_scenes",80)))])
                return self.send_json(result,202)
            if self.path=="/api/transcribe":
                p=confined_folder(data.get("path",str(ROOT)))
                result=start_job("transcription",["transcribe","--source",str(p),
                                                  "--model",data.get("model","base"),
                                                  "--language",data.get("language","auto")])
                return self.send_json(result,202)
            if self.path=="/api/build-edl":
                result=start_job("edl",["edl","--seconds",str(float(data.get("seconds",180)))])
                return self.send_json(result,202)
            if self.path=="/api/run-qc":
                p=confined_folder(data.get("path",str(ROOT/"_VideoProductionStudio"/"08_Deliverables")))
                args=["qc","--source",str(p)]
                if data.get("deep"): args.append("--deep")
                return self.send_json(start_job("qc",args),202)
            if self.path=="/api/photo-upscale":
                p=confined_folder(data.get("path",str(ROOT)))
                limit=max(1,min(40,int(data.get("limit",6))))
                scale=int(data.get("scale",2))
                if scale not in (2,3,4): return self.send_json({"error":"Scale must be 2, 3 or 4."},400)
                q=local_json("http://127.0.0.1:8188/queue",3) or {}
                if q.get("queue_running"): return self.send_json({"error":"ComfyUI queue is active. Wait to avoid GPU contention."},409)
                return self.send_json(start_job("photo_upscale",["upscale","--source",str(p),"--limit",str(limit),"--scale",str(scale),"--gpu","1"]),202)
            if self.path=="/api/generate-image":
                if not status().get("sdxl_base_ready"): return self.send_json({"error":"SDXL Base model is still downloading or is not yet validated."},409)
                if not local_json("http://127.0.0.1:8188/system_stats",3): return self.send_json({"error":"ComfyUI is not running."},503)
                if comfy_queue_busy(): return self.send_json({"error":"ComfyUI is busy. Wait for the current GPU task to finish."},409)
                prompt=str(data.get("prompt","")).strip()
                if not prompt or len(prompt)>2500: return self.send_json({"error":"Prompt must contain 1–2500 characters."},400)
                negative=str(data.get("negative_prompt","low quality, blurry, oversaturated, distorted details, text, watermark")).strip()[:1200]
                width=max(512,min(1024,int(data.get("width",768)))); height=max(512,min(1024,int(data.get("height",1024))))
                width=(width//64)*64; height=(height//64)*64
                steps=max(12,min(32,int(data.get("steps",22)))); cfg=max(3.0,min(8.0,float(data.get("cfg",5.5))))
                seed=int(data.get("seed",int(datetime.now().timestamp()*1000)))%(2**64)
                workflow={
                    "4":{"class_type":"CheckpointLoaderSimple","inputs":{"ckpt_name":"sd_xl_base_1.0.safetensors"}},
                    "5":{"class_type":"CLIPTextEncode","inputs":{"text":prompt,"clip":["4",1]}},
                    "6":{"class_type":"CLIPTextEncode","inputs":{"text":negative,"clip":["4",1]}},
                    "7":{"class_type":"EmptyLatentImage","inputs":{"width":width,"height":height,"batch_size":1}},
                    "3":{"class_type":"KSampler","inputs":{"seed":seed,"steps":steps,"cfg":cfg,"sampler_name":"dpmpp_2m","scheduler":"karras","denoise":1.0,"model":["4",0],"positive":["5",0],"negative":["6",0],"latent_image":["7",0]}},
                    "8":{"class_type":"VAEDecode","inputs":{"samples":["3",0],"vae":["4",2]}},
                    "9":{"class_type":"SaveImage","inputs":{"filename_prefix":"FRAME_STUDIO/Generated","images":["8",0]}}
                }
                result=submit_comfy(workflow)
                return self.send_json({"submitted":True,"prompt_id":result.get("prompt_id"),"seed":seed,"width":width,"height":height,"workflow":"SDXL Base text-to-image"},202)
            if self.path=="/api/restyle-photo":
                if not status().get("sdxl_base_ready"): return self.send_json({"error":"SDXL Base model is still downloading or is not yet validated."},409)
                if not local_json("http://127.0.0.1:8188/system_stats",3): return self.send_json({"error":"ComfyUI is not running."},503)
                if comfy_queue_busy(): return self.send_json({"error":"ComfyUI is busy. Wait for the current GPU task to finish."},409)
                source=Path(str(data.get("image",""))).resolve()
                try: source.relative_to(ROOT)
                except ValueError: return self.send_json({"error":"Photo must be inside C:\\davinci ai."},400)
                if not source.is_file() or source.suffix.lower() not in {".jpg",".jpeg",".png",".webp",".heic",".heif",".tif",".tiff"}:
                    return self.send_json({"error":"A supported image file is required."},400)
                prompt=str(data.get("prompt","")).strip()
                if not prompt or len(prompt)>2500: return self.send_json({"error":"Describe the desired photographic treatment (1–2500 characters)."},400)
                strength=max(0.12,min(0.65,float(data.get("strength",0.28))))
                from PIL import Image,ImageOps
                try:
                    import pillow_heif
                    pillow_heif.register_heif_opener()
                except Exception: pass
                with Image.open(source) as raw:
                    image=ImageOps.exif_transpose(raw).convert("RGB")
                    image.thumbnail((1024,1024),Image.Resampling.LANCZOS)
                    w,h=image.size
                    w=max(64,(w//8)*8); h=max(64,(h//8)*8)
                    image=image.resize((w,h),Image.Resampling.LANCZOS)
                    input_name="frame_studio_"+datetime.now().strftime("%Y%m%d_%H%M%S_%f")+".png"
                    input_path=COMFY/"input"/input_name
                    input_path.parent.mkdir(parents=True,exist_ok=True)
                    image.save(input_path,"PNG")
                workflow={
                    "4":{"class_type":"CheckpointLoaderSimple","inputs":{"ckpt_name":"sd_xl_base_1.0.safetensors"}},
                    "5":{"class_type":"CLIPTextEncode","inputs":{"text":prompt,"clip":["4",1]}},
                    "6":{"class_type":"CLIPTextEncode","inputs":{"text":"low quality, blurry, oversharpened, oversaturated, plastic skin, altered identity, text, watermark","clip":["4",1]}},
                    "10":{"class_type":"LoadImage","inputs":{"image":input_name}},
                    "11":{"class_type":"VAEEncode","inputs":{"pixels":["10",0],"vae":["4",2]}},
                    "3":{"class_type":"KSampler","inputs":{"seed":int(datetime.now().timestamp()*1000)%(2**64),"steps":22,"cfg":5.0,"sampler_name":"dpmpp_2m","scheduler":"karras","denoise":strength,"model":["4",0],"positive":["5",0],"negative":["6",0],"latent_image":["11",0]}},
                    "8":{"class_type":"VAEDecode","inputs":{"samples":["3",0],"vae":["4",2]}},
                    "9":{"class_type":"SaveImage","inputs":{"filename_prefix":"FRAME_STUDIO/Photo_Restyle","images":["8",0]}}
                }
                result=submit_comfy(workflow)
                return self.send_json({"submitted":True,"prompt_id":result.get("prompt_id"),"source":str(source),"working_copy":str(input_path),"strength":strength,"output":"ComfyUI/output/FRAME_STUDIO"},202)
            if self.path=="/api/start-comfy":
                if local_json("http://127.0.0.1:8188/system_stats",2): return self.send_json({"running":True,"already_running":True,"url":"http://127.0.0.1:8188"})
                if not PYTHON.exists() or not COMFY_MAIN.exists(): return self.send_json({"error":"ComfyUI installation is incomplete."},500)
                log=(WORK/"logs"/"comfyui_server.log"); log.parent.mkdir(parents=True,exist_ok=True)
                stream=log.open("a",encoding="utf-8")
                flags=getattr(subprocess,"CREATE_NO_WINDOW",0)
                proc=subprocess.Popen([str(PYTHON),str(COMFY_MAIN),"--listen","127.0.0.1","--port","8188",
                                       "--lowvram","--preview-method","auto"],cwd=str(COMFY),
                                      stdout=stream,stderr=subprocess.STDOUT,stdin=subprocess.DEVNULL,creationflags=flags)
                return self.send_json({"started":True,"pid":proc.pid,"url":"http://127.0.0.1:8188"},202)
            if self.path=="/api/open-resolve":
                if not RESOLVE.exists(): return self.send_json({"error":"DaVinci Resolve is not installed at the detected location."},404)
                running=subprocess.run(["tasklist","/FI","IMAGENAME eq Resolve.exe","/FO","CSV"],capture_output=True,text=True,timeout=5)
                if "Resolve.exe" in running.stdout: return self.send_json({"running":True,"already_open":True,"note":"Resolve is already running; no project was opened or modified."})
                subprocess.Popen([str(RESOLVE)],cwd=str(RESOLVE.parent),stdin=subprocess.DEVNULL,stdout=subprocess.DEVNULL,stderr=subprocess.DEVNULL)
                return self.send_json({"started":True,"note":"Resolve launched without opening or modifying a project."},202)
            if self.path=="/api/open-comfy":
                if not local_json("http://127.0.0.1:8188/system_stats",2): return self.send_json({"error":"ComfyUI is not running. Start it first."},409)
                webbrowser.open("http://127.0.0.1:8188")
                return self.send_json({"opened":True,"url":"http://127.0.0.1:8188"})
            if self.path=="/api/open-v3-folder":
                if not V3_EXPORT_ROOT.is_dir(): return self.send_json({"error":"V3 export folder is missing."},404)
                subprocess.Popen(["explorer.exe",str(V3_EXPORT_ROOT)])
                return self.send_json({"opened":True,"path":str(V3_EXPORT_ROOT)})
            if self.path=="/api/open-folder":
                os.startfile(str(WORK))
                return self.send_json({"opened":True,"path":str(WORK)})
            return self.send_json({"error":"Not found"},404)
        except Exception as exc:
            return self.send_json({"error":f"{type(exc).__name__}: {exc}"},400)

if __name__=="__main__":
    WORK.mkdir(parents=True,exist_ok=True)
    print(f"Video Production Studio dashboard: http://127.0.0.1:{PORT}",flush=True)
    ThreadingHTTPServer(("127.0.0.1",PORT),Handler).serve_forever()
