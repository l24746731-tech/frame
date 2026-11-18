from pathlib import Path
from PIL import Image, ImageOps, ImageDraw, ImageFont
import pillow_heif, subprocess, json, csv, datetime, math, sys
from collections import Counter

ROOT=Path(r"C:\davinci ai"); WORK=ROOT/"_VideoProductionStudio"
ANALYSIS=WORK/"01_Analysis"; FRAMES=ANALYSIS/"video_frames"; PHOTOS=ANALYSIS/"photo_thumbs"
for p in [WORK,ANALYSIS,FRAMES,PHOTOS,WORK/"02_Audio",WORK/"03_DaVinci_Resolve",WORK/"04_Premiere_Pro",WORK/"05_MakeMyClip",WORK/"06_Exports"/"Long_Films",WORK/"06_Exports"/"Shorts",WORK/"07_Project_Files",WORK/"08_Deliverables"]: p.mkdir(parents=True,exist_ok=True)
pillow_heif.register_heif_opener()
FFPROBE=Path(r"C:\Users\AMITH REDDY YANALA\AppData\Local\Microsoft\WinGet\Links\ffprobe.exe")
FFMPEG=Path(r"C:\Users\AMITH REDDY YANALA\AppData\Local\Microsoft\WinGet\Links\ffmpeg.exe")
VIDEO_EXT={".mov",".mp4",".m4v",".mkv",".avi"}; PHOTO_EXT={".heic",".heif",".jpg",".jpeg",".png",".webp"}
files=sorted([p for p in ROOT.iterdir() if p.is_file() and not p.name.startswith(".trashed-") and p.suffix.lower() in VIDEO_EXT|PHOTO_EXT],key=lambda p:p.name.lower())
def ffprobe(p):
    r=subprocess.run([str(FFPROBE),"-v","error","-show_streams","-show_format","-of","json",str(p)],capture_output=True,text=True,encoding="utf-8",errors="replace",timeout=120)
    if r.returncode: return {"error":r.stderr[-1000:]}
    d=json.loads(r.stdout); ss=d.get("streams",[]); v=next((s for s in ss if s.get("codec_type")=="video"),{}); a=next((s for s in ss if s.get("codec_type")=="audio"),{}); fmt=d.get("format",{})
    rot=0
    for side in v.get("side_data_list",[]):
        if "rotation" in side: rot=side["rotation"]
    return {"duration_s":round(float(fmt.get("duration") or v.get("duration") or 0),3),"format":fmt.get("format_name"),"video_codec":v.get("codec_name"),"width":v.get("width"),"height":v.get("height"),"fps":v.get("avg_frame_rate") or v.get("r_frame_rate"),"pixel_format":v.get("pix_fmt"),"color_transfer":v.get("color_transfer"),"color_primaries":v.get("color_primaries"),"audio_codec":a.get("codec_name"),"audio_channels":a.get("channels"),"sample_rate":a.get("sample_rate"),"rotation":rot,"bit_rate":fmt.get("bit_rate")}
def photo_info(p):
    with Image.open(p) as raw:
        im=ImageOps.exif_transpose(raw); ex=raw.getexif(); tags=(306,36867,36868,271,272,274,33434,33437,34855,36864,40962,40963)
        exif={str(k):str(v) for k,v in ex.items() if k in tags}; dt=exif.get("36867") or exif.get("36868") or exif.get("306")
        return {"width":im.width,"height":im.height,"mode":im.mode,"format":raw.format,"date_taken":dt,"camera_make":exif.get("271"),"camera_model":exif.get("272"),"orientation":exif.get("274"),"exif":exif}
manifest=[]; videos=[]; photos=[]
for i,p in enumerate(files,1):
    st=p.stat(); row={"filename":p.name,"path":str(p),"type":"video" if p.suffix.lower() in VIDEO_EXT else "photo","extension":p.suffix.lower(),"size_bytes":st.st_size,"size_mb":round(st.st_size/1048576,2),"modified":datetime.datetime.fromtimestamp(st.st_mtime).isoformat(timespec="seconds")}
    if row["type"]=="video": row.update(ffprobe(p)); videos.append((p,row))
    else:
        try: row.update(photo_info(p))
        except Exception as e: row["decode_error"]=str(e)
        photos.append((p,row))
    manifest.append(row); print(f"[{i}/{len(files)}] {p.name} {row['type']} {row.get('duration_s','')}",flush=True)
(ANALYSIS/"asset_manifest.json").write_text(json.dumps(manifest,indent=2,ensure_ascii=False),encoding="utf-8")
with (ANALYSIS/"asset_manifest.csv").open("w",newline="",encoding="utf-8-sig") as f:
    keys=sorted(set(k for r in manifest for k in r.keys() if k!="exif")); w=csv.DictWriter(f,fieldnames=keys,extrasaction="ignore"); w.writeheader(); [w.writerow(r) for r in manifest]
def font(size=15):
    for f in [r"C:\Windows\Fonts\segoeui.ttf",r"C:\Windows\Fonts\arial.ttf"]:
        if Path(f).exists(): return ImageFont.truetype(f,size)
    return ImageFont.load_default()
def sheet(items,out,cols,rows,thumb):
    cell_h=thumb[1]+35; per=cols*rows
    for pg in range(math.ceil(len(items)/per)):
        batch=items[pg*per:(pg+1)*per]; imout=Image.new("RGB",(cols*thumb[0],rows*cell_h),(20,22,26)); draw=ImageDraw.Draw(imout)
        for j,(src,label) in enumerate(batch):
            x=(j%cols)*thumb[0]; y=(j//cols)*cell_h
            try:
                with Image.open(src) as raw:
                    im=ImageOps.exif_transpose(raw).convert("RGB"); im.thumbnail((thumb[0]-8,thumb[1]-8))
                    tile=Image.new("RGB",thumb,(30,30,34)); tile.paste(im,((thumb[0]-im.width)//2,(thumb[1]-im.height)//2)); imout.paste(tile,(x,y))
            except Exception: draw.rectangle((x,y,x+thumb[0]-1,y+thumb[1]-1),fill=(90,30,30))
            draw.rectangle((x,y+thumb[1],x+thumb[0]-1,y+cell_h-1),fill=(12,14,18)); draw.text((x+5,y+thumb[1]+4),label[:52],font=font(14),fill=(245,245,245))
        outp=out.with_name(f"{out.stem}_{pg+1:02d}{out.suffix}"); imout.save(outp,quality=88); print("SHEET",outp,flush=True)
photo_items=[]
for i,(p,row) in enumerate(photos,1):
    try:
        with Image.open(p) as raw:
            im=ImageOps.exif_transpose(raw).convert("RGB"); dst=PHOTOS/(p.stem+".jpg"); im.save(dst,"JPEG",quality=94,optimize=True)
            thumb=PHOTOS/(p.stem+"_thumb.jpg"); sm=im.copy(); sm.thumbnail((400,300)); sm.save(thumb,"JPEG",quality=86)
            photo_items.append((thumb,p.name+((" | "+str(row.get("date_taken"))) if row.get("date_taken") else "")))
    except Exception as e: print("PHOTO ERROR",p.name,e,flush=True)
sheet(photo_items,ANALYSIS/"photos_contact.jpg",4,6,(320,220))
video_items=[]
for vi,(p,row) in enumerate(videos,1):
    dur=float(row.get("duration_s") or 0)
    if dur<=0: continue
    for frac in [0.05,0.32,0.60,0.88]:
        sec=max(0,min(dur-0.06,dur*frac)); stamp=f"{sec:07.2f}".replace(".","p"); out=FRAMES/(p.stem+f"_{stamp}.jpg")
        if not out.exists():
            cmd=[str(FFMPEG),"-y","-hide_banner","-loglevel","error","-ss",str(sec),"-i",str(p),"-frames:v","1","-vf","scale=480:270:force_original_aspect_ratio=decrease,pad=480:270:(ow-iw)/2:(oh-ih)/2","-q:v","4",str(out)]
            r=subprocess.run(cmd,capture_output=True,text=True,encoding="utf-8",errors="replace",timeout=180)
            if r.returncode: print("FRAME ERROR",p.name,sec,r.stderr[-250:],flush=True); continue
        video_items.append((out,f"{p.name} @ {sec:.1f}s"))
    print(f"FRAMES [{vi}/{len(videos)}] {p.name}",flush=True)
sheet(video_items,ANALYSIS/"videos_contact.jpg",4,5,(480,270))
durations=[r.get("duration_s",0) for _,r in videos]
report={"source_folder":str(ROOT),"working_folder":str(WORK),"asset_count":len(manifest),"video_count":len(videos),"photo_count":len(photos),"total_video_duration_s":round(sum(durations),1),"total_video_duration_min":round(sum(durations)/60,1),"extensions":dict(Counter(r["extension"] for r in manifest)),"video_manifest":[r for _,r in videos],"photo_manifest":[{k:v for k,v in r.items() if k!="exif"} for _,r in photos]}
(ANALYSIS/"analysis_overview.json").write_text(json.dumps(report,indent=2,ensure_ascii=False),encoding="utf-8")
print("ANALYSIS_COMPLETE",json.dumps({k:v for k,v in report.items() if k not in ("video_manifest","photo_manifest")}),flush=True)
