from __future__ import annotations
import argparse, json, os, secrets, shutil, subprocess, sys, time
from pathlib import Path
import requests

ROOT = Path(__file__).resolve().parent
SERVER = "http://127.0.0.1:8188"
TEMPLATE = ROOT / "user" / "default" / "workflows" / "Wan2.2-TI2V-5B-Official.json"
OUTROOT = Path(r"C:\davinci ai\_VideoProductionStudio\_StudioEngine\workspace\AI_Director\generative_assets")

def model_gate():
    checks = {
        "diffusion": (ROOT/"models"/"diffusion_models"/"wan2.2_ti2v_5B_fp16.safetensors", 9.31e9),
        "vae": (ROOT/"models"/"vae"/"wan2.2_vae.safetensors", 1.31e9),
        "text_encoder": (ROOT/"models"/"text_encoders"/"umt5_xxl_fp8_e4m3fn_scaled.safetensors", 6.27e9),
    }
    details={}
    for name,(path,expected) in checks.items():
        size=path.stat().st_size if path.exists() else 0
        details[name]={"path":str(path),"size_bytes":size,"expected_min_bytes":int(expected*.995),"complete":size>=expected*.995}
    if not all(x["complete"] for x in details.values()):
        raise RuntimeError("Wan model bundle is incomplete: "+json.dumps(details))
    return details

def upload_image(image: Path) -> dict:
    with image.open("rb") as f:
        r=requests.post(SERVER+"/upload/image",
                        files={"image":(image.name,f,"image/png" if image.suffix.lower()==".png" else "image/jpeg")},
                        data={"type":"input","overwrite":"true"},timeout=180)
    r.raise_for_status()
    return r.json()

def api_graph(image_name: str, prompt: str, negative: str, output_prefix: str,
              width: int, height: int, length: int, steps: int, seed: int) -> dict:
    wf=json.loads(TEMPLATE.read_text(encoding="utf-8"))
    links={int(link[0]):[str(link[1]),int(link[2])] for link in wf["links"]}
    api={}
    for node in wf["nodes"]:
        t=node["type"]; wid=node.get("widgets_values",[]); ins={}
        for inp in node.get("inputs",[]):
            link=inp.get("link")
            if link is not None:
                ins[inp["name"]]=links[int(link)]
        if t=="MarkdownNote":
            continue
        if t=="UNETLoader":
            ins.update({"unet_name":wid[0],"weight_dtype":wid[1]})
        elif t=="CLIPLoader":
            ins.update({"clip_name":wid[0],"type":wid[1],"device":wid[2] if len(wid)>2 else "default"})
        elif t=="VAELoader":
            ins["vae_name"]=wid[0]
        elif t=="CLIPTextEncode":
            ins["text"]=prompt if int(node["id"])==6 else negative
        elif t=="ModelSamplingSD3":
            ins["shift"]=float(wid[0])
        elif t=="Wan22ImageToVideoLatent":
            ins.update({"width":width,"height":height,"length":length,"batch_size":1})
            ins["start_image"]=["56",0]
        elif t=="LoadImage":
            ins["image"]=image_name
        elif t=="KSampler":
            ins.update({"seed":seed,"steps":steps,"cfg":5.0,
                        "sampler_name":"uni_pc","scheduler":"simple","denoise":1.0})
        elif t=="VAEDecode":
            pass
        elif t=="CreateVideo":
            ins["fps"]=24.0
        elif t=="SaveVideo":
            ins.update({"filename_prefix":output_prefix,"format":"auto","codec":"auto"})
        else:
            raise RuntimeError(f"Unexpected node in official workflow: {t}")
        api[str(node["id"])]={"class_type":t,"inputs":ins}
    return api

def main():
    p=argparse.ArgumentParser(description="Queue a Wan 2.2 TI2V 5B image-to-video shot in local ComfyUI.")
    p.add_argument("--image",required=True,type=Path)
    p.add_argument("--prompt",required=True)
    p.add_argument("--negative",default="blurry, flicker, jitter, oversharpening, artificial textures, deformed objects, warped architecture, duplicate subjects, added text, logos, watermarks, abrupt camera motion, unstable geometry, low quality")
    p.add_argument("--name",default="AIStudio_Broll")
    p.add_argument("--width",type=int,default=832)
    p.add_argument("--height",type=int,default=480)
    p.add_argument("--frames",type=int,default=81)
    p.add_argument("--steps",type=int,default=20)
    p.add_argument("--seed",type=int,default=0)
    p.add_argument("--timeout",type=int,default=3600)
    a=p.parse_args()
    image=a.image.resolve()
    if not image.is_file(): raise SystemExit(f"Image not found: {image}")
    if a.width%16 or a.height%16 or (a.frames-1)%4: raise SystemExit("Use width/height divisible by 16 and frame count 4n+1.")
    model_details=model_gate()
    OUTROOT.mkdir(parents=True,exist_ok=True)
    print("Model gate passed:",json.dumps(model_details),flush=True)
    upload=upload_image(image)
    image_name=upload.get("name")
    if not image_name: raise RuntimeError(f"ComfyUI upload did not return a name: {upload}")
    seed=a.seed or secrets.randbelow(2**32)
    prefix=f"AIStudio/{a.name}"
    graph=api_graph(image_name,a.prompt,a.negative,prefix,a.width,a.height,a.frames,a.steps,seed)
    client="ai-studio-"+str(secrets.token_hex(8))
    r=requests.post(SERVER+"/prompt",json={"prompt":graph,"client_id":client},timeout=120)
    if r.status_code>=400: raise RuntimeError(f"ComfyUI rejected workflow {r.status_code}: {r.text[:5000]}")
    data=r.json()
    pid=data["prompt_id"]
    print(json.dumps({"queued":True,"prompt_id":pid,"client_id":client,"seed":seed,
                      "source_image":str(image),"image_uploaded":upload,
                      "width":a.width,"height":a.height,"frames":a.frames,"fps":24,
                      "prompt":a.prompt},indent=2,ensure_ascii=False),flush=True)
    start=time.time()
    history=None
    while time.time()-start<a.timeout:
        q=requests.get(SERVER+"/queue",timeout=10).json()
        h=requests.get(SERVER+"/history/"+pid,timeout=10).json()
        if pid in h:
            history=h[pid]
            if history.get("outputs"):
                break
            if history.get("status",{}).get("completed"):
                break
        time.sleep(5)
    if history is None: raise TimeoutError(f"ComfyUI job timed out: {pid}")
    if history.get("status",{}).get("status_str")=="error" or history.get("status",{}).get("completed") is False:
        raise RuntimeError(f"ComfyUI job failed: {json.dumps(history.get('status',{}),ensure_ascii=False)[:5000]}")
    files=[]
    for node_id,out in history.get("outputs",{}).items():
        for key in ("videos","gifs","images"):
            for item in out.get(key,[]) or []:
                sub=item.get("subfolder","")
                source=ROOT/"output"/sub/item["filename"]
                if source.exists():
                    target=OUTROOT/f"{a.name}_{source.name}"
                    shutil.copy2(source,target)
                    files.append({"path":str(target),"bytes":target.stat().st_size,
                                  "source":str(source),"node_id":node_id,"type":key})
    report={"prompt_id":pid,"seed":seed,"image":str(image),"upload":upload,
            "prompt":a.prompt,"history_status":history.get("status"),"files":files,
            "elapsed_seconds":round(time.time()-start,2)}
    report_path=OUTROOT/f"{a.name}_generation_report.json"
    report_path.write_text(json.dumps(report,indent=2,ensure_ascii=False),encoding="utf-8")
    if not files: raise RuntimeError("ComfyUI finished without a captured video/image output; inspect history report.")
    print(json.dumps(report,indent=2,ensure_ascii=False),flush=True)

if __name__=="__main__":
    main()
