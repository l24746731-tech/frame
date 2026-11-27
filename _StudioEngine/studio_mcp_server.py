from __future__ import annotations
import json, sys, urllib.request, urllib.error
BASE="http://127.0.0.1:8777"
TOOLS=[
 {"name":"studio.status","description":"Read local Video Production Studio health, ComfyUI/Ollama status, disk headroom, job state and most recent analysis.","inputSchema":{"type":"object","properties":{},"additionalProperties":False}},
 {"name":"studio.analyze_media","description":"Start non-destructive FFprobe/PySceneDetect/Pillow inventory and contact-sheet analysis for an explicitly specified source directory inside C:\\davinci ai.","inputSchema":{"type":"object","properties":{"path":{"type":"string","description":"Source directory; must be inside C:\\davinci ai."},"max_scenes_per_video":{"type":"integer","minimum":1,"maximum":40,"default":12}},"required":["path"],"additionalProperties":False}},
 {"name":"studio.describe_scenes","description":"Run local Qwen3.5 4B vision descriptions for representative frames. Uses the already-installed local model and an idle ComfyUI queue.","inputSchema":{"type":"object","properties":{"model":{"type":"string","default":"qwen3.5:4b"},"max_scenes":{"type":"integer","minimum":1,"maximum":200}},"additionalProperties":False}},
 {"name":"studio.transcribe","description":"Transcribe a specified local source folder with the verified cached faster-whisper base model on CPU int8. Offline-only, capped at 40 source files; it never downloads a model.","inputSchema":{"type":"object","properties":{"path":{"type":"string"},"model":{"type":"string","enum":["base"],"default":"base"},"language":{"type":"string","default":"auto"},"limit":{"type":"integer","minimum":1,"maximum":40,"default":10}},"required":["path"],"additionalProperties":False}}, {"name":"studio.build_edl","description":"Build five validated, proposal-only EDL variants. This does not write to Resolve, Premiere or any NLE.","inputSchema":{"type":"object","properties":{"seconds":{"type":"number","minimum":10,"maximum":1800}},"additionalProperties":False}},
 {"name":"studio.run_qc","description":"Run read-only FFprobe and optional FFmpeg black-frame/silence/decode checks. Defaults to the final 08_Deliverables folder; source files are not modified.","inputSchema":{"type":"object","properties":{"path":{"type":"string","default":"C:\\davinci ai\\_VideoProductionStudio\\08_Deliverables"},"deep":{"type":"boolean","default":False}},"additionalProperties":False}},
 {"name":"studio.photo_upscale","description":"Create non-destructive 2x/3x/4x Real-ESRGAN photo enlargements from an explicitly specified folder; originals remain unchanged.","inputSchema":{"type":"object","properties":{"path":{"type":"string"},"limit":{"type":"integer","minimum":1,"maximum":40,"default":6},"scale":{"type":"integer","enum":[2,3,4],"default":2}},"required":["path"],"additionalProperties":False}},
 {"name":"studio.generate_image","description":"Generate a new SDXL Base visual asset locally via ComfyUI after the SDXL model passes readiness validation. Returns a ComfyUI prompt id.","inputSchema":{"type":"object","properties":{"prompt":{"type":"string","minLength":1,"maxLength":2500},"negative_prompt":{"type":"string","maxLength":1200},"width":{"type":"integer","minimum":512,"maximum":1024,"default":768},"height":{"type":"integer","minimum":512,"maximum":1024,"default":1024},"steps":{"type":"integer","minimum":12,"maximum":32,"default":22},"cfg":{"type":"number","minimum":3,"maximum":8,"default":5.5}},"required":["prompt"],"additionalProperties":False}},
 {"name":"studio.restyle_photo","description":"Restyle a copy of a photo inside C:\\davinci ai using local SDXL image-to-image. Source originals are preserved; output is synthetic/AI-edited and needs review.","inputSchema":{"type":"object","properties":{"image":{"type":"string"},"prompt":{"type":"string","minLength":1,"maxLength":2500},"strength":{"type":"number","minimum":0.12,"maximum":0.65,"default":0.28}},"required":["image","prompt"],"additionalProperties":False}},
 {"name":"studio.comfy_prompt_status","description":"Read generation history, status and output paths for a ComfyUI prompt id.","inputSchema":{"type":"object","properties":{"prompt_id":{"type":"string"}},"required":["prompt_id"],"additionalProperties":False}},
 {"name":"studio.latest_edl","description":"Read the latest structured EDL proposal and validation result.","inputSchema":{"type":"object","properties":{},"additionalProperties":False}},
 {"name":"studio.job_status","description":"Inspect status and logs for currently running or completed Studio pipeline jobs.","inputSchema":{"type":"object","properties":{},"additionalProperties":False}},
 {"name":"studio.comfy_queue_status","description":"Read the ComfyUI running and pending queues. Read-only; useful before starting any GPU workload.","inputSchema":{"type":"object","properties":{},"additionalProperties":False}},
 {"name":"studio.quality_reframe","description":"Start a non-destructive quality and aspect-ratio reframe batch. Writes new derived MP4s and a report to a timestamped output folder; originals are not modified.","inputSchema":{"type":"object","properties":{"path":{"type":"string","description":"Existing video or folder inside C:\\davinci ai."},"targets":{"type":"string","enum":["both","landscape","portrait","match"],"default":"both"},"preset":{"type":"string","enum":["natural","cinematic","adventure","warm","social","monochrome"],"default":"cinematic"},"limit":{"type":"integer","minimum":1,"maximum":30,"default":8},"stabilize":{"type":"boolean","default":False}},"required":["path"],"additionalProperties":False}}
]
def http(method,path,payload=None):
    data=None if payload is None else json.dumps(payload).encode()
    req=urllib.request.Request(BASE+path,data=data,method=method,headers={"Content-Type":"application/json"})
    try:
        with urllib.request.urlopen(req,timeout=10) as r:return r.status,json.loads(r.read().decode())
    except urllib.error.HTTPError as e:
        try: body=json.loads(e.read().decode())
        except Exception: body={"error":str(e)}
        return e.code,body
    except Exception as e:return 503,{"error":f"Studio dashboard unavailable at {BASE}: {e}"}
def call(name,args):
    if name=="studio.status": return http("GET","/api/status")
    if name=="studio.job_status":
        code,data=http("GET","/api/status")
        if code >= 400:
            return code, data
        return code, {"jobs":data.get("jobs",{}),"free_gb":data.get("free_gb"),"comfyui_running":data.get("comfyui_running"),"vision_model_ready":data.get("vision_model_ready")}
    if name=="studio.comfy_queue_status": return http("GET","/api/comfy-queue")
    if name=="studio.quality_reframe":
        body={"path":args["path"],"targets":args.get("targets","both"),
              "preset":args.get("preset","cinematic"),"limit":args.get("limit",8),
              "stabilize":args.get("stabilize",False)}
        return http("POST","/api/quality-render",body)
    if name=="studio.analyze_media":
        body={"path":args["path"],"max_scenes_per_video":args.get("max_scenes_per_video",12)}
        return http("POST","/api/analyze-media",body)
    if name=="studio.describe_scenes":
        body={"model":args.get("model","qwen3.5:4b"),"max_scenes":args.get("max_scenes",12)}
        return http("POST","/api/run-vision",body)
    if name=="studio.transcribe": return http("POST","/api/transcribe",{"path":args["path"],"model":args.get("model","base"),"language":args.get("language","auto"),"limit":args.get("limit",10)})
    if name=="studio.build_edl": return http("POST","/api/build-edl",{"seconds":args.get("seconds",180)})
    if name=="studio.run_qc":
        return http("POST","/api/run-qc",{"path":args.get("path",r"C:\davinci ai\_VideoProductionStudio\08_Deliverables"),"deep":args.get("deep",False)})
    if name=="studio.photo_upscale":
        body={"path":args["path"],"limit":args.get("limit",6),"scale":args.get("scale",2)}
        return http("POST","/api/photo-upscale",body)
    if name=="studio.generate_image":
        body={k:args[k] for k in ("prompt","negative_prompt","width","height","steps","cfg") if k in args}
        return http("POST","/api/generate-image",body)
    if name=="studio.restyle_photo":
        body={k:args[k] for k in ("image","prompt","strength") if k in args}
        return http("POST","/api/restyle-photo",body)
    if name=="studio.comfy_prompt_status":
        return http("GET","/api/comfy-prompt/"+str(args.get("prompt_id","")))
    if name=="studio.latest_edl": return http("GET","/api/latest-edl")
    return 404,{"error":f"Unknown tool: {name}"}
def send(obj):
    sys.stdout.buffer.write((json.dumps(obj,ensure_ascii=False)+"\n").encode("utf-8"));sys.stdout.buffer.flush()
def main():
    for raw in sys.stdin.buffer:
        try:
            req=json.loads(raw.decode("utf-8")); mid=req.get("id"); method=req.get("method")
            if method=="notifications/initialized": continue
            if method=="initialize":
                send({"jsonrpc":"2.0","id":mid,"result":{"protocolVersion":req.get("params",{}).get("protocolVersion","2025-11-25"),
                      "capabilities":{"tools":{"listChanged":False}},"serverInfo":{"name":"video-production-studio","version":"1.0.0"}}})
            elif method=="ping": send({"jsonrpc":"2.0","id":mid,"result":{}})
            elif method=="tools/list": send({"jsonrpc":"2.0","id":mid,"result":{"tools":TOOLS}})
            elif method=="tools/call":
                p=req.get("params",{}); code,result=call(p.get("name"),p.get("arguments") or {})
                send({"jsonrpc":"2.0","id":mid,"result":{"content":[{"type":"text","text":json.dumps(result,ensure_ascii=False,indent=2)}],"isError":code>=400}})
            elif mid is not None:
                send({"jsonrpc":"2.0","id":mid,"error":{"code":-32601,"message":f"Method not found: {method}"}})
        except Exception as exc:
            send({"jsonrpc":"2.0","id":None,"error":{"code":-32603,"message":str(exc)}})
if __name__=="__main__": main()
