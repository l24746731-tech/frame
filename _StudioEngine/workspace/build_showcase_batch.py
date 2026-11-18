from __future__ import annotations
import json, subprocess, hashlib, shutil, zipfile, traceback, time
from pathlib import Path
from datetime import datetime
from PIL import Image, ImageOps, ImageEnhance, ImageFilter, ImageDraw, ImageFont

ROOT=Path(r"C:\davinci ai")
WORK=ROOT/"_VideoProductionStudio"
MOR=WORK/"Morning"
ENGINE=WORK/"_StudioEngine"
OUT=MOR/"14_Studio_Showcase"
VID=OUT/"Videos"; PHO=OUT/"Photos"; TMP=OUT/"_build"
FRAMES=OUT/"AI_Scene_Analysis"/"keyframes"
for p in (VID,PHO,TMP,FRAMES): p.mkdir(parents=True,exist_ok=True)
FF=Path(r"C:\Users\AMITH REDDY YANALA\AppData\Local\Microsoft\WinGet\Links\ffmpeg.exe")
FP=Path(r"C:\Users\AMITH REDDY YANALA\AppData\Local\Microsoft\WinGet\Links\ffprobe.exe")
PLAN=MOR/"10_Cinematic_Studio_V3"/"01_Edit_Decisions"/"V3_edit_decisions.json"
AUDIO=WORK/"02_Audio"
UPSCALE=ENGINE/"tools"/"RealESRGAN"/"realesrgan-ncnn-vulkan.exe"
PY=ENGINE/"studio_venv"/"Scripts"/"python.exe"
VISION=ENGINE/"pipeline"/"vision_analyze.py"
LOG=OUT/"production_log.txt"
logrows=[]

def log(s):
    line=datetime.now().astimezone().isoformat(timespec="seconds")+" "+str(s)
    print(line,flush=True); logrows.append(line)
    LOG.write_text("\n".join(logrows)+"\n",encoding="utf-8")

def run(cmd,timeout=1800):
    p=subprocess.run([str(x) for x in cmd],capture_output=True,text=True,encoding="utf-8",errors="replace",timeout=timeout)
    if p.returncode: raise RuntimeError("Exit "+str(p.returncode)+": "+p.stderr[-2200:])
    return p

def probe(p):
    d=json.loads(run([FP,"-v","error","-show_streams","-show_format","-of","json",p],90).stdout)
    v=next((x for x in d.get("streams",[]) if x.get("codec_type")=="video"),{})
    a=next((x for x in d.get("streams",[]) if x.get("codec_type")=="audio"),{})
    return {"duration_s":float(d.get("format",{}).get("duration",0) or 0),"width":v.get("width"),
      "height":v.get("height"),"fps":v.get("avg_frame_rate"),"video_codec":v.get("codec_name"),
      "audio_codec":a.get("codec_name"),"has_audio":bool(a),"color_primaries":v.get("color_primaries"),
      "color_transfer":v.get("color_transfer"),"color_space":v.get("color_space")}

def digest(p):
    h=hashlib.sha256()
    with open(p,"rb") as f:
        for b in iter(lambda:f.read(4*1024*1024),b""): h.update(b)
    return h.hexdigest()

def getfont(size,bold=False):
    names=[r"C:\Windows\Fonts\arialbd.ttf" if bold else r"C:\Windows\Fonts\arial.ttf",
           r"C:\Windows\Fonts\segoeuib.ttf" if bold else r"C:\Windows\Fonts\segoeui.ttf"]
    for n in names:
        try: return ImageFont.truetype(n,size)
        except Exception: pass
    return ImageFont.load_default()

def loadphoto(p):
    try:
        import pillow_heif
        pillow_heif.register_heif_opener()
    except Exception: pass
    with Image.open(p) as im: return ImageOps.exif_transpose(im).convert("RGB").copy()

def grade_photo(im,look):
    im=ImageOps.autocontrast(im,cutoff=(0.25,0.25))
    if look=="monochrome":
        g=ImageOps.grayscale(im); im=ImageOps.colorize(g,"#10151b","#e7e0d2").convert("RGB")
        im=ImageEnhance.Contrast(im).enhance(1.13)
    elif look=="vintage":
        g=ImageOps.grayscale(im); sep=ImageOps.colorize(g,"#211a15","#e9d9b9").convert("RGB")
        im=Image.blend(im,sep,0.42); im=ImageEnhance.Color(im).enhance(0.82); im=ImageEnhance.Contrast(im).enhance(0.97)
    else:
        cfg={"cinematic":(1.09,0.98),"adventure":(1.13,1.18),"luxury":(1.06,1.05),
             "social":(1.12,1.22),"dreamy":(1.03,0.91)}
        c,s=cfg.get(look,(1.08,1.0)); im=ImageEnhance.Contrast(im).enhance(c); im=ImageEnhance.Color(im).enhance(s)
        import numpy as np
        a=np.asarray(im).astype("float32"); h,w=a.shape[:2]
        yy,xx=np.mgrid[0:h,0:w]; r=np.sqrt(((xx-w/2)/(w/2))**2+((yy-h/2)/(h/2))**2)
        a*=np.clip(1-0.13*np.maximum(0,r-0.25),0.83,1)[...,None]
        if look in ("cinematic","adventure"):
            a[:,:,0]+=2.0; a[:,:,2]+=2.0 if look=="cinematic" else -1.0
        if look=="luxury": a[:,:,0]+=3; a[:,:,2]-=2
        if look=="dreamy": a=a*0.97+7
        im=Image.fromarray(a.clip(0,255).astype("uint8"))
    return im.filter(ImageFilter.UnsharpMask(radius=1.4,percent=110,threshold=3))

def card(path,w,h,title,subtitle,footer,bg=None):
    if bg and Path(bg).exists():
        im=ImageOps.fit(loadphoto(bg),(w,h),method=Image.Resampling.LANCZOS).filter(ImageFilter.GaussianBlur(max(8,int(min(w,h)*0.02))))
        im=ImageEnhance.Brightness(im).enhance(0.31)
    else: im=Image.new("RGB",(w,h),"#111923")
    im=im.convert("RGBA")
    shade=Image.new("RGBA",(w,h),(5,10,17,70)); im=Image.alpha_composite(im,shade)
    d=ImageDraw.Draw(im); x=int(w*.085); y=int(h*.39)
    d.rounded_rectangle((x,y,x+int(w*.105),y+5),radius=3,fill=(210,174,112,255))
    d.text((x,y+int(h*.04)),title,font=getfont(int(w*.056),True),fill=(250,248,243,255),stroke_width=1,stroke_fill=(0,0,0,120))
    d.text((x,y+int(h*.13)),subtitle,font=getfont(int(w*.021)),fill=(235,231,222,245))
    d.text((x,int(h*.91)),footer.upper(),font=getfont(max(16,int(w*.012))),fill=(220,210,193,235))
    im.convert("RGB").save(path,quality=95)

def still_video(img,dest,w,h,fps,duration):
    vf="scale="+str(w)+":"+str(h)+":force_original_aspect_ratio=increase,crop="+str(w)+":"+str(h)+",zoompan=z='min(zoom+0.00045,1.04)':d=1:x='iw/2-(iw/zoom/2)':y='ih/2-(ih/zoom/2)':s="+str(w)+"x"+str(h)+":fps="+str(fps)+",format=yuv420p"
    run([FF,"-y","-hide_banner","-loglevel","error","-loop","1","-framerate",fps,"-i",img,
         "-t",duration,"-vf",vf,"-an","-c:v","libx264","-preset","veryfast","-crf","18",
         "-pix_fmt","yuv420p","-r",fps,dest],600)

def make_segment(seg,dest,w,h,fps,look):
    src=Path(seg["file"])
    if not src.is_absolute(): src=ROOT/src
    if not src.is_file(): return None
    dur=max(1.8,min(float(seg.get("duration",4)),4.8))
    kind=seg.get("kind","video")
    if kind=="photo":
        jpg=TMP/(dest.stem+"_source.jpg")
        im=loadphoto(src); im.save(jpg,quality=96)
        still_video(jpg,dest,str(w),str(h),str(fps),f"{dur:.3f}")
        # Apply style to already motion-rendered still.
        vf=filters[look]+",format=yuv420p"
        styled=TMP/(dest.stem+"_graded.mp4")
        run([FF,"-y","-hide_banner","-loglevel","error","-i",dest,"-vf",vf,"-an",
             "-c:v","libx264","-preset","veryfast","-crf","18","-pix_fmt","yuv420p","-r",fps,styled],600)
        shutil.move(styled,dest)
    else:
        meta=probe(src); start=max(0.0,float(seg.get("start",0)))
        if start>meta["duration_s"]-0.9: start=max(0,meta["duration_s"]-dur-0.1)
        dur=min(dur,max(0.8,meta["duration_s"]-start-0.05))
        vf=filters[look]+",scale="+str(w)+":"+str(h)+":force_original_aspect_ratio=increase,crop="+str(w)+":"+str(h)+",fps="+str(fps)+",setsar=1,format=yuv420p"
        if str(meta.get("color_transfer","")).lower() in ("arib-std-b67","smpte2084"):
            vf="zscale=t=linear:npl=100,tonemap=tonemap=hable:desat=0,zscale=p=bt709:t=bt709:m=bt709,"+vf
        speed=float(seg.get("speed",1))
        if speed!=1: vf="setpts=(PTS-STARTPTS)/"+str(speed)+","+vf
        run([FF,"-y","-hide_banner","-loglevel","error","-ss",f"{start:.3f}","-i",src,
             "-t",f"{dur*max(speed,0.5):.3f}","-vf",vf,"-an","-c:v","libx264","-preset","veryfast",
             "-crf","18","-pix_fmt","yuv420p","-r",fps,"-fps_mode","cfr","-t",f"{dur:.3f}",dest],900)
    return {"path":str(dest),"duration":dur,"source":str(src),"kind":kind}

filters={
 "cinematic":"eq=contrast=1.08:brightness=-0.012:saturation=0.96:gamma=1.02,vignette=PI/5,unsharp=5:5:0.3",
 "adventure":"eq=contrast=1.12:brightness=-0.005:saturation=1.17:gamma=1.01,colorbalance=rs=0.02:bs=-0.02,vignette=PI/5",
 "luxury":"eq=contrast=1.06:brightness=0.008:saturation=1.04:gamma=1.02,colorbalance=rs=0.03:bs=-0.02,vignette=PI/6",
 "social":"eq=contrast=1.12:brightness=0.004:saturation=1.2:gamma=1.01,unsharp=5:5:0.35",
 "monochrome":"hue=s=0,eq=contrast=1.16:brightness=-0.015:gamma=1.03,vignette=PI/4",
 "vintage":"colorbalance=rs=0.05:gs=0.015:bs=-0.05,eq=contrast=0.97:saturation=0.82:brightness=0.015,vignette=PI/5"
}

def render_video(name,title,sub,footer,segments,look,music,w,h,fps,bg):
    folder=TMP/name; folder.mkdir(parents=True,exist_ok=True)
    ti=folder/"intro.jpg"; eo=folder/"outro.jpg"; intro=folder/"intro.mp4"; outro=folder/"outro.mp4"
    card(ti,w,h,title,sub,"FRAME STUDIO  /  CINEMATIC SHOWCASE",bg)
    card(eo,w,h,"FRAME STUDIO",footer,"ORIGINAL CAMERA MEDIA  /  LOCALLY RENDERED",bg)
    still_video(str(ti),str(intro),str(w),str(h),str(fps),"2.5")
    still_video(str(eo),str(outro),str(w),str(h),str(fps),"2.1")
    built=[]
    for i,s in enumerate(segments,1):
        dst=folder/("shot_"+str(i).zfill(2)+".mp4")
        try:
            x=make_segment(s,dst,w,h,fps,look)
            if x: built.append(x); log(name+" shot "+str(i)+" "+Path(x["source"]).name)
        except Exception as e: log(name+" skip "+str(s.get("file"))+" "+str(e)[:260])
    if len(built)<4: raise RuntimeError(name+" only "+str(len(built))+" original clips rendered")
    clips=[{"path":str(intro),"duration":2.5}]+[{"path":x["path"],"duration":x["duration"]} for x in built]+[{"path":str(outro),"duration":2.1}]
    musicfile=AUDIO/(music+".mp3")
    if not musicfile.exists(): raise FileNotFoundError(str(musicfile))
    inputs=[]
    for c in clips: inputs += ["-i",c["path"]]
    inputs += ["-i",str(musicfile)]
    fc=[]
    for i in range(len(clips)): fc.append("["+str(i)+":v]settb=AVTB,setpts=PTS-STARTPTS[v"+str(i)+"]")
    prev="v0"; elapsed=clips[0]["duration"]; fade=.38
    for i in range(1,len(clips)):
        off=max(0,elapsed-fade); outlabel="xf"+str(i)
        fc.append("["+prev+"][v"+str(i)+"]xfade=transition=fade:duration="+str(fade)+":offset="+f"{off:.4f}"+"["+outlabel+"]")
        elapsed+=clips[i]["duration"]-fade; prev=outlabel
    total=elapsed; ai=len(clips)
    fc.append("["+str(ai)+":a]atrim=duration="+f"{total:.3f}"+",asetpts=PTS-STARTPTS,volume=0.64,afade=t=in:st=0:d=1.2,afade=t=out:st="+f"{max(0,total-2.1):.3f}"+":d=2[aout]")
    out=VID/(name+".mp4")
    run([FF,"-y","-hide_banner","-loglevel","error",*inputs,"-filter_complex",";".join(fc),
         "-map","["+prev+"]","-map","[aout]","-t",f"{total:.3f}","-c:v","libx264","-preset","medium",
         "-crf","17","-pix_fmt","yuv420p","-r",str(fps),"-fps_mode","cfr","-c:a","aac","-b:a","192k",
         "-ar","48000","-movflags","+faststart","-color_primaries","bt709","-color_trc","bt709",
         "-colorspace","bt709",out],2400)
    meta=probe(out); dec=run([FF,"-hide_banner","-v","error","-i",out,"-f","null","-"],1200)
    if dec.returncode or not meta["has_audio"] or meta["video_codec"]!="h264": raise RuntimeError("Output QC failed "+name)
    return {"file":str(out),"bytes":out.stat().st_size,"sha256":digest(out),"metadata":meta,
            "full_decode_pass":True,"style":look,"music":str(musicfile),
            "sources":[{"file":x["source"],"duration_s":x["duration"],"kind":x["kind"]} for x in built]}

def main():
    if not FF.exists() or not FP.exists(): raise FileNotFoundError("FFmpeg tools missing")
    plans=json.loads(PLAN.read_text(encoding="utf-8"))
    def resolved(s):
        p=Path(s["file"]); return p if p.is_absolute() else ROOT/p
    # Generate six distinct photo treatments from original HEIC/JPEG source files.
    photos=[]
    for p in plans:
        for s in p["segments"]:
            if s.get("kind")=="photo":
                src=resolved(s)
                if src.is_file() and src not in photos: photos.append(src)
    styles=["cinematic","adventure","luxury","monochrome","vintage","social"]
    photo_rows=[]
    for i,(src,look) in enumerate(zip(photos[:6],styles),1):
        try:
            im=grade_photo(loadphoto(src),look)
            dest=PHO/("STILL_"+str(i).zfill(2)+"_"+look.upper()+"_"+src.stem+".jpg")
            im.save(dest,quality=96,subsampling=0,optimize=True)
            row={"source":str(src),"file":str(dest),"width":im.width,"height":im.height,
                 "style":look,"bytes":dest.stat().st_size,"sha256":digest(dest)}
            if UPSCALE.exists() and i<=4:
                up=PHO/(dest.stem+"_2x.png")
                try:
                    run([UPSCALE,"-i",dest,"-o",up,"-n","realesrgan-x4plus","-s","2","-t","512","-g","1"],1200)
                    with Image.open(up) as u: row["upscale_2x"]={"file":str(up),"width":u.width,"height":u.height,"bytes":up.stat().st_size}
                    log("UPSCALE PASS "+up.name)
                except Exception as e: row["upscale_2x"]={"status":"not completed","reason":str(e)[:250]}
            photo_rows.append(row); log("PHOTO PASS "+dest.name)
        except Exception as e: log("PHOTO ERROR "+src.name+" "+str(e)[:300])
    if photo_rows:
        tiles=[]
        for row in photo_rows:
            im=loadphoto(Path(row["file"])); im=ImageOps.fit(im,(480,300))
            tiles.append((im,row["style"].upper()+"   "+Path(row["source"]).name))
        sheet=Image.new("RGB",(960,((len(tiles)+1)//2)*340),"#101720"); draw=ImageDraw.Draw(sheet)
        for i,(im,label) in enumerate(tiles):
            x=(i%2)*480; y=(i//2)*340
            sheet.paste(im,(x,y)); draw.text((x+10,y+308),label,font=getfont(17,True),fill="#f5f1e8")
        sheet.save(PHO/"PHOTO_SHOWCASE_CONTACT_SHEET.jpg",quality=93)
    # Construct distinct edits from the curated source edit plans. Use original camera files only.
    def pick(plan,kinds,maxn):
        out=[]
        for s in plan["segments"]:
            if s.get("kind") not in kinds: continue
            p=resolved(s)
            if not p.is_file() or "_VideoProductionStudio" in str(p): continue
            item=dict(s); item["file"]=str(p); out.append(item)
            if len(out)>=maxn: break
        return out
    bg=str(photos[0]) if photos else None
    specs=[
      ("01_CINEMATIC_TRAVEL_16x9","BETWEEN CLOUDS","A CINEMATIC JOURNEY THROUGH THE NORTH EAST","THE JOURNEY STAYS WITH YOU",
       pick(plans[0],{"video","photo"},10),"cinematic","Vastness",1920,1080,24),
      ("02_ADVENTURE_FILM_16x9","MONSOON MILES","ROADS / RAIN / MOUNTAIN AIR","TAKE THE LONG WAY",
       pick(plans[1],{"video"},9),"adventure","Epical_Drums_01",1920,1080,24),
      ("03_QUIET_LUXURY_16x9","THE QUIETER SIDE","LIGHT / SPACE / STILLNESS","TRAVEL AT YOUR OWN PACE",
       pick(plans[0],{"photo"},8),"luxury","Serene_View",1920,1080,24),
      ("04_TRAVEL_SOCIAL_SHORT_9x16","MEGHALAYA IN MOTION","A LITTLE NORTH EAST MAGIC","FOLLOW THE CLOUDS",
       pick(plans[2],{"video","photo"},9),"social","The_Duel",1080,1920,30),
      ("05_MONOCHROME_MEMORY_SHORT_9x16","MEMORIES IN MONOCHROME","A JOURNEY IN LIGHT AND SHADOW","SOME DAYS STAY FOREVER",
       pick(plans[3],{"video","photo"},8),"monochrome","Tears_of_Joy",1080,1920,30)
    ]
    videos=[]
    for name,title,sub,footer,segs,look,music,w,h,fps in specs:
        log("RENDER START "+name+" segments="+str(len(segs)))
        row=render_video(name,title,sub,footer,segs,look,music,w,h,fps,bg)
        videos.append(row); log("RENDER PASS "+name+" "+str(round(row["metadata"]["duration_s"],2))+" sec")
    # Small local vision pilot: classify four representative original source frames, then save the JSON evidence.
    vscene=[]
    for i,s in enumerate([x for x in pick(plans[0],{"video"},4)],1):
        src=Path(s["file"]); meta=probe(src); t=min(meta["duration_s"]-0.2,max(0,float(s.get("start",0))+1.6))
        frame=FRAMES/("source_scene_"+str(i).zfill(2)+".jpg")
        try:
            run([FF,"-y","-hide_banner","-loglevel","error","-ss",str(t),"-i",src,"-frames:v","1",
                 "-vf","scale=768:432:force_original_aspect_ratio=decrease","-q:v","3",frame],120)
            vscene.append({"scene_id":"showcase_"+str(i),"source":str(src),"start_s":t,
                           "end_s":t+3,"keyframe":str(frame),"vision_status":"not_analyzed"})
        except Exception as e: log("VISION FRAME FAILED "+str(e)[:250])
    analysis=OUT/"AI_Scene_Analysis"/"showcase_vision_pilot.json"
    analysis.parent.mkdir(parents=True,exist_ok=True)
    analysis.write_text(json.dumps({"scenes":vscene,"scope":"Four representative source frames only; pilot, not full library annotation."},indent=2),encoding="utf-8")
    vision={"attempted":len(vscene),"completed":0,"path":str(analysis)}
    if vscene and PY.exists() and VISION.exists():
        try:
            p=subprocess.run([str(PY),str(VISION),"--analysis",str(analysis),"--model","qwen3.5:4b","--max-scenes",str(len(vscene))],
               capture_output=True,text=True,encoding="utf-8",errors="replace",timeout=1200)
            if p.stdout: log("VISION "+p.stdout[-1800:])
            if p.stderr: log("VISION STDERR "+p.stderr[-800:])
            data=json.loads(analysis.read_text(encoding="utf-8"))
            vision["completed"]=sum(x.get("vision_status")=="complete" for x in data["scenes"])
        except Exception as e: vision["error"]=str(e)[:400]; log("VISION PILOT INCOMPLETE "+str(e)[:350])
    # Final video checksums, metadata and decode results.
    qc=[]
    for v in videos:
        p=Path(v["file"]); meta=probe(p)
        dec=run([FF,"-hide_banner","-v","error","-i",p,"-f","null","-"],1200)
        qc.append({"file":str(p),"metadata":meta,"full_decode_pass":dec.returncode==0,
                   "bytes":p.stat().st_size,"sha256":digest(p)})
    report={"created_at":datetime.now().astimezone().isoformat(timespec="seconds"),"workspace":str(OUT),
      "source_originals_policy":"Original footage/photos are read-only; new outputs are saved in a separate showcase folder.",
      "videos":videos,"photos":photo_rows,"vision_analysis":vision,
      "technical_qc":{"video_count":len(qc),"all_full_decodes_pass":all(x["full_decode_pass"] for x in qc),
        "all_have_audio":all(x["metadata"]["has_audio"] for x in qc),"files":qc},
      "limitations":["These showcases use curated segments from original sources with automated grading, titles, transitions, music and rendering. They are not proof of fully autonomous story selection across the entire library.",
       "Four-frame local vision is only a pilot, not complete semantic annotation.",
       "Wan 2.2 and SDXL render pipelines and live Resolve MCP/CoWork registration are not claimed as finished.",
       "Human uninterrupted playback and colour/sound review remains recommended.",
       "Check local soundtrack rights and attribution notes before commercial publishing."]}
    (OUT/"Studio_Showcase_Report.json").write_text(json.dumps(report,indent=2,ensure_ascii=False),encoding="utf-8")
    readme=["FRAME STUDIO SHOWCASE DELIVERABLES","",
      "Created from original camera media under C:\\davinci ai.",
      "Saved separately under Morning\\14_Studio_Showcase; existing source files and earlier edits were not overwritten.","",
      "VIDEOS"]
    for v in videos:
        m=v["metadata"]; readme.append(Path(v["file"]).name+" | "+str(m["width"])+"x"+str(m["height"])+" | "+str(round(m["duration_s"],1))+" s | "+v["style"])
    readme += ["","PHOTOS"]
    for p in photo_rows: readme.append(Path(p["file"]).name+" | "+str(p["width"])+"x"+str(p["height"])+" | "+p["style"])
    readme += ["","VISION PILOT: "+str(vision.get("completed",0))+"/"+str(vision.get("attempted",0))+" source keyframes annotated.",
      "QC: All final videos are checked with FFprobe and a complete FFmpeg decode.",
      "Limitations and publishing rights are documented in Studio_Showcase_Report.json."]
    (OUT/"README_SHOWCASE.txt").write_text("\n".join(readme),encoding="utf-8")
    package=OUT/"FRAME_Studio_Showcase_Deliverables.zip"
    with zipfile.ZipFile(package,"w",zipfile.ZIP_DEFLATED,compresslevel=3,allowZip64=True) as z:
        for folder in (VID,PHO,OUT/"AI_Scene_Analysis"):
            if folder.exists():
                for f in folder.rglob("*"):
                    if f.is_file() and "_build" not in f.parts: z.write(f,f.relative_to(OUT))
        for f in (OUT/"Studio_Showcase_Report.json",OUT/"README_SHOWCASE.txt",LOG):
            if f.exists(): z.write(f,f.relative_to(OUT))
    with zipfile.ZipFile(package) as z: bad=z.testzip(); count=len(z.infolist())
    report["package"]={"file":str(package),"bytes":package.stat().st_size,"sha256":digest(package),
                       "entries":count,"crc_test":"PASS" if bad is None else "FAIL","bad_entry":bad}
    (OUT/"Studio_Showcase_Report.json").write_text(json.dumps(report,indent=2,ensure_ascii=False),encoding="utf-8")
    log("SHOWCASE COMPLETE videos="+str(len(videos))+" photos="+str(len(photo_rows))+" zip_crc="+str(report["package"]["crc_test"]))
    print(json.dumps({"report":str(OUT/"Studio_Showcase_Report.json"),"package":report["package"],
      "videos":[{"name":Path(v["file"]).name,"seconds":round(v["metadata"]["duration_s"],1),"resolution":[v["metadata"]["width"],v["metadata"]["height"]],"decode":v["full_decode_pass"]} for v in videos],
      "photos":[{"name":Path(p["file"]).name,"resolution":[p["width"],p["height"]],"upscaled":bool(p.get("upscale_2x"))} for p in photo_rows],
      "vision":vision},indent=2),flush=True)

if __name__=="__main__":
    try: main()
    except Exception:
        log("FATAL "+traceback.format_exc())
        raise
