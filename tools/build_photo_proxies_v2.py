from pathlib import Path
import importlib.util, subprocess, json, sys, traceback

WORK=Path(r"C:\davinci ai\_VideoProductionStudio")
MODFILE=WORK/"tools"/"render_travel_edits.py"
spec=importlib.util.spec_from_file_location("edits", MODFILE)
m=importlib.util.module_from_spec(spec); spec.loader.exec_module(m)
FF=r"C:\Users\AMITH REDDY YANALA\AppData\Local\Microsoft\WinGet\Links\ffmpeg.exe"
PHOTO_DIR=WORK/"01_Analysis"/"photo_thumbs"
OUT=WORK/"05_MakeMyClip"/"photo_proxies_v2"
OUT.mkdir(parents=True, exist_ok=True)

# Keep the longest requested exposure for each still so every NLE trim stays inside its source.
items={}
for edit in m.EDITS:
    for seg in edit["segments"]:
        if seg["kind"] != "photo":
            continue
        stem=Path(seg["file"]).stem
        items[stem]=max(float(seg["duration"]), items.get(stem, 0.0))
print("Unique stills:", len(items), "proxy duration: 6.0 sec", flush=True)

results=[]
for i,(stem,need) in enumerate(items.items(),1):
    src=PHOTO_DIR/(stem+".jpg")
    if not src.exists():
        alt=PHOTO_DIR/(stem+" - Copy.jpg")
        if alt.exists(): src=alt
    if not src.exists():
        print("MISSING",stem,flush=True); continue
    for orientation,W,H,FPS in [("landscape",1920,1080,24),("portrait",1080,1920,30)]:
        folder=OUT/orientation
        folder.mkdir(parents=True,exist_ok=True)
        dest=folder/(stem+".mp4")
        if dest.exists() and dest.stat().st_size>50000:
            continue
        if W>H:
            vf=(f"split=2[bg][fg];[bg]scale={W}:{H}:force_original_aspect_ratio=increase,crop={W}:{H},gblur=sigma=22,eq=brightness=-0.15:saturation=0.78[bb];"
                f"[fg]scale={W-80}:{H-80}:force_original_aspect_ratio=decrease[ff];[bb][ff]overlay=(W-w)/2:(H-h)/2,setsar=1,fps={FPS},format=yuv420p")
        else:
            vf=(f"split=2[bg][fg];[bg]scale={W}:{H}:force_original_aspect_ratio=increase,crop={W}:{H},gblur=sigma=26,eq=brightness=-0.16:saturation=0.75[bb];"
                f"[fg]scale={W-44}:{H-80}:force_original_aspect_ratio=decrease[ff];[bb][ff]overlay=(W-w)/2:(H-h)/2,setsar=1,fps={FPS},format=yuv420p")
        cmd=[FF,"-y","-hide_banner","-loglevel","error","-loop","1","-framerate",str(FPS),"-t","6.0","-i",str(src),
             "-vf",vf,"-an","-c:v","h264_nvenc","-preset","p4","-cq","25","-b:v","0","-pix_fmt","yuv420p","-movflags","+faststart",str(dest)]
        cp=subprocess.run(cmd,capture_output=True,text=True,timeout=240)
        if cp.returncode:
            # CPU fallback if the encoder is temporarily unavailable.
            cpu=cmd.copy(); pos=cpu.index("-c:v"); cpu[pos:pos+9]=["-c:v","libx264","-preset","veryfast","-crf","23","-pix_fmt","yuv420p"]
            cp=subprocess.run(cpu,capture_output=True,text=True,timeout=300)
        if cp.returncode or not dest.exists() or dest.stat().st_size<50000:
            print("ERROR",stem,orientation,(cp.stderr or "")[-350:],flush=True); continue
        results.append({"stem":stem,"orientation":orientation,"duration":6.0,"bytes":dest.stat().st_size,"path":str(dest)})
    print(f"[{i}/{len(items)}] {stem}",flush=True)
(OUT/"manifest.json").write_text(json.dumps(results,indent=2),encoding="utf-8")
print("DONE",len(results),"new proxies",flush=True)
