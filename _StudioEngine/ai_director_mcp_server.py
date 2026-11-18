from __future__ import annotations
import json, os, subprocess, sys, time
from datetime import datetime
from pathlib import Path
from urllib.request import urlopen
from urllib.error import URLError

ROOT = Path(r"C:\davinci ai").resolve()
ENGINE = ROOT / "_VideoProductionStudio" / "_StudioEngine"
APP = ENGINE / "AI_Director"
UV = APP / "desktop" / "bin" / "uv.exe"
WORK = ENGINE / "workspace" / "AI_Director"
LOGS = WORK / "logs"
JOBS: dict[str, dict] = {}

TOOLS = [
 {"name":"ai_director.health","description":"Check the installed AI Director environment, local Ollama model availability, and local timeline editor UI. DaVinci Resolve is not accessed.","inputSchema":{"type":"object","properties":{},"additionalProperties":False}},
 {"name":"ai_director.launch_ui","description":"Start the local AI Director review/edit timeline UI on http://127.0.0.1:8484. It does not launch DaVinci Resolve.","inputSchema":{"type":"object","properties":{},"additionalProperties":False}},
 {"name":"ai_director.ingest","description":"Ingest and register source media metadata in AI Director Media Memory. Originals are read-only. Source directory must be inside C:\\davinci ai.","inputSchema":{"type":"object","properties":{"source":{"type":"string"},"color_profile":{"type":"string","default":"auto"}},"required":["source"],"additionalProperties":False}},
 {"name":"ai_director.analyze","description":"Run the AI Director pipeline: scene segmentation, audio transcription, Qwen3-VL visual understanding, embeddings and Media Memory. Uses local 8B models only. Run one analysis job at a time.","inputSchema":{"type":"object","properties":{"source":{"type":"string"},"color_profile":{"type":"string","default":"auto"},"reanalyze":{"type":"boolean","default":False}},"required":["source"],"additionalProperties":False}},
 {"name":"ai_director.draft_edit","description":"Create a cinematic edit plan and preview from source footage with AI story/cut decisions, a target duration, profile and optional explicit chapter flow. Does not touch Resolve/Premiere projects.","inputSchema":{"type":"object","properties":{"source":{"type":"string"},"duration_seconds":{"type":"number","minimum":15,"maximum":3600,"default":180},"profile":{"type":"string","default":"travel_vlog"},"prompt":{"type":"string"},"flow":{"type":"string"},"canvas":{"type":"string","enum":["auto","landscape","portrait","1920x1080","1080x1920"]},"captions":{"type":"string","enum":["none","beats","clips"],"default":"none"},"subtitles":{"type":"boolean","default":False},"music_dir":{"type":"string"}},"required":["source","prompt"],"additionalProperties":False}},
 {"name":"ai_director.preview","description":"Render a preview MP4 from an existing AI Director edit plan.","inputSchema":{"type":"object","properties":{"plan_id":{"type":"string","default":"latest"},"output":{"type":"string"},"canvas":{"type":"string"}},"additionalProperties":False}},
 {"name":"ai_director.export","description":"Export an AI Director edit plan as editable FCPXML, OTIO, CMX3600 EDL or SRT. FCPXML/OTIO reference source media paths; they are not sent to Resolve.","inputSchema":{"type":"object","properties":{"plan_id":{"type":"string","default":"latest"},"format":{"type":"string","enum":["fcpxml","otio","edl","srt"],"default":"fcpxml"},"output":{"type":"string"}},"additionalProperties":False}},
 {"name":"ai_director.search","description":"Search the AI Director's local Media Memory for clips by natural-language visual/transcript query.","inputSchema":{"type":"object","properties":{"source":{"type":"string"},"query":{"type":"string"},"limit":{"type":"integer","minimum":1,"maximum":100,"default":10}},"required":["source","query"],"additionalProperties":False}},
 {"name":"ai_director.music_analyze","description":"Analyze a local music folder using CLAP/Whisper features for BPM, key, mood/genre tags and transcript. Uses no cloud audio LLM.","inputSchema":{"type":"object","properties":{"music_dir":{"type":"string"}},"required":["music_dir"],"additionalProperties":False}},
 {"name":"ai_director.job_status","description":"Check status and log paths for AI Director jobs launched by this MCP session.","inputSchema":{"type":"object","properties":{},"additionalProperties":False}}
]

def safe_path(raw: str, must_exist=True, directory=True) -> Path:
    p=Path(raw).expanduser().resolve()
    try: p.relative_to(ROOT)
    except ValueError: raise ValueError("Only local paths inside C:\\davinci ai are permitted.")
    if must_exist and not p.exists(): raise ValueError(f"Path does not exist: {p}")
    if must_exist and directory and not p.is_dir(): raise ValueError(f"Expected a directory: {p}")
    return p

def launch(name: str, args: list[str]) -> dict:
    if not APP.is_dir() or not UV.is_file():
        raise RuntimeError("AI Director checkout/uv environment is not ready. Complete desktop/bootstrap.py first.")
    LOGS.mkdir(parents=True, exist_ok=True)
    WORK.mkdir(parents=True, exist_ok=True)
    stamp=datetime.now().strftime("%Y%m%d_%H%M%S")
    logfile=LOGS/f"{name}_{stamp}.log"
    env=os.environ.copy()
    env["PYTHONUTF8"]="1"
    env["PYTHONIOENCODING"]="utf-8"
    cmd=[str(UV),"run","--no-sync","aidirector",*args]
    stream=logfile.open("w",encoding="utf-8")
    flags=getattr(subprocess,"CREATE_NO_WINDOW",0)
    proc=subprocess.Popen(cmd,cwd=str(APP),env=env,stdout=stream,stderr=subprocess.STDOUT,
                          stdin=subprocess.DEVNULL,creationflags=flags)
    job_id=f"{name}_{stamp}"
    JOBS[job_id]={"job_id":job_id,"name":name,"pid":proc.pid,"log":str(logfile),
                  "started_at":datetime.now().isoformat(timespec="seconds"),"command":cmd,
                  "process":proc,"status":"running"}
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
    return {k:{a:b for a,b in v.items() if a!="process"} for k,v in JOBS.items()}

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
            "vision_model":"qwen3-vl:8b","vision_model_ready":"qwen3-vl:8b" in models,
            "director_model":"qwen3:8b","director_model_ready":"qwen3:8b" in models,
            "forbidden_fallback_qwen3_5_4b":False,
            "ui":"http://127.0.0.1:8484" if ui=="running" else ui,
            "models":models,"data_dir":str(WORK),"jobs":update_jobs()}

def call(name,args):
    if name=="ai_director.health": return status()
    if name=="ai_director.job_status": return update_jobs()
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
        c=["edit",str(src),"--duration",str(dur),"--profile",args.get("profile","cinematic_travel"),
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
