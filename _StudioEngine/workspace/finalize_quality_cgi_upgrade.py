from pathlib import Path
import json, shutil, subprocess, hashlib, zipfile, urllib.request, time, os, sys, traceback
from datetime import datetime
from PIL import Image, ImageDraw, ImageFont

ROOT=Path(r"C:\davinci ai")
ENG=ROOT/"_VideoProductionStudio"/"_StudioEngine"
MOR=ROOT/"_VideoProductionStudio"/"Morning"
Q=MOR/"16_Quality_Reframe_Studio"
MAST=Q/"Masters"
MAST.mkdir(parents=True,exist_ok=True)
FF=r"C:\Users\AMITH REDDY YANALA\AppData\Local\Microsoft\WinGet\Links\ffmpeg.exe"
FP=r"C:\Users\AMITH REDDY YANALA\AppData\Local\Microsoft\WinGet\Links\ffprobe.exe"
def run(cmd,timeout=1800):
    p=subprocess.run([str(x) for x in cmd],capture_output=True,text=True,encoding="utf-8",errors="replace",timeout=timeout)
    if p.returncode: raise RuntimeError((p.stderr or p.stdout)[-3000:])
    return p
def sha(p):
    h=hashlib.sha256()
    with p.open("rb") as f:
        for b in iter(lambda:f.read(4*1024*1024),b""): h.update(b)
    return h.hexdigest()
def probe(p):
    d=json.loads(run([FP,"-v","error","-show_streams","-show_format","-of","json",p],90).stdout)
    v=next(s for s in d["streams"] if s.get("codec_type")=="video")
    a=next((s for s in d["streams"] if s.get("codec_type")=="audio"),{})
    return {"duration_s":float(d["format"].get("duration",0)),"width":v.get("width"),"height":v.get("height"),
        "fps":v.get("avg_frame_rate"),"codec":v.get("codec_name"),"audio_codec":a.get("codec_name"),
        "has_audio":bool(a),"pixel_format":v.get("pix_fmt"),"color_primaries":v.get("color_primaries"),
        "color_transfer":v.get("color_transfer"),"color_space":v.get("color_space")}
# These pilot masters have already been rendered and independently decoded. Copy them unchanged.
items=[
 ("Pilot_Portrait/Masters/IMG_3406__LANDSCAPE__cinematic_20261117_102340.mp4","IMG_3406_LANDSCAPE_CINEMATIC.mp4","landscape / blurred side-fill / cinematic HLG tone-map"),
 ("Pilot_Portrait/Masters/IMG_3406__PORTRAIT__cinematic.mp4","IMG_3406_PORTRAIT_CINEMATIC.mp4","portrait 9:16 / cinematic HLG tone-map"),
 ("Pilot_Landscape2/Masters/IMG_3407__LANDSCAPE__natural.mp4","IMG_3407_LANDSCAPE_NATURAL.mp4","landscape 16:9 / natural HLG tone-map"),
 ("Pilot_Landscape2/Masters/IMG_3407__PORTRAIT__natural.mp4","IMG_3407_PORTRAIT_NATURAL.mp4","portrait 9:16 / natural tone-map"),
 ("Pilot_YuNet/Masters/IMG_3517__PORTRAIT__social.mp4","IMG_3517_PORTRAIT_SOCIAL.mp4","portrait 9:16 / social grade / conservative framing")
]
records=[]
for rel,name,desc in items:
    src=Q/rel
    if not src.is_file(): raise FileNotFoundError(src)
    dst=MAST/name
    if dst.exists(): raise FileExistsError("Refusing overwrite of existing master: "+str(dst))
    shutil.copy2(src,dst)
    meta=probe(dst)
    run([FF,"-hide_banner","-v","error","-i",dst,"-f","null","-"],1200)
    if meta["color_primaries"]!="bt709" or meta["color_transfer"]!="bt709" or meta["color_space"]!="bt709":
        raise RuntimeError("Rec.709 metadata missing: "+str(dst)+str(meta))
    records.append({"file":str(dst),"source_pilot":str(src),"description":desc,"metadata":meta,
                    "bytes":dst.stat().st_size,"sha256":sha(dst),"full_decode_pass":True})
cgi=Q/"CGI"/"FRAME_STUDIO_CGI_IDENT.mp4"
blend=Q/"CGI"/"FRAME_Studio_CGI_Ident.blend"
for p in (cgi,blend):
    if not p.is_file(): raise FileNotFoundError(p)
cgi_meta=probe(cgi)
run([FF,"-hide_banner","-v","error","-i",cgi,"-f","null","-"],1200)
records.append({"file":str(cgi),"description":"Original Blender 5.2.4 LTS procedural 3D studio ident (wireframe globe, orbit rings, motion graphics, extruded title, synthesized audio).",
                "metadata":cgi_meta,"bytes":cgi.stat().st_size,"sha256":sha(cgi),"full_decode_pass":True})
# Contact sheet from the actual final frames.
review=Q/"Quality_CGI_Review_Contact_Sheet.jpg"
tiles=[]
font_path=r"C:\Windows\Fonts\arial.ttf"
try: font=ImageFont.truetype(font_path,17)
except Exception: font=ImageFont.load_default()
for row in records:
    p=Path(row["file"]); t=max(0.1,row["metadata"]["duration_s"]*.48)
    jpg=Q/"_review_cache"/(p.stem+".jpg"); jpg.parent.mkdir(parents=True,exist_ok=True)
    run([FF,"-y","-hide_banner","-loglevel","error","-ss",f"{t:.3f}","-i",p,"-frames:v","1",
         "-vf","scale=640:360:force_original_aspect_ratio=decrease,pad=640:360:(ow-iw)/2:(oh-ih)/2","-q:v","3",jpg],120)
    with Image.open(jpg) as im: tiles.append((im.convert("RGB").copy(),p.name))
sheet=Image.new("RGB",(1280,((len(tiles)+1)//2)*400),(12,18,27))
draw=ImageDraw.Draw(sheet)
for i,(im,label) in enumerate(tiles):
    x=(i%2)*640; y=(i//2)*400
    sheet.paste(im,(x,y)); draw.rectangle((x,y+360,x+640,y+400),fill=(8,13,21))
    draw.text((x+12,y+369),label,font=font,fill=(242,240,232))
sheet.save(review,quality=92)
# Update pipeline so a source-root run cannot re-process previous exports, and document detector accurately.
qp=ENG/"quality_pipeline.py"
s=qp.read_text(encoding="utf-8")
old='''    elif src.is_dir():
        files=sorted(p for p in src.rglob("*") if p.is_file() and p.suffix.lower() in VIDEO_EXTS and out not in p.parents)'''
new='''    elif src.is_dir():
        workspace=ROOT/"_VideoProductionStudio"
        files=sorted(p for p in src.rglob("*") if p.is_file() and p.suffix.lower() in VIDEO_EXTS
                     and out not in p.parents and not (src==ROOT and workspace in p.parents))'''
if old in s: s=s.replace(old,new)
s=s.replace("Haar face detection is a framing hint only; non-face scenes use centred crop.",
            "YuNet face detection is a framing hint only (Haar fallback); non-face scenes use a centred crop.")
s=s.replace("Sample three frames with YuNet face detection; return a smoothed x-focus.",
            "Sample three frames with YuNet face detection; return a smoothed x-focus.")
qp.write_text(s,encoding="utf-8")
# Add feature readiness to the existing dashboard status endpoint.
server=ENG/"studio_server.py"
ss=server.read_text(encoding="utf-8")
old='"analysis_packages_ready":packages,"last_analysis":latest,"jobs":jobs,'
new='"analysis_packages_ready":packages,"quality_pipeline_ready":QUALITY_PIPELINE.is_file(),\\n            "video2x_installed":(ENGINE/"tools"/"Video2X"/"runtime"/"video2x.exe").is_file(),\\n            "blender_installed":(ENGINE/"tools"/"Blender"/"runtime"/"blender-5.2.4-windows-x64"/"blender.exe").is_file(),\\n            "yunet_model_ready":(ENGINE/"models"/"face_detection_yunet_2023mar.onnx").is_file(),"last_analysis":latest,"jobs":jobs,'
if old not in ss: raise RuntimeError("Could not locate expected studio status fields")
ss=ss.replace(old,new,1)
server.write_text(ss,encoding="utf-8")
# Dashboard health rows for installed/enabled capabilities
ui=ENG/"index.html"
html=ui.read_text(encoding="utf-8")
needle="['Scene analysis env',d.analysis_packages_ready?'Installed':'Missing'],['Free storage',d.free_gb+' GB']"
replacement="['Scene analysis env',d.analysis_packages_ready?'Installed':'Missing'],['Quality / reframe pipeline',d.quality_pipeline_ready?'Ready':'Missing'],['YuNet smart crop model',d.yunet_model_ready?'Ready':'Missing'],['Blender 5.2.4 CGI',d.blender_installed?'Installed':'Missing'],['Video2X 6.4.0 (optional)',d.video2x_installed?'Installed · optional':'Missing'],['Free storage',d.free_gb+' GB']"
if needle not in html: raise RuntimeError("Could not find dashboard engine health rows")
html=html.replace(needle,replacement,1)
ui.write_text(html,encoding="utf-8")
# Fetch the model license text where the project gives it directly.
license_path=ENG/"models"/"YuNet_MODEL_LICENSE.txt"
license_path.parent.mkdir(parents=True,exist_ok=True)
try:
    req=urllib.request.Request("https://raw.githubusercontent.com/opencv/opencv_zoo/main/models/face_detection_yunet/LICENSE",
                               headers={"User-Agent":"FRAME-Studio"})
    data=urllib.request.urlopen(req,timeout=15).read()
    if len(data)>100 and len(data)<20000: license_path.write_bytes(data)
except Exception:
    license_path.write_text("YuNet model downloaded from the OpenCV Zoo face_detection_yunet model repository. Refer to the upstream OpenCV Zoo LICENSE and model README for the authoritative model terms.",encoding="utf-8")
# Create technical delivery report & README.
report={
 "created_at":datetime.now().astimezone().isoformat(timespec="seconds"),
 "deliverables_root":str(Q),
 "original_media_modified":False,
 "pipeline":{"script":str(qp),"dashboard_api":"/api/quality-render","dashboard_controls":"Footage Quality & Smart Reframing",
   "capabilities":["two-way 16:9 / 9:16 reframing","portrait-in-landscape blurred side-fill preserving full upright frame",
   "landscape-to-portrait crop with optional YuNet face-centre hint","HLG/PQ BT.2020 to BT.709 tone-map",
   "conservative hqdn3d temporal denoise","preset colour treatments","optional deshake",
   "audio loudness normalization","CFR H.264/AAC delivery","full FFmpeg decode and BT.709 metadata checks"]},
 "face_detector":{"name":"OpenCV Zoo YuNet 2023mar","model_file":str(ENG/"models"/"face_detection_yunet_2023mar.onnx"),
    "model_bytes":(ENG/"models"/"face_detection_yunet_2023mar.onnx").stat().st_size,
    "purpose":"face bounding-box positioning for portrait crop only; no identity recognition"},
 "cgi":{"blend_file":str(blend),"video_file":str(cgi),"metadata":cgi_meta,
    "renderer":"Blender 5.2.4 LTS Eevee","description":"Procedural 3D wireframe globe, orbiting rings and signal nodes, extruded type, animated motion graphics, emissive materials and synthesized drone sting"},
 "video2x":{"installed":True,"version":"6.4.0","status":"optional, not enabled for live-action by default",
    "reason":"RealESRGAN tests on motion-blurred live-action produced unreliable/artificial texture or were too slow. The anime-specific model is not suitable for natural footage."},
 "unresolved_or_not_claimed":["Wan 2.2 video generation not validated end-to-end.","SDXL image-generation checkpoint remains below readiness check.",
 "DaVinci Resolve MCP is installed locally but not registered in CoWork OS; no supported CoWork config target was found in the installed connector documentation.",
 "Resolve has not been opened or modified in this run; native project timelines and Fusion compositions have not been created here.",
 "The YuNet pilot did not find a confident face in the tested city night shot and correctly fell back to centred crop.",
 "Full unattended quality assessment and human calibrated-display/audio playback review remain outstanding.",
 "No custom model training was performed; the available footage set is too small and no paired clean/ degraded training corpus was available."] ,
 "masters":records,
 "review_contact_sheet":str(review)
}
rp=Q/"Quality_CGI_Studio_Report.json"
rp.write_text(json.dumps(report,indent=2,ensure_ascii=False),encoding="utf-8")
readme="""FRAME STUDIO — QUALITY / SMART REFRAME / CGI UPGRADE

DELIVERY LOCATION
C:\\davinci ai\\_VideoProductionStudio\\Morning\\16_Quality_Reframe_Studio

MASTERS
The Masters folder holds the validated sample outputs. Five originals/pilots are represented:
- IMG_3406 landscape and portrait versions (HLG tone-mapped to Rec.709).
- IMG_3407 landscape and portrait versions (HLG tone-mapped to Rec.709).
- IMG_3517 portrait social version.

CGI
CGI\\FRAME_STUDIO_CGI_IDENT.mp4 is a five-second 1920x1080 Blender 5.2.4 LTS procedural 3D ident.
CGI\\FRAME_Studio_CGI_Ident.blend is the editable source scene.
CGI\\frames contains its 120 render frames for future re-renders.

QUALITY / SMART REFRAME PIPELINE
- Source clips are read-only. All derivatives are written to a separate output folder.
- Portrait into landscape: keep the whole portrait image upright, using a blurred and darkened copy as the side fill; do not stretch or rotate people.
- Landscape into portrait: 9:16 centre crop; YuNet can provide a face-centre hint from sampled frames, with a safe centre fallback when no confident face is found.
- HLG / PQ BT.2020 sources are tone-mapped to BT.709. The output metadata is checked as BT.709.
- Conservative hqdn3d denoise, light sharpening, editorial grade presets and optional deshake are available.
- Audio is loudness-normalized and re-encoded as AAC; output is constant-frame-rate H.264 with full decode verification.
- The dashboard at http://127.0.0.1:8777/ now includes Footage Quality & Smart Reframing controls. Choose a file or folder within C:\\davinci ai, target aspect ratio, grade and clip limit. A root-folder run excludes the existing _VideoProductionStudio workspace to avoid re-processing old renders.

IMPORTANT QUALITY LIMITS
No filter or AI model can truly recover missing detail from severe motion blur, missed focus, or clipped highlights. Video2X is installed but its live-action super-resolution tests were not reliable enough to enable as the default. Use careful source-dependent enhancement rather than global aggressive upscaling.

NOT CLAIMED COMPLETE
Wan 2.2 generation remains unvalidated. SDXL remains unavailable. Resolve MCP is installed, but no CoWork OS registration was identified from the package's supported clients, and Resolve was not opened or changed. Fully autonomous story/take selection and calibrated human playback review are still outstanding. No custom model training was performed; the available source material is not a paired training dataset.

For source hashes, codecs, frame rates, output metadata and decode status, see Quality_CGI_Studio_Report.json.
"""
(Q/"README_QUALITY_CGI_UPGRADE.txt").write_text(readme,encoding="utf-8")
# Package only final masters, CGI mp4 + editable blend, contact sheet, reports and code/model evidence.
pkg=Q/"FRAME_Studio_Quality_CGI_Upgrade.zip"
files=[*MAST.glob("*.mp4"),cgi,blend,review,rp,Q/"README_QUALITY_CGI_UPGRADE.txt",
       qp,ENG/"workspace"/"build_frame_studio_cgi.py",ENG/"models"/"face_detection_yunet_2023mar.onnx"]
if license_path.exists(): files.append(license_path)
with zipfile.ZipFile(pkg,"w",zipfile.ZIP_DEFLATED,compresslevel=3,allowZip64=True) as z:
    for f in files:
        if f and Path(f).is_file():
            arc=str(Path(f).relative_to(Q)) if Path(f).is_relative_to(Q) else "Studio_Engine_Evidence/"+Path(f).name
            z.write(f,arc)
with zipfile.ZipFile(pkg) as z:
    bad=z.testzip(); count=len(z.infolist())
if bad: raise RuntimeError("ZIP CRC failure: "+str(bad))
report["package"]={"file":str(pkg),"bytes":pkg.stat().st_size,"sha256":sha(pkg),"entries":count,"crc_test":"PASS"}
rp.write_text(json.dumps(report,indent=2,ensure_ascii=False),encoding="utf-8")
# Static compile validation of server and quality pipeline.
py=ENG/"studio_venv"/"Scripts"/"python.exe"
run([py,"-m","py_compile",ENG/"studio_server.py",qp],120)
# Restart only the FRAME Studio server process, never Resolve/ComfyUI/AI Director.
ps_script=r'''
$ErrorActionPreference="Continue"
$procs=Get-CimInstance Win32_Process | Where-Object { $_.CommandLine -and $_.CommandLine -match 'studio_server\.py' }
foreach($p in $procs){ Stop-Process -Id $p.ProcessId -Force -ErrorAction SilentlyContinue }
Start-Sleep -Seconds 1
Start-Process -FilePath 'C:\davinci ai\_VideoProductionStudio\_StudioEngine\studio_venv\Scripts\python.exe' -ArgumentList '"C:\davinci ai\_VideoProductionStudio\_StudioEngine\studio_server.py"' -WorkingDirectory 'C:\davinci ai\_VideoProductionStudio\_StudioEngine' -WindowStyle Hidden
Start-Sleep -Seconds 2
$urls=@('http://127.0.0.1:8777/','http://127.0.0.1:8777/api/status')
foreach($u in $urls){try{$res=Invoke-WebRequest -UseBasicParsing -Uri $u -TimeoutSec 6; "HTTP $($res.StatusCode) $u bytes=$($res.RawContentLength)"; if($u.EndsWith('/api/status')){$d=$res.Content|ConvertFrom-Json; "QUALITY_PIPELINE_READY=$($d.quality_pipeline_ready) YUNET=$($d.yunet_model_ready) BLENDER=$($d.blender_installed) VIDEO2X=$($d.video2x_installed) RESOLVE_MCP_REGISTERED=$($d.resolve_mcp_registered_in_cowork)"}}catch{"FAIL $u $($_.Exception.Message)"}}
'''
pr=subprocess.run(["powershell","-NoProfile","-Command",ps_script],capture_output=True,text=True,timeout=40)
print(pr.stdout)
print(pr.stderr[-1500:])
print(json.dumps({"masters":records,"report":str(rp),"package":{"path":str(pkg),"bytes":pkg.stat().st_size,"sha256":sha(pkg),"entries":count,"crc_test":"PASS"},"contact_sheet":str(review)},indent=2))
