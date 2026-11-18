import argparse, json, os, re, shutil, subprocess, sys, time, uuid, urllib.request, urllib.error
from pathlib import Path
from datetime import datetime

ROOT=Path(r"C:\davinci ai\_VideoProductionStudio")
MORNING=ROOT/"Morning"
COMFY=ROOT/"_StudioEngine"/"ComfyUI"
COMFY_INPUT=COMFY/"input"
COMFY_OUTPUT=COMFY/"output"
MODEL=COMFY/"models"/"frame_interpolation"/"rife_v4.26.safetensors"
BASE="http://127.0.0.1:8188"
FFMPEG=r"C:\Users\AMITH REDDY YANALA\AppData\Local\Microsoft\WinGet\Links\ffmpeg.exe"
FFPROBE=r"C:\Users\AMITH REDDY YANALA\AppData\Local\Microsoft\WinGet\Links\ffprobe.exe"
OUTDIR=MORNING/"05_VFX_and_Generative"/"Frame_Generated"
OUTDIR.mkdir(parents=True,exist_ok=True)

def http_get(path):
    with urllib.request.urlopen(BASE+path,timeout=45) as r:
        return json.loads(r.read().decode("utf-8"))
def http_post(path,obj):
    req=urllib.request.Request(BASE+path,data=json.dumps(obj).encode("utf-8"),headers={"Content-Type":"application/json"})
    with urllib.request.urlopen(req,timeout=60) as r:
        return json.loads(r.read().decode("utf-8"))
def run(cmd,timeout=180):
    p=subprocess.run(cmd,capture_output=True,text=True,encoding="utf-8",errors="replace",timeout=timeout)
    if p.returncode:
        raise RuntimeError("Command failed ("+str(p.returncode)+"): "+p.stderr[-3000:])
    return p
def probe(path):
    p=run([FFPROBE,"-v","error","-show_entries","format=duration,size:stream=codec_type,codec_name,width,height,avg_frame_rate,sample_rate,channels","-of","json",str(path)],60)
    return json.loads(p.stdout)
def safe_source(value):
    p=Path(value).expanduser().resolve()
    allowed=[Path(r"C:\davinci ai").resolve(),Path(r"C:\Tools\Obscura\VideoProductionStudio\media").resolve()]
    if not p.is_file() or not any(str(p).casefold().startswith(str(a).casefold()+os.sep) for a in allowed):
        raise ValueError("Source must be a file inside C:\\davinci ai or the Obscura studio media directory.")
    return p
def capabilities():
    info=http_get("/object_info/FrameInterpolationModelLoader")["FrameInterpolationModelLoader"]
    opts=info.get("input",{}).get("required",{}).get("model_name",[])
    names=opts[1].get("options",[]) if isinstance(opts,list) and len(opts)>1 else []
    queue=http_get("/queue")
    exe=Path(r"C:\Tools\Obscura\VideoProductionStudio\tools\video2x-6.4.0\video2x.exe")
    return {
      "comfyui":BASE,"comfyui_online":True,
      "rife_models":names,"rife_4_26_ready":MODEL.exists() and "rife_v4.26.safetensors" in names,
      "rife_model_bytes":MODEL.stat().st_size if MODEL.exists() else 0,
      "comfy_queue_running":len(queue.get("queue_running",[])),
      "comfy_queue_pending":len(queue.get("queue_pending",[])),
      "ffmpeg":Path(FFMPEG).exists(),"ffprobe":Path(FFPROBE).exists(),
      "video2x_exe":str(exe) if exe.exists() else None,
      "video2x_available":exe.exists(),
      "video2x_gpu_devices":(subprocess.run([str(exe),"--list-devices"],capture_output=True,text=True,encoding="utf-8",errors="replace",timeout=30).stdout if exe.exists() else "")
    }
def slow_motion(source,start_s,duration_s,output_name=None,width=1280,height=720,fps=30,factor=2):
    src=safe_source(source)
    if factor!=2:
        raise ValueError("This verified preset currently supports 2x RIFE interpolation only.")
    if duration_s<=0 or duration_s>6:
        raise ValueError("Choose one shot between 0.1 and 6.0 seconds; process longer clips shot-by-shot to protect VRAM.")
    srcmeta=probe(src); srcdur=float(srcmeta["format"]["duration"])
    if start_s<0 or start_s+duration_s>srcdur:
        raise ValueError("Requested source range exceeds media duration.")
    if not MODEL.exists():
        raise FileNotFoundError("Install the verified RIFE 4.26 weights in ComfyUI/models/frame_interpolation first.")
    report_id=uuid.uuid4().hex[:10]
    stem=re.sub(r"[^A-Za-z0-9_-]+","_",output_name or (src.stem+"_RIFE_2x"))[:80]
    temp_dir=OUTDIR/"_working"/report_id;temp_dir.mkdir(parents=True,exist_ok=True)
    input_file=COMFY_INPUT/(f"vfx_{report_id}.mp4")
    clip_cmd=[FFMPEG,"-hide_banner","-loglevel","error","-ss",str(start_s),"-i",str(src),"-t",str(duration_s),
              "-map","0:v:0","-map","0:a:0?","-vf",f"fps={fps},scale={width}:{height}:force_original_aspect_ratio=decrease:flags=lanczos,pad={width}:{height}:(ow-iw)/2:(oh-ih)/2",
              "-c:v","libx264","-preset","fast","-crf","18","-pix_fmt","yuv420p","-c:a","aac","-b:a","192k",
              "-movflags","+faststart","-y",str(input_file)]
    run(clip_cmd,240)
    workflow={
      "1":{"class_type":"VHS_LoadVideoFFmpeg","inputs":{"video":input_file.name,"force_rate":float(fps),"custom_width":int(width),"custom_height":int(height),"frame_load_cap":int(duration_s*fps)+2,"start_time":0.0,"format":"None"}},
      "2":{"class_type":"FrameInterpolationModelLoader","inputs":{"model_name":"rife_v4.26.safetensors"}},
      "3":{"class_type":"FrameInterpolate","inputs":{"interp_model":["2",0],"images":["1",0],"multiplier":2}},
      "4":{"class_type":"VHS_VideoCombine","inputs":{"images":["3",0],"frame_rate":float(fps),"loop_count":0,
        "filename_prefix":f"Morning/VFX_RIFE/{stem}_{report_id}",
        "format":"video/h264-mp4","pix_fmt":"yuv420p","crf":17,"save_metadata":True,
        "trim_to_audio":False,"pingpong":False,"save_output":True}}
    }
    prompt=http_post("/prompt",{"prompt":workflow,"client_id":str(uuid.uuid4())})
    pid=prompt["prompt_id"]
    history=None
    for _ in range(600):
        time.sleep(2)
        try: h=http_get("/history/"+pid)
        except Exception: continue
        if pid not in h: continue
        entry=h[pid];status=entry.get("status",{})
        if status.get("completed") or status.get("status_str") in ("success","completed"):
            history=entry;break
        if status.get("status_str") in ("error","failed"):
            raise RuntimeError("ComfyUI RIFE job failed: "+json.dumps(entry.get("messages"),ensure_ascii=False)[-3000:])
    if history is None:
        raise TimeoutError("ComfyUI RIFE job did not finish within 20 minutes. Prompt ID: "+pid)
    raw=None
    for node in history.get("outputs",{}).values():
        for group in ("gifs","videos","images"):
            for item in node.get(group,[]):
                name=item.get("filename")
                if name and Path(name).suffix.lower() in (".mp4",".mkv",".mov"):
                    candidate=COMFY_OUTPUT/item.get("subfolder","")/name
                    if candidate.exists(): raw=candidate
    if raw is None:
        raise RuntimeError("RIFE completed but no encoded video was found in ComfyUI history.")
    final=OUTDIR/(stem+"_2xSlowMotion.mp4")
    audio_probe=probe(input_file)
    has_audio=any(x.get("codec_type")=="audio" for x in audio_probe.get("streams",[]))
    if has_audio:
        merge=[FFMPEG,"-hide_banner","-loglevel","error","-i",str(raw),"-i",str(input_file),
          "-filter:a","atempo=0.5","-map","0:v:0","-map","1:a:0","-c:v","copy","-c:a","aac","-b:a","192k",
          "-shortest","-movflags","+faststart","-y",str(final)]
        run(merge,240)
    else:
        shutil.copy2(raw,final)
    final_probe=probe(final)
    metadata={
      "status":"completed","method":"ComfyUI built-in FrameInterpolationModelLoader + FrameInterpolate (RIFE 4.26)",
      "source":str(src),"source_sha256":None,"source_range":{"start_s":start_s,"duration_s":duration_s},
      "factor":factor,"fps":fps,"resolution":[width,height],"audio_slowed":has_audio,
      "model_path":str(MODEL),"model_bytes":MODEL.stat().st_size,"workflow":workflow,
      "comfy_prompt_id":pid,"raw_comfy_output":str(raw),"final_output":str(final),
      "final_bytes":final.stat().st_size,"probe":final_probe,"created_at":datetime.now().astimezone().isoformat()
    }
    report=OUTDIR/(stem+"_2xSlowMotion.json");report.write_text(json.dumps(metadata,indent=2),encoding="utf-8")
    return metadata



VIDEO2X = Path(r"C:\Tools\Obscura\VideoProductionStudio\tools\video2x-6.4.0\video2x.exe")

def video2x_slow_motion(source, start_s, duration_s, output_name=None, width=1280, height=720, fps=30, factor=2):
    """Vulkan RIFE 4.26 slow motion. Accept a non-zero Video2X exit only if output is valid and fully decodes."""
    src = safe_source(source)
    if factor != 2:
        raise ValueError("This validated Video2X preset supports 2x interpolation only.")
    if duration_s <= 0 or duration_s > 6:
        raise ValueError("Choose one shot between 0.1 and 6.0 seconds.")
    if not VIDEO2X.exists():
        raise FileNotFoundError("Video2X 6.4.0 is not installed.")
    if http_get("/queue").get("queue_running") or http_get("/queue").get("queue_pending"):
        raise RuntimeError("ComfyUI has an active queue; serialize GPU work before Video2X.")
    srcmeta = probe(src)
    srcdur = float(srcmeta["format"]["duration"])
    if start_s < 0 or start_s + duration_s > srcdur:
        raise ValueError("Requested source range exceeds media duration.")
    report_id = uuid.uuid4().hex[:10]
    stem = re.sub(r"[^A-Za-z0-9_-]+", "_", output_name or (src.stem + "_Video2X_RIFE"))[:80]
    temp_dir = OUTDIR / "_working" / report_id
    temp_dir.mkdir(parents=True, exist_ok=True)
    input_file = temp_dir / "shot_input.mp4"
    interpolation_file = temp_dir / "rife_60fps.mp4"
    clip_cmd = [FFMPEG, "-hide_banner", "-loglevel", "error", "-ss", str(start_s), "-i", str(src),
                "-t", str(duration_s), "-map", "0:v:0", "-vf",
                f"fps={fps},scale={width}:{height}:force_original_aspect_ratio=decrease:flags=lanczos,pad={width}:{height}:(ow-iw)/2:(oh-ih)/2",
                "-an", "-c:v", "libx264", "-preset", "fast", "-crf", "18", "-pix_fmt", "yuv420p",
                "-movflags", "+faststart", "-y", str(input_file)]
    run(clip_cmd, 240)
    command = [str(VIDEO2X), "-i", str(input_file), "-o", str(interpolation_file), "-m", "2",
               "-p", "rife", "--rife-model", "rife-v4.26", "-d", "1", "-c", "libx264",
               "-e", "crf=17", "-e", "preset=fast"]
    proc = subprocess.run(command, capture_output=True, text=True, encoding="utf-8", errors="replace", timeout=900)
    if not interpolation_file.exists() or interpolation_file.stat().st_size < 100000:
        raise RuntimeError("Video2X failed to produce an output file; exit="+str(proc.returncode)+"; "+proc.stderr[-2000:])
    interpolated_probe = probe(interpolation_file)
    decode = subprocess.run([FFMPEG, "-hide_banner", "-v", "error", "-i", str(interpolation_file), "-f", "null", "-"],
                            capture_output=True, text=True, encoding="utf-8", errors="replace", timeout=240)
    if decode.returncode != 0:
        raise RuntimeError("Video2X output failed FFmpeg decode: "+decode.stderr[-2000:])
    final = OUTDIR / (stem + "_2xSlowMotion_Video2X.mp4")
    has_audio = any(x.get("codec_type") == "audio" for x in srcmeta.get("streams", []))
    if has_audio:
        merge = [FFMPEG, "-hide_banner", "-loglevel", "error", "-i", str(interpolation_file),
                 "-ss", str(start_s), "-t", str(duration_s), "-i", str(src),
                 "-filter_complex", "[0:v]setpts=2.0*PTS[v];[1:a]atempo=0.5[a]",
                 "-map", "[v]", "-map", "[a]", "-r", str(fps), "-fps_mode", "cfr",
                 "-c:v", "libx264", "-preset", "fast", "-crf", "17", "-pix_fmt", "yuv420p",
                 "-c:a", "aac", "-b:a", "192k", "-shortest", "-movflags", "+faststart", "-y", str(final)]
    else:
        merge = [FFMPEG, "-hide_banner", "-loglevel", "error", "-i", str(interpolation_file),
                 "-vf", "setpts=2.0*PTS", "-r", str(fps), "-fps_mode", "cfr",
                 "-c:v", "libx264", "-preset", "fast", "-crf", "17", "-pix_fmt", "yuv420p",
                 "-movflags", "+faststart", "-y", str(final)]
    run(merge, 240)
    final_probe = probe(final)
    final_decode = subprocess.run([FFMPEG, "-hide_banner", "-v", "error", "-i", str(final), "-f", "null", "-"],
                                  capture_output=True, text=True, encoding="utf-8", errors="replace", timeout=240)
    if final_decode.returncode != 0:
        raise RuntimeError("Final Video2X slow-motion output failed FFmpeg decode: "+final_decode.stderr[-2000:])
    data = {
        "status": "completed_with_process_exit_warning" if proc.returncode != 0 else "completed",
        "method": "Video2X 6.4.0 / Vulkan RIFE 4.26 on NVIDIA RTX 5070",
        "source": str(src), "source_range": {"start_s": start_s, "duration_s": duration_s},
        "model": "rife-v4.26", "gpu_index": 1, "fps": fps, "resolution": [width, height],
        "factor": factor, "audio_slowed": has_audio, "video2x_exit_code": proc.returncode,
        "video2x_stdout": proc.stdout[-3000:], "video2x_stderr": proc.stderr[-3000:],
        "interpolation_probe": interpolated_probe, "interpolation_decode_pass": True,
        "final_output": str(final), "final_bytes": final.stat().st_size,
        "final_probe": final_probe, "final_decode_pass": True,
        "created_at": datetime.now().astimezone().isoformat()
    }
    report = OUTDIR / (stem + "_Video2X_SlowMotion.json")
    report.write_text(json.dumps(data, indent=2), encoding="utf-8")
    return data


def mcp_main():
    def response(req,result=None,error=None):
        msg={"jsonrpc":"2.0","id":req.get("id")}
        if error is not None:msg["error"]={"code":-32000,"message":str(error)}
        else:msg["result"]=result
        print(json.dumps(msg,ensure_ascii=False),flush=True)
    tools=[
      {"name":"vfx_capabilities","description":"Check ComfyUI RIFE and Video2X availability on the production workstation.","inputSchema":{"type":"object","properties":{},"additionalProperties":False}},
      {"name":"vfx_probe","description":"Probe a local video file with FFprobe. Source must be inside the Video Production Studio or Obscura media directory.","inputSchema":{"type":"object","properties":{"source":{"type":"string"}},"required":["source"],"additionalProperties":False}},
      {"name":"rife_slow_motion","description":"Create a verified 2x slow-motion version of one source shot using ComfyUI RIFE 4.26. Keep each range to 6 seconds or less; source originals are never overwritten.","inputSchema":{"type":"object","properties":{"source":{"type":"string"},"start_s":{"type":"number","minimum":0},"duration_s":{"type":"number","exclusiveMinimum":0,"maximum":6},"output_name":{"type":"string"},"width":{"type":"integer","enum":[854,1280,1920]},"height":{"type":"integer","enum":[480,720,1080]}},"required":["source","start_s","duration_s"],"additionalProperties":False}}
      ,{"name":"video2x_rife_slow_motion","description":"Create shot-level 2x slow motion with Video2X 6.4.0 Vulkan RIFE 4.26 on the RTX 5070. The process exit can be non-zero after writing an MP4; this tool accepts it only if the output passes FFprobe and a full FFmpeg decode. Max 6 seconds.","inputSchema":{"type":"object","properties":{"source":{"type":"string"},"start_s":{"type":"number","minimum":0},"duration_s":{"type":"number","exclusiveMinimum":0,"maximum":6},"output_name":{"type":"string"},"width":{"type":"integer","enum":[854,1280,1920]},"height":{"type":"integer","enum":[480,720,1080]}},"required":["source","start_s","duration_s"],"additionalProperties":False}}
    ]
    for line in sys.stdin:
        try:req=json.loads(line)
        except Exception:continue
        method=req.get("method")
        if method=="initialize":
            response(req,{"protocolVersion":"2025-11-25","capabilities":{"tools":{"listChanged":False}},"serverInfo":{"name":"morning-studio-vfx","version":"1.0.0"}})
        elif method=="notifications/initialized": continue
        elif method=="ping": response(req,{})
        elif method=="tools/list": response(req,{"tools":tools})
        elif method=="tools/call":
            p=req.get("params",{});name=p.get("name");a=p.get("arguments",{})
            try:
                if name=="vfx_capabilities":data=capabilities()
                elif name=="vfx_probe":data={"source":str(safe_source(a["source"])),"probe":probe(a["source"])}
                elif name=="rife_slow_motion":data=slow_motion(a["source"],float(a["start_s"]),float(a["duration_s"]),a.get("output_name"),int(a.get("width",1280)),int(a.get("height",720)))
                elif name=="video2x_rife_slow_motion":data=video2x_slow_motion(a["source"],float(a["start_s"]),float(a["duration_s"]),a.get("output_name"),int(a.get("width",1280)),int(a.get("height",720)))
                else:raise ValueError("Unknown tool: "+str(name))
                response(req,{"content":[{"type":"text","text":json.dumps(data,ensure_ascii=False)}],"structuredContent":{"ok":True,"data":data},"isError":False})
            except Exception as e:
                response(req,{"content":[{"type":"text","text":str(e)}],"structuredContent":{"ok":False,"error":str(e)},"isError":True})
        else:
            if "id" in req:response(req,error="Unsupported MCP method: "+str(method))

def main():
    ap=argparse.ArgumentParser()
    ap.add_argument("--mcp",action="store_true")
    ap.add_argument("--capabilities",action="store_true")
    ap.add_argument("--source")
    ap.add_argument("--start",type=float,default=0)
    ap.add_argument("--duration",type=float)
    ap.add_argument("--name")
    ap.add_argument("--width",type=int,default=1280)
    ap.add_argument("--height",type=int,default=720)
    a=ap.parse_args()
    if a.mcp:mcp_main();return
    if a.capabilities:print(json.dumps(capabilities(),indent=2));return
    if a.source and a.duration is not None:print(json.dumps(slow_motion(a.source,a.start,a.duration,a.name,a.width,a.height),indent=2));return
    ap.error("Use --mcp, --capabilities or provide --source and --duration.")
if __name__=="__main__":main()
