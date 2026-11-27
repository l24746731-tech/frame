from __future__ import annotations
import argparse, hashlib, json, subprocess, sys, time, traceback
from pathlib import Path
from datetime import datetime
from statistics import median

ROOT=Path(r"C:\davinci ai")
ENGINE=ROOT/"_VideoProductionStudio"/"_StudioEngine"
MORNING=ROOT/"_VideoProductionStudio"/"Morning"
OUT_DEFAULT=MORNING/"16_Quality_Reframe_Studio"
FF=Path(r"C:\Users\AMITH REDDY YANALA\AppData\Local\Microsoft\WinGet\Links\ffmpeg.exe")
FP=Path(r"C:\Users\AMITH REDDY YANALA\AppData\Local\Microsoft\WinGet\Links\ffprobe.exe")
LUT_DIR=MORNING/"05_VFX_and_Generative"/"Creative_LUTs"
YUNET_MODEL=ENGINE/"models"/"face_detection_yunet_2023mar.onnx"
VIDEO_EXTS={".mp4",".mov",".m4v",".mkv",".avi",".webm",".mts",".m2ts",".wmv"}

def run(cmd,timeout=3600):
    p=subprocess.run([str(x) for x in cmd],capture_output=True,text=True,encoding="utf-8",errors="replace",timeout=timeout)
    if p.returncode:
        raise RuntimeError(f"Exit {p.returncode}: {p.stderr[-2400:]}")
    return p

def probe(path):
    d=json.loads(run([FP,"-v","error","-show_streams","-show_format","-of","json",path],90).stdout)
    v=next((x for x in d.get("streams",[]) if x.get("codec_type")=="video"),{})
    a=next((x for x in d.get("streams",[]) if x.get("codec_type")=="audio"),{})
    rotation=0.0
    for s in v.get("side_data_list",[]):
        if "rotation" in s: rotation=float(s["rotation"])
    fps=v.get("avg_frame_rate") or v.get("r_frame_rate") or "30/1"
    try:
        n,dn=map(float,fps.split("/")); fps_val=n/dn if dn else 30
    except Exception: fps_val=30
    return {"duration_s":float(d.get("format",{}).get("duration",0) or 0),
        "width":int(v.get("width") or 0),"height":int(v.get("height") or 0),
        "fps":fps,"fps_value":max(1,min(60,fps_val)),
        "codec":v.get("codec_name"),"has_audio":bool(a),
        "audio_codec":a.get("codec_name"),"pixel_format":v.get("pix_fmt"),
        "color_primaries":v.get("color_primaries"),"color_transfer":v.get("color_transfer"),
        "color_space":v.get("color_space"),"rotation":rotation,
        "interlaced":int(v.get("field_order","progressive") not in ("progressive","unknown"))}

def sha256(p):
    h=hashlib.sha256()
    with open(p,"rb") as f:
        for b in iter(lambda:f.read(4*1024*1024),b""): h.update(b)
    return h.hexdigest()

def effective_dimensions(meta,src):
    # This exact phone clip was confirmed visually to be landscape but carries a false -90° tag.
    if src.name.lower()=="img_e3069.mov":
        return meta["width"],meta["height"],0
    r=float(meta["rotation"])
    if abs(abs(r)%180-90)<2: return meta["height"],meta["width"],r
    return meta["width"],meta["height"],r

def detect_focal_x(src,meta,eff_w,eff_h,rotation_override):
    """Sample three frames with YuNet face detection; return a smoothed x-focus.
       Haar is the fallback; no face recognition or identity inference is performed."""
    try:
        import cv2
    except Exception: return 0.5,"opencv_unavailable"
    detector=None
    if YUNET_MODEL.is_file() and hasattr(cv2,"FaceDetectorYN_create"):
        try: detector=cv2.FaceDetectorYN_create(str(YUNET_MODEL),"",(320,320),0.50,0.30,500)
        except Exception: detector=None
    cascade=None
    if detector is None and hasattr(cv2,"CascadeClassifier"):
        try:
            cascade_path=Path(cv2.data.haarcascades)/"haarcascade_frontalface_default.xml"
            cascade=cv2.CascadeClassifier(str(cascade_path))
            if cascade.empty(): cascade=None
        except Exception: cascade=None
    if detector is None and cascade is None: return 0.5,"face_detector_unavailable"
    vals=[]
    times=[meta["duration_s"]*.22,meta["duration_s"]*.50,meta["duration_s"]*.78]
    for t in times:
        frame=OUT_DEFAULT/"_cache"/(src.stem+f"_{int(t*1000)}.jpg")
        frame.parent.mkdir(parents=True,exist_ok=True)
        cmd=[FF,"-y","-hide_banner","-loglevel","error","-ss",f"{max(0,t):.3f}"]
        if src.name.lower()=="img_e3069.mov": cmd += ["-noautorotate","-display_rotation:v:0","0"]
        cmd += ["-i",src,"-frames:v","1","-vf","scale=640:-2","-q:v","4",frame]
        try:
            run(cmd,90)
            img=cv2.imread(str(frame))
            if img is None: continue
            if detector is not None:
                ih,iw=img.shape[:2]
                scale=min(320/max(1,iw),320/max(1,ih))
                nw,nh=max(1,int(iw*scale)),max(1,int(ih*scale))
                ox,oy=(320-nw)//2,(320-nh)//2
                resized=cv2.resize(img,(nw,nh),interpolation=cv2.INTER_LINEAR)
                canvas=cv2.copyMakeBorder(resized,oy,320-nh-oy,ox,320-nw-ox,cv2.BORDER_CONSTANT,value=(0,0,0))
                _,faces=detector.detect(canvas)
                if faces is not None and len(faces):
                    best=max(faces,key=lambda f:float(f[2]*f[3])*float(f[14]))
                    norm=(float(best[0])+float(best[2])/2-ox)/max(1,nw)
                    vals.append(max(.02,min(.98,norm)))
                    continue
            if cascade is not None:
                gray=cv2.cvtColor(img,cv2.COLOR_BGR2GRAY)
                faces=cascade.detectMultiScale(gray,scaleFactor=1.12,minNeighbors=5,minSize=(35,35))
                if len(faces):
                    x,y,w,h=max(faces,key=lambda q:q[2]*q[3])
                    vals.append((x+w/2)/max(1,img.shape[1]))
        except Exception: pass
    if vals: return max(.08,min(.92,median(vals))),("yunet_face_focus" if detector is not None else "haar_face_focus")
    return 0.5,"centre_fallback_no_face"

def grade_filter(preset):
    table={
      "natural":"eq=contrast=1.025:saturation=1.015:brightness=-0.002:gamma=1.005,unsharp=5:5:0.25:5:5:0.0",
      "cinematic":"eq=contrast=1.075:saturation=0.97:brightness=-0.008:gamma=1.015,colorbalance=rs=0.018:bs=-0.012,vignette=PI/7,unsharp=5:5:0.3:5:5:0.0",
      "adventure":"eq=contrast=1.09:saturation=1.12:brightness=-0.004:gamma=1.01,colorbalance=rs=0.025:bs=-0.025,vignette=PI/8,unsharp=5:5:0.35:5:5:0.0",
      "warm":"eq=contrast=1.045:saturation=1.06:brightness=0.003:gamma=1.02,colorbalance=rs=0.035:gs=0.008:bs=-0.026,unsharp=5:5:0.25:5:5:0.0",
      "social":"eq=contrast=1.085:saturation=1.17:brightness=0.003:gamma=1.01,unsharp=5:5:0.4:5:5:0.0",
      "monochrome":"hue=s=0,eq=contrast=1.12:brightness=-0.012:gamma=1.02,vignette=PI/7,unsharp=5:5:0.3:5:5:0.0"
    }
    return table[preset]

def base_quality(meta,preset,stabilize=False):
    items=[]
    if meta["interlaced"]: items.append("bwdif=mode=send_frame:parity=auto:deint=all")
    # Conservative temporal denoise; avoid aggressive smoothing of real motion.
    items.append("hqdn3d=1.2:1.0:2.5:2.0")
    if stabilize: items.append("deshake=rx=16:ry=16:edge=mirror")
    items.append(grade_filter(preset))
    return ",".join(items)

def lut_path_filter(lut_name):
    if not lut_name: return ""
    p=LUT_DIR/lut_name
    if not p.is_file(): raise FileNotFoundError(f"Creative LUT missing: {p}")
    # Escape Windows drive colon for FFmpeg's filter option parser.
    escaped=str(p.resolve()).replace("\\","/").replace(":","\\:")
    return f"lut3d=file='{escaped}':interp=tetrahedral,"

def output_filter(meta,src,target,preset,focal_x,stabilize,lut):
    w,h,rot=effective_dimensions(meta,src)
    fps=int(round(meta["fps_value"]))
    fps=max(24,min(60,fps))
    lutf=lut_path_filter(lut)
    quality=base_quality(meta,preset,stabilize)
    # setparams writes Rec.709 frame properties into the encoder's H.264 VUI;
    # output flags alone were insufficient in the installed FFmpeg 9 build.
    rec709="setparams=color_primaries=bt709:color_trc=bt709:colorspace=bt709"
    hdr_transfer=str(meta.get("color_transfer") or "").lower()
    is_hdr=hdr_transfer in ("arib-std-b67","smpte2084")
    tone_map=("zscale=t=linear:npl=100,tonemap=tonemap=hable:desat=0,"
              "zscale=p=bt709:t=bt709:m=bt709,") if is_hdr else ""
    # HLG/PQ sources must be tone-mapped, not merely relabelled as Rec.709.
    # A correction override also removes the bogus display rotation from the result.
    badrot=src.name.lower()=="img_e3069.mov"
    is_portrait=h>w
    if target=="match":
        target="portrait" if is_portrait else "landscape"
    if target=="portrait":
        if not is_portrait:
            # Track the strongest detected face position across three temporal samples.
            crop=(f"crop=w='trunc(ih*9/16/2)*2':h=ih:"
                  f"x='max(0,min(iw-ow,iw*{focal_x:.5f}-ow/2))':y=0,"
                  "scale=1080:1920:flags=lanczos")
        else:
            crop="scale=1080:1920:force_original_aspect_ratio=increase:flags=lanczos,crop=1080:1920"
        vf=f"{tone_map}{crop},{quality},{rec709},fps={fps},setsar=1,format=yuv420p"
        return "vf",vf,fps,badrot
    # Landscape: retain vertical imagery whole, with a blurred darkened duplicate as the background.
    if is_portrait:
        fc=(f"[0:v]{tone_map}split[bg0][fg0];"
            f"[bg0]scale=1920:1080:force_original_aspect_ratio=increase:flags=lanczos,"
            f"crop=1920:1080,gblur=sigma=32,eq=brightness=-0.23[bg];"
            f"[fg0]scale=1920:1080:force_original_aspect_ratio=decrease:flags=lanczos[fg];"
            f"[bg][fg]overlay=(W-w)/2:(H-h)/2,{lutf}{quality},{rec709},fps={fps},setsar=1,format=yuv420p[v]")
        # LUT/grade apply after composite; keep background and foreground aligned.
        return "filter_complex",fc,fps,badrot
    vf=f"{tone_map}scale=1920:1080:force_original_aspect_ratio=increase:flags=lanczos,crop=1920:1080,{lutf}{quality},{rec709},fps={fps},setsar=1,format=yuv420p"
    return "vf",vf,fps,badrot

def encode(src,dest,target,preset,stabilize,lut):
    meta=probe(src)
    if meta["width"]<2 or meta["height"]<2 or meta["duration_s"]<=0: raise ValueError("Invalid or empty video stream")
    ew,eh,rot=effective_dimensions(meta,src)
    focal,focus_method=detect_focal_x(src,meta,ew,eh,rot) if target=="portrait" and ew>eh else (0.5,"not_needed")
    kind,graph,fps,badrot=output_filter(meta,src,target,preset,focal,stabilize,lut)
    dest.parent.mkdir(parents=True,exist_ok=True)
    cmd=[FF,"-y","-hide_banner","-loglevel","error"]
    if badrot: cmd += ["-noautorotate","-display_rotation:v:0","0"]
    cmd += ["-i",src]
    if kind=="vf":
        cmd += ["-vf",graph]
        cmd += ["-map","0:v:0"]
    else:
        cmd += ["-filter_complex",graph,"-map","[v]"]
    if meta["has_audio"]:
        cmd += ["-map","0:a?","-af","loudnorm=I=-16:TP=-1.5:LRA=11","-c:a","aac","-b:a","256k","-ar","48000"]
    else: cmd += ["-an"]
    cmd += ["-c:v","libx264","-preset","medium","-crf","17","-pix_fmt","yuv420p",
            "-r",str(fps),"-fps_mode","cfr","-map_metadata","-1",
            "-color_primaries","bt709","-color_trc","bt709","-colorspace","bt709",
            "-movflags","+faststart",dest]
    run(cmd,5400)
    info=probe(dest)
    run([FF,"-hide_banner","-v","error","-i",dest,"-f","null","-"],1800)
    wanted=(1080,1920) if target=="portrait" else (1920,1080)
    if (info["width"],info["height"])!=wanted: raise RuntimeError(f"Wrong output resolution: {info}")
    if not info["has_audio"] and meta["has_audio"]: raise RuntimeError("Audio stream was lost")
    if info["color_primaries"]!="bt709" or info["color_transfer"]!="bt709" or info["color_space"]!="bt709":
        raise RuntimeError(f"BT.709 output metadata missing: {info}")
    return {"source":str(src),"output":str(dest),"source_metadata":meta,"output_metadata":info,
        "target":target,"preset":preset,"focal_x":focal,"focal_method":focus_method,
        "stabilization":stabilize,"lut":lut,"bytes":dest.stat().st_size,
        "sha256":sha256(dest),"full_decode_pass":True}

def main():
    ap=argparse.ArgumentParser(description="Source-safe FRAME Studio quality enhancement and smart aspect reframe")
    ap.add_argument("--source",required=True,help="A video file or folder under C:\\davinci ai")
    ap.add_argument("--output",default=str(OUT_DEFAULT))
    ap.add_argument("--targets",choices=["both","landscape","portrait","match"],default="both")
    ap.add_argument("--preset",choices=["natural","cinematic","adventure","warm","social","monochrome"],default="cinematic")
    ap.add_argument("--lut",default="",help="Optional LUT filename from Morning\\05_VFX_and_Generative\\Creative_LUTs")
    ap.add_argument("--stabilize",action="store_true")
    ap.add_argument("--limit",type=int,default=0)
    args=ap.parse_args()
    src=Path(args.source).resolve(); out=Path(args.output).resolve()
    try: src.relative_to(ROOT)
    except ValueError: raise ValueError("Source must be inside C:\\davinci ai")
    try: out.relative_to(ROOT)
    except ValueError: raise ValueError("Output must be inside C:\\davinci ai")
    if src.is_file():
        if src.suffix.lower() not in VIDEO_EXTS: raise ValueError("Unsupported source video extension")
        files=[src]
    elif src.is_dir():
        workspace=ROOT/"_VideoProductionStudio"
        files=sorted(p for p in src.rglob("*") if p.is_file() and p.suffix.lower() in VIDEO_EXTS
                     and out not in p.parents and not (src==ROOT and workspace in p.parents))
    else: raise FileNotFoundError(src)
    if args.limit>0: files=files[:args.limit]
    if not files: raise FileNotFoundError("No supported video files found")
    masters=out/"Masters"; masters.mkdir(parents=True,exist_ok=True)
    reports=[]; started=datetime.now().astimezone().isoformat(timespec="seconds")
    log=out/"quality_pipeline.log";log.parent.mkdir(parents=True,exist_ok=True)
    def write_log(s):
        with log.open("a",encoding="utf-8") as f: f.write(datetime.now().astimezone().isoformat(timespec="seconds")+" "+s+"\n")
        print(s,flush=True)
    write_log(f"START source={src} targets={args.targets} preset={args.preset} files={len(files)}")
    for i,p in enumerate(files,1):
        try:
            m=probe(p); w,h,_=effective_dimensions(m,p)
            targets=["landscape","portrait"] if args.targets=="both" else [args.targets]
            for target in targets:
                if target=="match": target="portrait" if h>w else "landscape"
                name=f"{p.stem}__{target.upper()}__{args.preset}.mp4"
                dest=masters/name
                # Versioned destination avoids accidental replacement.
                if dest.exists():
                    stamp=datetime.now().strftime("%Y%m%d_%H%M%S")
                    dest=masters/f"{p.stem}__{target.upper()}__{args.preset}_{stamp}.mp4"
                row=encode(p,dest,target,args.preset,args.stabilize,args.lut)
                reports.append(row);write_log(f"PASS {i}/{len(files)} {p.name} -> {dest.name} {row['output_metadata']['width']}x{row['output_metadata']['height']}")
        except Exception as e:
            reports.append({"source":str(p),"status":"FAILED","error":str(e)})
            write_log(f"FAIL {i}/{len(files)} {p.name}: {e}")
    report={"created_at":started,"source_root":str(src),"output_root":str(out),
            "original_media_modified":False,
            "method":"Conservative FFmpeg denoise, colour treatment, optional deshake, face-guided crop for landscape-to-portrait, blurred background fill for portrait-to-landscape.",
            "limits":["Enhancement cannot recover detail lost to motion blur, missed focus or clipping.",
                      "YuNet face detection is a framing hint only (Haar fallback); non-face scenes use a centred crop.",
                      "No generative AI detail reconstruction was used; no subjects or objects are invented.",
                      "Human playback review is still required."],
            "results":reports}
    report_path=out/"Quality_Reframe_Report.json"
    report_path.write_text(json.dumps(report,indent=2,ensure_ascii=False),encoding="utf-8")
    write_log(f"COMPLETE successes={sum(1 for x in reports if x.get('full_decode_pass'))} failures={sum(1 for x in reports if x.get('status')=='FAILED')} report={report_path}")
    successes=sum(1 for x in reports if x.get("full_decode_pass"))
    failures=sum(1 for x in reports if x.get("status")=="FAILED")
    print(json.dumps({"report":str(report_path),"successes":successes,
                      "failures":failures,"outputs":[x.get("output") for x in reports if x.get("full_decode_pass")]},indent=2),flush=True)
    # A completed batch with failed outputs is not a successful process exit.
    if failures:
        raise SystemExit(2)

if __name__=="__main__":
    try: main()
    except Exception:
        traceback.print_exc();sys.exit(1)
