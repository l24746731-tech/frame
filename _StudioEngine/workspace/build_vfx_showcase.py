from __future__ import annotations
import json, subprocess, shutil, zipfile, hashlib, traceback, os
from pathlib import Path
from datetime import datetime
from PIL import Image, ImageDraw, ImageFont, ImageOps, ImageFilter, ImageEnhance

ROOT=Path(r"C:\davinci ai")
WORK=ROOT/"_VideoProductionStudio"
MOR=WORK/"Morning"
ENGINE=WORK/"_StudioEngine"
BASE=MOR/"10_Cinematic_Studio_V3"
PLAN=BASE/"01_Edit_Decisions"/"V3_edit_decisions.json"
TITLE=BASE/"02_VFX_Assets"/"Blender_Title_Sequences"
LUTSRC=MOR/"05_VFX_and_Generative"/"Creative_LUTs"
AUDIO=WORK/"02_Audio"
FF=Path(r"C:\Users\AMITH REDDY YANALA\AppData\Local\Microsoft\WinGet\Links\ffmpeg.exe")
FP=Path(r"C:\Users\AMITH REDDY YANALA\AppData\Local\Microsoft\WinGet\Links\ffprobe.exe")
OUT=MOR/"15_VFX_Showcase"
VID=OUT/"Videos"; TEMP=OUT/"_render_work"; LUTS=OUT/"LUTs"
for p in (VID,TEMP,LUTS): p.mkdir(parents=True,exist_ok=True)
LOG=OUT/"vfx_production_log.txt"
lines=[]
def log(s):
    row=datetime.now().astimezone().isoformat(timespec="seconds")+" "+str(s)
    print(row,flush=True); lines.append(row); LOG.write_text("\n".join(lines)+"\n",encoding="utf-8")
def run(cmd,timeout=1800):
    p=subprocess.run([str(x) for x in cmd],capture_output=True,text=True,encoding="utf-8",errors="replace",timeout=timeout,cwd=OUT)
    if p.returncode: raise RuntimeError("ffmpeg/tool exit "+str(p.returncode)+": "+p.stderr[-2200:])
    return p
def digest(p):
    h=hashlib.sha256()
    with open(p,"rb") as f:
        for b in iter(lambda:f.read(4*1024*1024),b""): h.update(b)
    return h.hexdigest()
def probe(p):
    d=json.loads(run([FP,"-v","error","-show_streams","-show_format","-of","json",p],90).stdout)
    v=next((x for x in d.get("streams",[]) if x.get("codec_type")=="video"),{})
    a=next((x for x in d.get("streams",[]) if x.get("codec_type")=="audio"),{})
    rotation=0
    for side in v.get("side_data_list",[]):
        if "rotation" in side:
            rotation=float(side["rotation"])
    return {"duration_s":float(d.get("format",{}).get("duration",0) or 0),
            "width":v.get("width"),"height":v.get("height"),"fps":v.get("avg_frame_rate"),
            "video_codec":v.get("codec_name"),"audio_codec":a.get("codec_name"),
            "has_audio":bool(a),"color_primaries":v.get("color_primaries"),
            "color_transfer":v.get("color_transfer"),"color_space":v.get("color_space"),
            "rotation":rotation}
def font(sz,bold=False):
    for f in ([r"C:\Windows\Fonts\arialbd.ttf",r"C:\Windows\Fonts\segoeuib.ttf"] if bold else [r"C:\Windows\Fonts\arial.ttf",r"C:\Windows\Fonts\segoeui.ttf"]):
        try:return ImageFont.truetype(f,sz)
        except Exception:pass
    return ImageFont.load_default()
def make_card(dest,w,h,title,subtitle,kind):
    im=Image.new("RGB",(w,h))
    px=im.load()
    c1=(7,18,29) if kind!="neon" else (11,7,28)
    c2=(15,58,61) if kind in ("cinematic","adventure") else ((47,15,60) if kind=="neon" else (21,35,48))
    for y in range(h):
        t=y/max(1,h-1)
        col=tuple(int(c1[i]*(1-t)+c2[i]*t) for i in range(3))
        for x in range(w): px[x,y]=col
    d=ImageDraw.Draw(im)
    accent=(91,224,211) if kind!="neon" else (225,82,234)
    x=int(w*.08); y=int(h*.35 if h>1200 else h*.38)
    d.rectangle((x,y,x+int(w*.10),y+6),fill=accent)
    d.text((x,y+int(h*.045)),title,font=font(int(w*.056),True),fill=(249,248,245))
    d.text((x,y+int(h*.13)),subtitle,font=font(int(w*.022)),fill=(210,225,226))
    d.text((x,int(h*.90)), "FRAME STUDIO  /  VFX SHOWCASE",font=font(max(15,int(w*.013)),True),fill=accent)
    # Fine technical lines create a restrained broadcast/film-title language.
    for j in range(5):
        yy=int(h*(.18+j*.045)); d.line((x,yy,w-x,yy),fill=(*accent,70),width=1)
    im.save(dest,quality=95)
def still_to_clip(img,dest,w,h,fps,dur):
    vf=f"scale={w}:{h}:force_original_aspect_ratio=decrease,pad={w}:{h}:(ow-iw)/2:(oh-ih)/2,zoompan=z='min(zoom+0.00035,1.025)':d=1:x='iw/2-(iw/zoom/2)':y='ih/2-(ih/zoom/2)':s={w}x{h}:fps={fps},format=yuv420p"
    run([FF,"-y","-hide_banner","-loglevel","error","-loop","1","-framerate",str(fps),"-i",img,"-t",str(dur),
         "-vf",vf,"-an","-c:v","libx264","-preset","veryfast","-crf","18","-pix_fmt","yuv420p","-r",str(fps),dest],600)

def make_light_leak(dest,w,h,fps,style):
    c1="0xff6b28@0.30" if style!="neon" else "0x1ccaff@0.30"
    c2="0xffd99a@0.17" if style!="neon" else "0xda29ff@0.18"
    vf=(f"drawbox=x='mod(t*840,{w+620})-620':y=0:w=390:h=ih:color={c1}:t=fill,"
        f"drawbox=x='mod(t*530+970,{w+400})-400':y=0:w=160:h=ih:color={c2}:t=fill,"
        "gblur=sigma=72,noise=alls=3:allf=t+u,format=yuv420p")
    run([FF,"-y","-hide_banner","-loglevel","error","-f","lavfi","-i",f"color=c=black:s={w}x{h}:r={fps}:d=5",
         "-vf",vf,"-an","-c:v","libx264","-preset","veryfast","-crf","20","-pix_fmt","yuv420p",dest],600)

def filter_for(profile,w,h,fps,portrait_fill=False):
    lut=profile["lut"]
    base=f"lut3d=file='LUTS/{lut}':interp=tetrahedral,"
    if profile["look"]=="cinematic":
        grade=base+"eq=contrast=1.08:saturation=0.96:brightness=-0.012:gamma=1.02,vignette=PI/5,rgbashift=rh=1:bh=-1,noise=alls=5:allf=t+u"
    elif profile["look"]=="adventure":
        grade=base+"eq=contrast=1.10:saturation=1.13:brightness=-0.004,colorbalance=rs=0.025:bs=-0.025,tmix=frames=3:weights='1 2 1',chromashift=cbh=1:crh=-1,unsharp=5:5:0.35,vignette=PI/6,noise=alls=4:allf=t+u"
    elif profile["look"]=="neon":
        grade=base+"eq=contrast=1.13:saturation=1.28:brightness=-0.015,colorbalance=rs=-0.02:gs=0.025:bs=0.055,chromashift=cbh=2:crh=-2,rgbashift=rh=2:bh=-2,vignette=PI/5,noise=alls=7:allf=t+u"
    else:
        grade=base+"eq=contrast=1.10:saturation=1.20:brightness=0.004,chromashift=cbh=1:crh=-1,unsharp=5:5:0.4,noise=alls=4:allf=t+u"
    if portrait_fill:
        # Portrait footage inside a landscape timeline: retain the complete upright image and
        # use a softened, darkened duplicate as the side-fill instead of cropping it sideways.
        layout=(f"split[bg][fg];[bg]scale={w}:{h}:force_original_aspect_ratio=increase,"
                f"crop={w}:{h},gblur=sigma=34,eq=brightness=-0.24[bg];"
                f"[fg]scale={w}:{h}:force_original_aspect_ratio=decrease[fg];"
                f"[bg][fg]overlay=(W-w)/2:(H-h)/2")
    else:
        layout=f"scale={w}:{h}:force_original_aspect_ratio=increase,crop={w}:{h}"
    return layout+","+grade+f",fps={fps},setsar=1,format=yuv420p"

def prepare_shot(seg,profile,idx,w,h,fps,folder):
    src=Path(seg["file"])
    if not src.is_absolute():src=ROOT/src
    if not src.is_file():raise FileNotFoundError(str(src))
    duration=float(seg.get("duration",4.5)); start=float(seg.get("start",0)); speed=float(seg.get("speed",1.0))
    meta=probe(src)
    duration=max(1.8,min(duration,5.8))
    if start>=meta["duration_s"]-0.8:start=max(0,meta["duration_s"]-duration-0.1)
    duration=min(duration,max(0.8,meta["duration_s"]-start-0.05))
    # This phone file carries a portrait display-matrix flag although its source framing is landscape.
    # Override only this known mis-tagged source; honor rotation metadata on all other camera files.
    ignore_bad_rotation=src.name.lower()=="img_e3069.mov"
    eff_w,eff_h=meta["width"],meta["height"]
    if not ignore_bad_rotation and abs(abs(float(meta.get("rotation",0)))%180-90)<2:
        eff_w,eff_h=eff_h,eff_w
    portrait_source=bool(eff_w and eff_h and eff_h/eff_w>1.15)
    portrait_fill=portrait_source and (w/h)>1.35
    vf=filter_for(profile,w,h,fps,portrait_fill=portrait_fill)
    if str(meta.get("color_transfer","")).lower() in ("arib-std-b67","smpte2084"):
        # Tone-map HDR before the finishing LUT; filter graph remains one output stream.
        vf="zscale=t=linear:npl=100,tonemap=tonemap=hable:desat=0,zscale=p=bt709:t=bt709:m=bt709,"+vf
    if speed!=1.0:
        vf=f"setpts=(PTS-STARTPTS)/{speed:.5f},"+vf
    dest=folder/f"shot_{idx:02d}.mp4"
    input_args=[FF,"-y","-hide_banner","-loglevel","error","-ss",f"{start:.3f}"]
    if ignore_bad_rotation:
        input_args.extend(["-noautorotate","-display_rotation:v:0","0"])
    input_args += ["-i",src,"-t",f"{duration*max(speed,0.5):.3f}","-vf",vf,"-an","-c:v","libx264","-preset","veryfast",
         "-crf","17","-pix_fmt","yuv420p","-r",str(fps),"-fps_mode","cfr","-t",f"{duration:.3f}",
         "-metadata:s:v:0","rotate=0",dest]
    run(input_args,900)
    return {"path":str(dest),"duration":duration,"source":str(src),"start":start}

def title_clip(profile,w,h,fps,folder):
    dest=folder/"title.mp4"
    if profile.get("blender_title"):
        source=TITLE/profile["blender_title"]
        if source.exists():
            vf=f"scale={w}:{h}:force_original_aspect_ratio=decrease,pad={w}:{h}:(ow-iw)/2:(oh-ih)/2,fps={fps},format=yuv420p"
            run([FF,"-y","-hide_banner","-loglevel","error","-i",source,"-t","3.0","-vf",vf,
                 "-an","-c:v","libx264","-preset","veryfast","-crf","18","-pix_fmt","yuv420p","-r",str(fps),dest],600)
            return {"path":str(dest),"duration":3.0,"type":"blender_animated_title","source":str(source)}
    img=folder/"title.jpg";make_card(img,w,h,profile["title"],profile["subtitle"],profile["look"])
    still_to_clip(str(img),str(dest),w,h,fps,"3.0")
    return {"path":str(dest),"duration":3.0,"type":"custom_animated_title_card","source":str(img)}

def end_clip(profile,w,h,fps,folder):
    img=folder/"end.jpg";make_card(img,w,h,"FRAME STUDIO",profile["endline"],profile["look"])
    dest=folder/"end.mp4";still_to_clip(str(img),str(dest),w,h,fps,"2.4")
    return {"path":str(dest),"duration":2.4,"type":"end_card"}

def assemble(profile,plan,w,h,fps,music):
    name=profile["name"]; folder=TEMP/name;folder.mkdir(parents=True,exist_ok=True)
    title=title_clip(profile,w,h,fps,folder)
    shots=[]
    for i,seg in enumerate(plan,1):
        try:
            x=prepare_shot(seg,profile,i,w,h,fps,folder);shots.append(x);log(name+" SHOT "+str(i)+" "+Path(x["source"]).name)
        except Exception as e:log(name+" SKIP "+str(seg.get("file"))+" "+str(e)[:400])
    if len(shots)<5:raise RuntimeError(name+" had fewer than five successfully prepared shots")
    end=end_clip(profile,w,h,fps,folder)
    items=[title]+shots+[end]
    fade=.48 if fps==24 else .34
    trans=profile["transitions"]
    inputs=[]
    for x in items:inputs += ["-i",x["path"]]
    music_path=AUDIO/(music+".mp3")
    if not music_path.exists():raise FileNotFoundError(str(music_path))
    overlay=folder/"light_leak.mp4"
    make_light_leak(overlay,w,h,fps,profile["look"])
    inputs += ["-stream_loop","-1","-i",overlay,"-i",music_path]
    fc=[]
    for i in range(len(items)):fc.append(f"[{i}:v]settb=AVTB,setpts=PTS-STARTPTS,format=yuv420p[v{i}]")
    prev="v0";elapsed=items[0]["duration"];used=[]
    for i in range(1,len(items)):
        off=max(0,elapsed-fade);label=f"xf{i}";tr=trans[(i-1)%len(trans)]
        fc.append(f"[{prev}][v{i}]xfade=transition={tr}:duration={fade}:offset={off:.4f}[{label}]")
        used.append({"after_clip":i,"transition":tr,"duration_s":fade,"offset_s":round(off,4)})
        elapsed+=items[i]["duration"]-fade;prev=label
    total=elapsed;overlay_idx=len(items);audio_idx=overlay_idx+1
    fc.append(f"[{prev}][{overlay_idx}:v]blend=all_mode=screen:all_opacity={profile['leak_opacity']},format=yuv420p[blend]")
    if profile["look"]=="cinematic":
        # Apply a true 2.39:1 letterbox after the complete title/footage composite.
        bar_h=int((h-(w/2.39))/2)
        fc.append(f"[blend]drawbox=x=0:y=0:w=iw:h={bar_h}:color=black:t=fill,drawbox=x=0:y={h-bar_h}:w=iw:h={bar_h}:color=black:t=fill,format=yuv420p[vfx]")
    else:
        fc.append("[blend]null[vfx]")
    # restrained finishing pass, audio fades, platform metadata
    fc.append(f"[{audio_idx}:a]atrim=duration={total:.4f},asetpts=PTS-STARTPTS,volume={profile['music_volume']},afade=t=in:st=0:d=1.6,afade=t=out:st={max(0,total-2.6):.4f}:d=2.4[aout]")
    dest=VID/(name+".mp4")
    run([FF,"-y","-hide_banner","-loglevel","error",*inputs,"-filter_complex",";".join(fc),
         "-map","[vfx]","-map","[aout]","-t",f"{total:.4f}","-c:v","libx264","-preset","medium",
         "-crf","17","-pix_fmt","yuv420p","-r",str(fps),"-fps_mode","cfr","-c:a","aac","-b:a","192k",
         "-ar","48000","-movflags","+faststart","-color_primaries","bt709","-color_trc","bt709",
         "-colorspace","bt709",dest],2400)
    info=probe(dest);decode=run([FF,"-hide_banner","-v","error","-i",dest,"-f","null","-"],1200)
    if not info["has_audio"] or info["video_codec"]!="h264" or decode.returncode:
        raise RuntimeError(name+" final encode failed QC: "+str(info))
    return {"file":str(dest),"bytes":dest.stat().st_size,"sha256":digest(dest),"metadata":info,
        "full_decode_pass":True,"look":profile["look"],"lut":profile["lut"],"music":str(music_path),
        "title":title,"shots":shots,"vfx":{"light_leak_overlay":str(overlay),"light_leak_opacity":profile["leak_opacity"],
        "clip_effects":profile["effects"],"transitions":used,"anamorphic_letterbox":profile["look"]=="cinematic"}}

def main():
    plans=json.loads(PLAN.read_text(encoding="utf-8"))
    # Stage the authentic creative LUTs beside this batch; LUT3D filters use local paths.
    for name in ["01_Natural_Cinematic.cube","02_Dark_Cinematic.cube","03_Adventure_TealWarm.cube","04_Warm_Memories.cube","08_Social_Vivid.cube"]:
        shutil.copy2(LUTSRC/name,LUTS/name)
    p0,p1,p2,p3=plans[:4]
    # Urban/night edit is selected from the original night-source filenames in the main camera roll.
    def source_seg(name,start,dur,speed=1.0):
        return {"kind":"video","file":name,"start":start,"duration":dur,"speed":speed}
    city=[
      source_seg("IMG_2879 - Copy.MOV",0.2,4.4),source_seg("IMG_2904 - Copy.MOV",0.0,4.0),
      source_seg("IMG_2908 - Copy.MOV",0.0,2.4),source_seg("IMG_2913.MOV",0.2,4.4),
      source_seg("IMG_2914.MOV",1.0,4.6),source_seg("IMG_3261.MOV",0.6,3.8),
      source_seg("IMG_3267.MOV",0.2,4.5),source_seg("IMG_3517.MOV",0.3,4.3),
      source_seg("VID_20260825_174813900.mp4",0,4.0)
    ]
    specs=[
      ({"name":"01_ANAMORPHIC_CINEMATIC_TRAILER","title":"THE WAY TO THE CLOUDS","subtitle":"A FILM ABOUT THE JOURNEY","endline":"THE JOURNEY STAYS WITH YOU",
        "look":"cinematic","lut":"01_Natural_Cinematic.cube","blender_title":"V3_Title_Cloud_Country.mp4",
        "transitions":["dissolve","smoothleft","fadegrays","wipeleft","fadeblack","radial","circleopen","smoothright"],
        "effects":["Natural Cinematic LUT","2.39:1 letterbox","fine film grain","chromatic fringing","animated light-leak pass","Blender animated title"],
        "leak_opacity":0.10,"music_volume":0.60},
       p0["segments"][:9],1920,1080,24,"Vastness"),
      ({"name":"02_MONSOON_EDGE_ADVENTURE","title":"MONSOON MILES","subtitle":"A ROAD FILM FROM THE NORTH EAST","endline":"TAKE THE LONG WAY",
        "look":"adventure","lut":"03_Adventure_TealWarm.cube","blender_title":"V3_Title_Monsoon_Miles.mp4",
        "transitions":["smoothleft","slideleft","wipeleft","zoomin","coverleft","dissolve","fadeblack","smoothup"],
        "effects":["Adventure Teal-Warm LUT","3-frame motion trail","speed-ramped source inserts","chroma offset","edge vignette","animated warm leak pass","Blender title"],
        "leak_opacity":0.08,"music_volume":0.64},
       p1["segments"][:9],1920,1080,24,"Epical_Drums_01"),
      ({"name":"03_SHILLONG_AFTER_DARK_NEON","title":"SHILLONG AFTER DARK","subtitle":"THE CITY AFTER THE RAIN","endline":"AFTER HOURS / NORTH EAST INDIA",
        "look":"neon","lut":"02_Dark_Cinematic.cube","blender_title":None,
        "transitions":["pixelize","circleopen","smoothright","fadeblack","wipeleft","radial","slideleft","dissolve"],
        "effects":["Dark Cinematic LUT","cyan-magenta channel split","RGB chromatic aberration","night contrast and saturation","animated neon light streak overlay","film grain"],
        "leak_opacity":0.14,"music_volume":0.66},
       city,1920,1080,24,"Cyberpunk_City"),
      ({"name":"04_VERTICAL_SOCIAL_HIGHLIGHTS","title":"MEGHALAYA IN MOTION","subtitle":"FAST CUT / VERTICAL TRAVEL FILM","endline":"FOLLOW THE CLOUDS",
        "look":"social","lut":"08_Social_Vivid.cube","blender_title":None,
        "transitions":["slideleft","smoothleft","wipeleft","circleopen","dissolve","zoomin","fadeblack","radial"],
        "effects":["Social Vivid LUT","9:16 centre-aware crop","punchy contrast","micro chromatic split","animated light-leak overlay","fast transitions"],
        "leak_opacity":0.07,"music_volume":0.68},
       p2["segments"][:8],1080,1920,30,"The_Duel")
    ]
    outputs=[]
    for profile,segments,w,h,fps,music in specs:
        log("RENDER START "+profile["name"])
        row=assemble(profile,segments,w,h,fps,music)
        outputs.append(row)
        log("RENDER PASS "+profile["name"]+" duration="+str(round(row["metadata"]["duration_s"],2)))
    report={"created_at":datetime.now().astimezone().isoformat(timespec="seconds"),
      "workspace":str(OUT),"source_media_policy":"Original camera source footage is read-only. No original or prior master was overwritten.",
      "outputs":outputs,
      "pipeline_tools":["FFmpeg/FFprobe 9.0.2","8 creative .cube LUT library (five LUTs used in this batch)","Blender-rendered V3 animated title sequences",
         "RIFE 2x slow-motion source insert where present in the adventure edit","FFmpeg xfade transition engine","RGB/chroma shift","temporal motion mix","animated procedural light-leak overlays","vignette and temporal film grain"],
      "technical_qc":{"all_full_decodes_pass":all(x["full_decode_pass"] for x in outputs),
        "all_have_audio":all(x["metadata"]["has_audio"] for x in outputs),
        "all_rec709":all(x["metadata"]["color_primaries"]=="bt709" and x["metadata"]["color_space"]=="bt709" for x in outputs)},
      "limitations":["These are curated edits assisted by the existing V3 shot plan, not a claim of fully autonomous semantic shot selection.",
        "No generative AI B-roll was used; Wan 2.2 generation remains separately unvalidated.",
        "No human uninterrupted playback review on a calibrated display has been performed in this batch.",
        "Check music licence/attribution notes before commercial publication."]}
    (OUT/"VFX_Showcase_Report.json").write_text(json.dumps(report,indent=2,ensure_ascii=False),encoding="utf-8")
    readme=["FRAME STUDIO / VFX SHOWCASE","", "Four additional styled productions built from original camera footage.",
       "LUT grading, Blender animated title sequences, distinct xfade transitions and procedural light-leak passes are documented in VFX_Showcase_Report.json.",""]
    for x in outputs:
        m=x["metadata"];readme.append(Path(x["file"]).name+" | "+str(m["width"])+"x"+str(m["height"])+" | "+str(round(m["duration_s"],1))+"s | "+x["look"])
        readme.append("  LUT: "+x["lut"]+" | VFX: "+", ".join(x["vfx"]["clip_effects"]))
    (OUT/"README_VFX_SHOWCASE.txt").write_text("\n".join(readme),encoding="utf-8")
    package=OUT/"FRAME_Studio_VFX_Showcase.zip"
    with zipfile.ZipFile(package,"w",zipfile.ZIP_DEFLATED,compresslevel=3,allowZip64=True) as z:
        for folder in (VID,LUTS):
            for f in folder.rglob("*"):
                if f.is_file():z.write(f,f.relative_to(OUT))
        for f in (OUT/"VFX_Showcase_Report.json",OUT/"README_VFX_SHOWCASE.txt",LOG):
            if f.exists():z.write(f,f.relative_to(OUT))
    with zipfile.ZipFile(package) as z:bad=z.testzip();n=len(z.infolist())
    report["package"]={"file":str(package),"bytes":package.stat().st_size,"sha256":digest(package),
                       "entries":n,"crc_test":"PASS" if bad is None else "FAIL","bad_entry":bad}
    (OUT/"VFX_Showcase_Report.json").write_text(json.dumps(report,indent=2,ensure_ascii=False),encoding="utf-8")
    log("BATCH COMPLETE videos="+str(len(outputs))+" ZIP CRC="+str(report["package"]["crc_test"]))
    print(json.dumps({"report":str(OUT/"VFX_Showcase_Report.json"),"package":report["package"],
      "videos":[{"name":Path(x["file"]).name,"duration_s":round(x["metadata"]["duration_s"],1),
       "resolution":[x["metadata"]["width"],x["metadata"]["height"]],"decode":x["full_decode_pass"],
       "style":x["look"],"transitions":len(x["vfx"]["transitions"]),"lut":x["lut"]} for x in outputs],
      "qc":report["technical_qc"]},indent=2),flush=True)

if __name__=="__main__":
    try:main()
    except Exception:
        log("FATAL "+traceback.format_exc());raise
