import json, os, sys, shutil, subprocess, importlib.util
from pathlib import Path
root=Path(r"C:\davinci ai\_VideoProductionStudio\_StudioEngine")
comfy=root/"ComfyUI"
report={"python":sys.version,"executable":sys.executable,"comfy_dir":str(comfy),
        "free_gb":round(shutil.disk_usage("C:/").free/1024**3,2),
        "ports":{},"modules":{}}
for name in ["torch","torchvision","torchaudio","comfy","PIL","cv2","numpy","safetensors","transformers","aiohttp","av"]:
    report["modules"][name]=bool(importlib.util.find_spec(name))
try:
 import torch
 report["torch"]={"version":torch.__version__,"cuda":torch.version.cuda,"available":torch.cuda.is_available()}
 if torch.cuda.is_available():
  report["torch"]["device"]=torch.cuda.get_device_name(0)
  report["torch"]["total_vram_gb"]=round(torch.cuda.get_device_properties(0).total_memory/1024**3,2)
except Exception as e: report["torch_error"]=repr(e)
try:
 from urllib.request import urlopen
 for p in [8188,8765]:
  try:
   x=urlopen(f"http://127.0.0.1:{p}/system_stats",timeout=2)
   report["ports"][str(p)]={"http":x.status,"body":x.read(1000).decode("utf-8","replace")}
  except Exception as e: report["ports"][str(p)]=repr(e)
except Exception as e: report["port_error"]=repr(e)
nodes=comfy/"custom_nodes"
report["custom_nodes"]={p.name:{"git":(p/".git").exists(),"requirements":(p/"requirements.txt").exists()} for p in nodes.iterdir() if p.is_dir() and not p.name.startswith("__")}
models=comfy/"models"
report["models"]={}
for p in models.iterdir():
 if p.is_dir():
  files=[x for x in p.rglob("*") if x.is_file()]
  report["models"][p.name]={"files":len(files),"bytes":sum(x.stat().st_size for x in files)}
print(json.dumps(report,indent=2))
