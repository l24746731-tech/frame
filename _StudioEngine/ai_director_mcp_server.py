from __future__ import annotations
import hashlib, json, os, re, shutil, subprocess, sys, time
from datetime import datetime
from pathlib import Path
from urllib.request import urlopen
from urllib.error import URLError

ROOT = Path(r"C:\\davinci ai").resolve()
ENGINE = ROOT / "_VideoProductionStudio" / "_StudioEngine"
APP = ENGINE / "AI_Director"
sys.path.insert(0, str(ENGINE))
from gpu_job_scheduler import try_acquire_gpu_lease
UV = APP / "desktop" / "bin" / "uv.exe"
WORK = ENGINE / "workspace" / "AI_Director"
LOGS = WORK / "logs"
JOBS: dict[str, dict] = {}

TOOLS = [
 {"name":"ai_director.health","description":"Check the installed AI Director environment, local Ollama model availability, and local timeline editor UI. DaVinci Resolve is not accessed.","inputSchema":{"type":"object","properties":{},"additionalProperties":False}},
 {"name":"ai_director.launch_ui","description":"Start the local AI Director review/edit timeline UI on http://127.0.0.1:8484. It does not launch DaVinci Resolve.","inputSchema":{"type":"object","properties":{},"additionalProperties":False}},
 {"name":"ai_director.ingest","description":"Ingest and register source media metadata in AI Director Media Memory. Originals are read-only. Source directory must be inside C:\\davinci ai.","inputSchema":{"type":"object","properties":{"source":{"type":"string"},"color_profile":{"type":"string","default":"auto"}},"required":["source"],"additionalProperties":False}},
 {"name":"ai_director.analyze","description":"Run the local AI Director pipeline: scene segmentation, audio transcription, Qwen3.5:4b visual understanding, CPU text embeddings, and Media Memory. The configured Qwen3.5:9b director model handles edit planning. Uses the local Ollama server only. Run one analysis job at a time.","inputSchema":{"type":"object","properties":{"source":{"type":"string"},"color_profile":{"type":"string","default":"auto"},"reanalyze":{"type":"boolean","default":False}},"required":["source"],"additionalProperties":False}},
 {"name":"ai_director.draft_edit","description":"Create a cinematic edit plan and preview from source footage with AI story/cut decisions, a target duration, profile and optional explicit chapter flow. Does not touch Resolve/Premiere projects.","inputSchema":{"type":"object","properties":{"source":{"type":"string"},"duration_seconds":{"type":"number","minimum":15,"maximum":3600,"default":180},"profile":{"type":"string","default":"travel_vlog"},"prompt":{"type":"string"},"flow":{"type":"string"},"canvas":{"type":"string","enum":["auto","landscape","portrait","1920x1080","1080x1920"]},"captions":{"type":"string","enum":["none","beats","clips"],"default":"none"},"subtitles":{"type":"boolean","default":False},"music_dir":{"type":"string"}},"required":["source","prompt"],"additionalProperties":False}},
 {"name":"ai_director.preview","description":"Render a preview MP4 from an existing AI Director edit plan.","inputSchema":{"type":"object","properties":{"plan_id":{"type":"string","default":"latest"},"output":{"type":"string"},"canvas":{"type":"string"}},"additionalProperties":False}},
 {"name":"ai_director.export","description":"Export an AI Director edit plan as editable FCPXML, OTIO, CMX3600 EDL or SRT. FCPXML/OTIO reference source media paths; they are not sent to Resolve.","inputSchema":{"type":"object","properties":{"plan_id":{"type":"string","default":"latest"},"format":{"type":"string","enum":["fcpxml","otio","edl","srt"],"default":"fcpxml"},"output":{"type":"string"}},"additionalProperties":False}},
 {"name":"ai_director.search","description":"Search the AI Director's local Media Memory for clips by natural-language visual/transcript query.","inputSchema":{"type":"object","properties":{"source":{"type":"string"},"query":{"type":"string"},"limit":{"type":"integer","minimum":1,"maximum":100,"default":10}},"required":["source","query"],"additionalProperties":False}},
 {"name":"ai_director.music_analyze","description":"Analyze a local music folder using librosa DSP for BPM/key/energy and local Whisper for vocal/transcript hints. Optional CLAP and audio-LLM models remain disabled unless explicitly configured. No cloud audio service is used.","inputSchema":{"type":"object","properties":{"music_dir":{"type":"string"}},"required":["music_dir"],"additionalProperties":False}},
 {"name":"ai_director.job_status","description":"Check status and log paths for AI Director jobs launched by this MCP session.","inputSchema":{"type":"object","properties":{},"additionalProperties":False}},
 {"name":"ai_director.production","description":"Build a real local cinematic video draft from a source folder using Sprint 11: media analysis, shot ranking, story/EDL proposal, reframing, supported VFX/colour/title/audio finishing, H.264 master render, full-decode QC and review preview. Runs in the background. Final publishing is NOT automatic; use ai_director.production_approve after reviewing the preview.","inputSchema":{"type":"object","properties":{"source":{"type":"string","description":"Source folder inside C:\\davinci ai containing video footage."},"brief":{"type":"string","minLength":8,"maxLength":2000},"profile":{"type":"string","enum":["cinematic_travel","documentary","social_vertical","commercial","music_video","personal_film","event_highlights"],"default":"cinematic_travel"},"output_dir":{"type":"string","description":"Optional output folder inside C:\\davinci ai; defaults to the FRAME workspace productions folder."}},"required":["source","brief"],"additionalProperties":False}},
 {"name":"ai_director.production_status","description":"Read a Sprint 11 background production status, stage report and artifact paths using its job_id.","inputSchema":{"type":"object","properties":{"job_id":{"type":"string","minLength":8,"maxLength":64}},"required":["job_id"],"additionalProperties":False}},
 {"name":"ai_director.production_approve","description":"Explicitly approve publishing a Sprint 11 master after its preview has been reviewed and QC passed. Copies the master to a unique 08_Deliverables file and records SHA-256; never overwrites an existing deliverable.","inputSchema":{"type":"object","properties":{"job_id":{"type":"string","minLength":8,"maxLength":64},"confirm_publish":{"type":"boolean","description":"Must be true to confirm you have reviewed the preview and authorize final publishing."}},"required":["job_id","confirm_publish"],"additionalProperties":False}}
]

def safe_path(raw: str, must_exist=True, directory=True) -> Path:
    p=Path(raw).expanduser().resolve()
    try: p.relative_to(ROOT)
    except ValueError: raise ValueError("Only local paths inside C:\\davinci ai are permitted.")
    if must_exist and not p.exists(): raise ValueError(f"Path does not exist: {p}")
    if must_exist and directory and not p.is_dir(): raise ValueError(f"Expected a directory: {p}")
    return p

def _assert_shared_gpu_idle(comfy_queue: dict, studio_status: dict) -> None:
    """Refuse concurrent inference when the other local GPU services are active."""
    if comfy_queue.get("queue_running") or comfy_queue.get("queue_pending"):
        raise RuntimeError("ComfyUI has queued or running work; AI Director will wait to protect 8 GB VRAM.")
    studio_jobs = studio_status.get("jobs") or {}
    if isinstance(studio_jobs, dict):
        active = []
        for job in studio_jobs.values():
            if not isinstance(job, dict):
                continue
            job_name = str(job.get("name", "")).lower()
            if job.get("status") == "running" and job_name in {
                "vision", "photo_upscale", "generate_image", "restyle_photo"
            }:
                active.append(job_name)
        if active:
            raise RuntimeError("Studio GPU jobs are active: " + ", ".join(sorted(set(active))))


def _check_shared_gpu_idle() -> None:
    # Fail closed if either service cannot report its state. This is safer than
    # loading Qwen/Whisper/Comfy models together on the OMEN's 8 GB GPU.
    try:
        with urlopen("http://127.0.0.1:8188/queue", timeout=3) as response:
            queue = json.loads(response.read())
    except Exception as exc:
        raise RuntimeError(f"Cannot verify ComfyUI queue state: {exc}") from exc
    try:
        with urlopen("http://127.0.0.1:8777/api/status", timeout=5) as response:
            studio = json.loads(response.read())
    except Exception as exc:
        raise RuntimeError(f"Cannot verify FRAME Studio job state: {exc}") from exc
    _assert_shared_gpu_idle(queue, studio)


def launch(name: str, args: list[str]) -> dict:
    update_jobs()  # release leases held by completed child processes
    if not APP.is_dir() or not UV.is_file():
        raise RuntimeError("AI Director checkout/uv environment is not ready. Complete desktop/bootstrap.py first.")
    LOGS.mkdir(parents=True, exist_ok=True)
    WORK.mkdir(parents=True, exist_ok=True)
    stamp=datetime.now().strftime("%Y%m%d_%H%M%S")
    logfile=LOGS/f"{name}_{stamp}.log"
    env=os.environ.copy()
    env["PYTHONUTF8"]="1"
    env["PYTHONIOENCODING"]="utf-8"
    # Keep BLAS/PyTorch thread fan-out bounded on the 24 GB OMEN.
    for key in ("OMP_NUM_THREADS","MKL_NUM_THREADS","OPENBLAS_NUM_THREADS","TORCH_NUM_THREADS"):
        env.setdefault(key,"4")
    cmd=[str(UV),"run","--no-sync","aidirector",*args]
    stream=logfile.open("w",encoding="utf-8")
    flags=getattr(subprocess,"CREATE_NO_WINDOW",0)
    # The OMEN has a single 8 GB GPU. Keep the expensive inference stages
    # serialized so Ollama, ComfyUI and AI Director do not load models together.
    gpu_jobs = {"analyze", "draft_edit", "preview", "music-analyze"}
    gpu_lease = None
    if name in gpu_jobs:
        active = [
            job["name"] for job in JOBS.values()
            if job.get("status") == "running"
            and job.get("name") in gpu_jobs
            and job.get("process") is not None
            and job["process"].poll() is None
        ]
        if active:
            stream.close()
            raise RuntimeError(
                "A GPU-intensive AI Director job is already running: "
                + ", ".join(active)
            )
        gpu_lease=try_acquire_gpu_lease(f"AI Director:{name}")
        if gpu_lease is None:
            stream.close()
            raise RuntimeError("Another local AI/ComfyUI job currently owns the shared GPU lease. Retry after it finishes.")
        try:
            _check_shared_gpu_idle()
        except Exception:
            stream.close()
            gpu_lease.release()
            raise
    try:
        proc=subprocess.Popen(cmd,cwd=str(APP),env=env,stdout=stream,stderr=subprocess.STDOUT,
                              stdin=subprocess.DEVNULL,creationflags=flags)
    except Exception:
        stream.close()
        if gpu_lease is not None: gpu_lease.release()
        raise
    job_id=f"{name}_{stamp}"
    JOBS[job_id]={"job_id":job_id,"name":name,"pid":proc.pid,"log":str(logfile),
                  "started_at":datetime.now().isoformat(),"command":cmd,
                  "process":proc,"status":"running","gpu_lease":gpu_lease}
    return {"started":True,"job_id":job_id,"pid":proc.pid,"log":str(logfile),
            "note":"This job is local. Check ai_director.job_status for completion."}

def update_jobs():
    for job in JOBS.values():
        p=job.get("process")
        if p:
            rc=p.poll()
            if rc is not None:
                job["exit_code"]=rc
                job["status"]="completed" if rc==0 else "failed"
                job.pop("process",None)
                lease=job.pop("gpu_lease",None)
                if lease is not None: lease.release()
    return {k:{a:b for a,b in v.items() if a not in ("process","gpu_lease")} for k,v in JOBS.items()}

PRODUCTION_RUNS = WORK / "production_runs"
VIDEO_EXTENSIONS = {".mp4", ".mov", ".m4v", ".mkv", ".avi", ".webm", ".mts", ".m2ts", ".mpg", ".mpeg"}


def _production_state_path(job_id: str) -> Path:
    if not re.fullmatch(r"[A-Za-z0-9_-]{8,64}", str(job_id)):
        raise ValueError("Invalid production job_id")
    root = PRODUCTION_RUNS.resolve()
    path = (root / f"{job_id}.json").resolve()
    try: path.relative_to(root)
    except ValueError: raise ValueError("Production state path escaped its workspace")
    return path


def start_production(args: dict) -> dict:
    """Validate a media folder, then launch the complete local Sprint 11 pipeline."""
    update_jobs()
    source = safe_path(args["source"])
    if not source.is_dir():
        raise ValueError("source must be a directory")
    brief = str(args["brief"]).strip()
    if len(brief) < 8 or len(brief) > 2000:
        raise ValueError("brief must be 8-2000 characters")
    profile = str(args.get("profile", "cinematic_travel"))
    allowed_profiles = {"cinematic_travel", "documentary", "social_vertical", "commercial", "music_video", "personal_film", "event_highlights"}
    if profile not in allowed_profiles:
        raise ValueError("Unsupported production profile")
    footage = [p.resolve() for p in source.rglob("*") if p.is_file() and p.suffix.lower() in VIDEO_EXTENSIONS]
    if not footage:
        raise ValueError("No supported video files were found in the selected source folder")
    if len(footage) > 100:
        raise ValueError(f"Found {len(footage)} videos; the production limit is 100")
    for path in footage:
        try: path.relative_to(source.resolve())
        except ValueError: raise ValueError(f"Video path resolves outside the selected source folder: {path}")

    active = [job for job in JOBS.values() if job.get("name") == "production" and job.get("status") == "running" and job.get("process") is not None and job["process"].poll() is None]
    if active:
        raise RuntimeError("A Sprint 11 production is already running. Check its job_id before starting another.")

    stamp = datetime.now().strftime("%Y%m%d_%H%M%S_%f")
    if args.get("output_dir"):
        output = safe_path(str(args["output_dir"]), must_exist=False, directory=False)
    else:
        output = ENGINE / "workspace" / "productions" / stamp
    output = output.resolve()
    try: output.relative_to(ROOT)
    except ValueError: raise ValueError("output_dir must be inside C:\\davinci ai")
    if output == source.resolve() or output in source.resolve().parents or source.resolve() in output.parents:
        raise ValueError("output_dir must not be the source folder or a parent/child of it")
    if output.exists() and any(output.iterdir()):
        raise ValueError("output_dir must be empty; choose a fresh production folder to prevent overwriting existing renders")
    output.mkdir(parents=True, exist_ok=True)

    PRODUCTION_RUNS.mkdir(parents=True, exist_ok=True)
    state_file = _production_state_path(stamp)
    log_file = LOGS / f"production_{stamp}.log"
    log_file.parent.mkdir(parents=True, exist_ok=True)
    python = APP / ".venv" / "Scripts" / "python.exe"
    runner = APP / "run_sprint11_production.py"
    if not python.is_file() or not runner.is_file():
        raise RuntimeError("Sprint 11 runner or AI Director Python environment is missing")
    env = os.environ.copy()
    env["PYTHONUTF8"] = "1"
    env["PYTHONIOENCODING"] = "utf-8"
    for key in ("OMP_NUM_THREADS", "MKL_NUM_THREADS", "OPENBLAS_NUM_THREADS", "TORCH_NUM_THREADS"):
        env.setdefault(key, "4")
    command = [str(python), "-u", str(runner), "--source", str(source), "--brief", brief,
               "--profile", profile, "--output-dir", str(output), "--state-file", str(state_file)]
    stream = log_file.open("w", encoding="utf-8")
    flags = getattr(subprocess, "CREATE_NO_WINDOW", 0)
    try:
        proc = subprocess.Popen(command, cwd=str(APP), env=env, stdout=stream, stderr=subprocess.STDOUT,
                                stdin=subprocess.DEVNULL, creationflags=flags)
    except Exception:
        stream.close()
        raise
    job_id = stamp
    JOBS[f"production_{stamp}"] = {
        "job_id": job_id, "name": "production", "pid": proc.pid,
        "log": str(log_file), "state_file": str(state_file),
        "output_dir": str(output), "source": str(source),
        "started_at": datetime.now().isoformat(timespec="seconds"),
        "command": command, "process": proc, "status": "running",
    }
    return {"started": True, "job_id": job_id, "pid": proc.pid,
            "source_file_count": len(footage), "output_dir": str(output),
            "state_file": str(state_file), "log": str(log_file),
            "note": "Background local render. Poll ai_director.production_status; no final export is published automatically."}


def production_status(job_id: str) -> dict:
    update_jobs()
    path = _production_state_path(job_id)
    if path.is_file():
        try:
            state = json.loads(path.read_text(encoding="utf-8"))
        except Exception as exc:
            raise RuntimeError(f"Could not read production state: {exc}") from exc
    else:
        job = next((j for j in JOBS.values() if j.get("job_id") == job_id), None)
        if not job:
            raise ValueError("Unknown production job_id")
        state = {k: v for k, v in job.items() if k not in ("process", "command")}
    job = next((j for j in JOBS.values() if j.get("job_id") == job_id), None)
    if job:
        state["process_status"] = job.get("status")
        state["log"] = job.get("log")
    return state


def approve_production(job_id: str, confirm_publish: bool) -> dict:
    """Publish a QC-passed master only after an explicit caller confirmation."""
    if confirm_publish is not True:
        raise ValueError("confirm_publish must be true after you have reviewed the preview")
    state_path = _production_state_path(job_id)
    if not state_path.is_file():
        raise ValueError("Production state is not ready; check production_status first")
    state = json.loads(state_path.read_text(encoding="utf-8"))
    if state.get("status") == "completed" and state.get("deliverable_path"):
        return {"status": "completed", "already_published": True, "deliverable_path": state["deliverable_path"], "sha256": state.get("sha256")}
    if state.get("status") != "awaiting_approval":
        raise RuntimeError(f"Production is not awaiting export approval (status={state.get('status')})")
    master = safe_path(str(state.get("master_path") or ""), must_exist=True, directory=False)
    preview = safe_path(str(state.get("preview_path") or ""), must_exist=True, directory=False)
    qc_path = safe_path(str(state.get("quality_report_path") or ""), must_exist=True, directory=False)
    qc = json.loads(qc_path.read_text(encoding="utf-8"))
    if qc.get("status") != "passed" or qc.get("full_decode") is not True or int(qc.get("decode_errors", 1)) != 0:
        raise RuntimeError("Final master has not passed full-decode quality control")
    if preview.stat().st_size < 1024 or master.stat().st_size < 1024:
        raise RuntimeError("Preview or master file is missing/too small")
    output_dir = safe_path(str(state.get("output_dir") or ""), must_exist=True, directory=True)
    safe_title = re.sub(r"[^A-Za-z0-9_-]+", "_", str(state.get("title") or "FRAME_Studio")).strip("_-")[:64] or "FRAME_Studio"
    deliverables = output_dir / "08_Deliverables"
    deliverables.mkdir(parents=True, exist_ok=True)
    destination = deliverables / f"{safe_title}_{datetime.now().strftime('%Y%m%d_%H%M%S_%f')}.mp4"
    shutil.copy2(master, destination)
    digest = hashlib.sha256(destination.read_bytes()).hexdigest()
    manifest = {"deliverable_path": str(destination), "size_bytes": destination.stat().st_size,
                "sha256": digest, "approved_at": datetime.now().isoformat(timespec="seconds"),
                "quality_report": str(qc_path), "preview_reviewed": True}
    manifest_path = deliverables / "publish_manifest.json"
    manifest_path.write_text(json.dumps(manifest, indent=2), encoding="utf-8")
    state.update({"status": "completed", "deliverable_path": str(destination), "sha256": digest,
                  "publish_manifest": str(manifest_path), "approved_at": manifest["approved_at"]})
    temporary = state_path.with_suffix(".tmp")
    temporary.write_text(json.dumps(state, indent=2, default=str), encoding="utf-8")
    temporary.replace(state_path)
    return {"status": "completed", "deliverable_path": str(destination), "size_bytes": destination.stat().st_size,
            "sha256": digest, "publish_manifest": str(manifest_path)}


def ollama_models():
    try:
        with urlopen("http://127.0.0.1:11434/api/tags",timeout=3) as r:
            return [x.get("name","") for x in json.loads(r.read()).get("models",[])]
    except Exception: return []

def status():
    models=ollama_models()
    ready=APP.is_dir() and UV.is_file() and (APP/".venv"/"Scripts"/"python.exe").is_file()
    try:
        with urlopen("http://127.0.0.1:8484/",timeout=2) as r: ui="running" if r.status==200 else "unknown"
    except Exception: ui="stopped"
    return {"app_installed":APP.is_dir(),"uv_installed":UV.is_file(),"python_environment_ready":ready,
            "vision_model":"qwen3.5:4b","vision_model_ready":any(x.startswith("qwen3.5:4b") for x in models),
            "director_model":"qwen3.5:9b","director_model_ready":any(x.startswith("qwen3.5:9b") for x in models),
            "embedding_model":"sentence-transformers/all-MiniLM-L6-v2",
            "music_embedding_enabled":False,"music_understanding_enabled":False,
            "ui":"http://127.0.0.1:8484" if ui=="running" else ui,
            "models":models,"data_dir":str(WORK),"jobs":update_jobs()}

def call(name,args):
    if name=="ai_director.health": return status()
    if name=="ai_director.job_status": return update_jobs()
    if name=="ai_director.production": return start_production(args)
    if name=="ai_director.production_status": return production_status(str(args["job_id"]))
    if name=="ai_director.production_approve": return approve_production(str(args["job_id"]), args.get("confirm_publish", False))
    if name=="ai_director.launch_ui":
        if status()["ui"]=="http://127.0.0.1:8484": return {"running":True,"url":"http://127.0.0.1:8484"}
        return launch("ui",["app","--port","8484","--no-browser"])
    if name=="ai_director.ingest":
        src=safe_path(args["source"])
        if not src.is_dir(): raise ValueError("source must be a directory")
        return launch("ingest",["ingest",str(src),"--color-profile",args.get("color_profile","auto")])
    if name=="ai_director.analyze":
        src=safe_path(args["source"])
        if not src.is_dir(): raise ValueError("source must be a directory")
        c=["analyze",str(src),"--color-profile",args.get("color_profile","auto")]
        if args.get("reanalyze"): c.append("--reanalyze")
        return launch("analyze",c)
    if name=="ai_director.draft_edit":
        src=safe_path(args["source"])
        if not src.is_dir(): raise ValueError("source must be a directory")
        dur=float(args.get("duration_seconds",180))
        if dur<15 or dur>3600: raise ValueError("duration_seconds must be 15-3600")
        c=["edit",str(src),"--duration",str(dur),"--profile",args.get("profile","travel_vlog"),
           "--prompt",str(args["prompt"])]
        if args.get("flow"): c += ["--flow",str(args["flow"])]
        if args.get("canvas"): c += ["--canvas",str(args["canvas"])]
        if args.get("captions") in ("none","beats","clips"): c += ["--captions",args["captions"]]
        if args.get("subtitles"): c.append("--subtitles")
        if args.get("music_dir"): c += ["--music-dir",str(safe_path(args["music_dir"]))]
        return launch("draft_edit",c)
    if name=="ai_director.preview":
        c=["preview",str(args.get("plan_id","latest"))]
        if args.get("output"): c += ["--output",str(safe_path(args["output"],must_exist=False,directory=False))]
        if args.get("canvas"): c += ["--canvas",str(args["canvas"])]
        return launch("preview",c)
    if name=="ai_director.export":
        fmt=args.get("format","fcpxml")
        if fmt not in ("fcpxml","otio","edl","srt"): raise ValueError("unsupported export format")
        c=["export",str(args.get("plan_id","latest")),"--format",fmt]
        if args.get("output"): c += ["--output",str(safe_path(args["output"],must_exist=False,directory=False))]
        return launch("export",c)
    if name=="ai_director.search":
        src=safe_path(args["source"])
        return launch("search",[str(src),str(args["query"]),"--limit",str(int(args.get("limit",10)))])
    if name=="ai_director.music_analyze":
        music=safe_path(args["music_dir"])
        return launch("music-analyze",[str(music)])
    raise ValueError(f"Unknown tool: {name}")

def emit(obj):
    sys.stdout.buffer.write((json.dumps(obj,ensure_ascii=False,default=str)+"\n").encode("utf-8"))
    sys.stdout.buffer.flush()

def main():
    for raw in sys.stdin.buffer:
        try:
            req=json.loads(raw.decode("utf-8"))
            mid=req.get("id"); method=req.get("method")
            if method=="notifications/initialized": continue
            if method=="initialize":
                emit({"jsonrpc":"2.0","id":mid,"result":{"protocolVersion":req.get("params",{}).get("protocolVersion","2025-11-25"),
                     "capabilities":{"tools":{"listChanged":False}},"serverInfo":{"name":"ai-director-editorial-mcp","version":"1.0.0"}}})
            elif method=="ping": emit({"jsonrpc":"2.0","id":mid,"result":{}})
            elif method=="tools/list": emit({"jsonrpc":"2.0","id":mid,"result":{"tools":TOOLS}})
            elif method=="tools/call":
                p=req.get("params",{})
                try: result=call(p.get("name"),p.get("arguments") or {}); is_error=False
                except Exception as exc: result={"error":f"{type(exc).__name__}: {exc}"}; is_error=True
                emit({"jsonrpc":"2.0","id":mid,"result":{"content":[{"type":"text","text":json.dumps(result,ensure_ascii=False,indent=2)}],"isError":is_error}})
            elif mid is not None:
                emit({"jsonrpc":"2.0","id":mid,"error":{"code":-32601,"message":f"Method not found: {method}"}})
        except Exception as exc:
            emit({"jsonrpc":"2.0","id":None,"error":{"code":-32603,"message":str(exc)}})

if __name__=="__main__": main()
