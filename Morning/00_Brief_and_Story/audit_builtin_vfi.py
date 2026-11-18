import json,urllib.request,os,subprocess
from pathlib import Path
base="http://127.0.0.1:8188"
names=["FrameInterpolationModelLoader","FrameInterpolate","LoadVideo","GetVideoComponents","CreateVideo","SaveVideo","VHS_LoadVideoFFmpeg","VHS_VideoCombine","RTXTrueHDR","RTXVideoSuperResolution"]
out={}
for n in names:
 try:
  with urllib.request.urlopen(base+"/object_info/"+n,timeout=12) as r:d=json.load(r).get(n,{})
  out[n]={"available":bool(d),"input_order":d.get("input_order"),"output_name":d.get("output_name"),"input":d.get("input")}
 except Exception as e:out[n]={"available":False,"error":repr(e)}
root=Path(r"C:\davinci ai\_VideoProductionStudio\_StudioEngine\ComfyUI")
modeldir=root/"models"/"frame_interpolation"
out["model_dir"]={"path":str(modeldir),"exists":modeldir.exists(),"files":[{"name":p.name,"bytes":p.stat().st_size} for p in modeldir.glob("*")] if modeldir.exists() else []}
out["paths"]={"comfy_root":str(root),"python":str(root/".venv"/"Scripts"/"python.exe")}
out["http_queue"]=urllib.request.urlopen(base+"/queue",timeout=10).read().decode()[:3000]
Path(r"C:\davinci ai\_VideoProductionStudio\Morning\12_Reports\comfy_builtin_vfi_audit.json").write_text(json.dumps(out,indent=2),encoding="utf-8")
print(json.dumps(out,indent=2)[:18000])
