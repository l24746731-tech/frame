from __future__ import annotations
import argparse, json, subprocess, math, statistics, hashlib, os
from pathlib import Path
from datetime import datetime
from typing import Any

VIDEO={".mov",".mp4",".m4v",".mkv",".avi",".webm"}
PHOTO={".heic",".heif",".jpg",".jpeg",".png",".webp",".tif",".tiff"}
ROOT=Path(r"C:\davinci ai")
ENGINE=ROOT/"_VideoProductionStudio"/"_StudioEngine"
OUT=ENGINE/"workspace"
FFPROBE=os.environ.get("FFPROBE",r"C:\Users\AMITH REDDY YANALA\AppData\Local\Microsoft\WinGet\Links\ffprobe.exe")
FFMPEG=os.environ.get("FFMPEG",r"C:\Users\AMITH REDDY YANALA\AppData\Local\Microsoft\WinGet\Links\ffmpeg.exe")

def run(cmd, timeout=180):
    p=subprocess.run(cmd,capture_output=True,text=True,encoding="utf-8",errors="replace",timeout=timeout)
    if p.returncode: raise RuntimeError(p.stderr[-1000:])
    return p.stdout

def probe(path:Path)->dict[str,Any]:
    d=json.loads(run([FFPROBE,"-v","error","-show_streams","-show_format","-of","json",str(path)]))
    streams=d.get("streams",[])
    v=next((s for s in streams if s.get("codec_type")=="video"),{})
    a=next((s for s in streams if s.get("codec_type")=="audio"),{})
    rot=0
    for item in v.get("side_data_list",[]):
        if "rotation" in item: rot=item["rotation"]
    return {"duration_s":round(float(d.get("format",{}).get("duration") or v.get("duration") or 0),3),
      "codec":v.get("codec_name"),"width":v.get("width"),"height":v.get("height"),
      "fps":v.get("avg_frame_rate"),"pixel_format":v.get("pix_fmt"),
      "transfer":v.get("color_transfer"),"primaries":v.get("color_primaries"),
      "matrix":v.get("color_space"),"rotation":rot,"audio_codec":a.get("codec_name"),
      "audio_channels":a.get("channels"),"sample_rate":a.get("sample_rate")}

def image_info(path:Path)->dict[str,Any]:
    from PIL import Image,ImageOps
    try:
        import pillow_heif
        pillow_heif.register_heif_opener()
    except Exception: pass
    with Image.open(path) as im:
        w,h=ImageOps.exif_transpose(im).size
        ex=im.getexif()
        return {"width":w,"height":h,"format":im.format,"camera":str(ex.get(272,"")),
          "date_taken":str(ex.get(36867) or ex.get(306) or "")}

def quality_score(frame):
    import cv2
    import numpy as np
    gray=cv2.cvtColor(frame,cv2.COLOR_BGR2GRAY)
    sharp=float(cv2.Laplacian(gray,cv2.CV_64F).var())
    mean=float(gray.mean())
    under=float((gray<12).mean()); over=float((gray>245).mean())
    # Normalised heuristic only; not a substitute for composition or director judgement.
    sharp_norm=min(1.0,math.log1p(max(sharp,0))/math.log1p(900))
    exposure=max(0.0,1.0-abs(mean-122)/145)
    clipping=max(0.0,1.0-under-over)
    score=round(100*(0.48*sharp_norm+0.38*exposure+0.14*clipping),1)
    return {"sharpness":round(sharp,1),"mean_luma":round(mean,1),
      "underexposed_fraction":round(under,4),"overexposed_fraction":round(over,4),
      "technical_score":score}

def make_contact_sheet(items, output:Path):
    from PIL import Image,ImageDraw,ImageFont
    if not items: return None
    thumb_w,thumb_h=320,200; cell_h=232; cols=4
    rows=(len(items)+cols-1)//cols
    sheet=Image.new("RGB",(cols*thumb_w,rows*cell_h),(15,18,24))
    draw=ImageDraw.Draw(sheet)
    for i,(image_path,label) in enumerate(items):
        x=(i%cols)*thumb_w; y=(i//cols)*cell_h
        try:
            with Image.open(image_path) as im:
                im=im.convert("RGB"); im.thumbnail((thumb_w-8,thumb_h-8))
                tile=Image.new("RGB",(thumb_w,thumb_h),(28,32,40))
                tile.paste(im,((thumb_w-im.width)//2,(thumb_h-im.height)//2))
                sheet.paste(tile,(x,y))
        except Exception: pass
        draw.text((x+6,y+204),label[:48],fill=(238,242,248))
    output.parent.mkdir(parents=True,exist_ok=True)
    sheet.save(output,quality=88)
    return str(output)

def analyze_video(path:Path, frame_dir:Path, threshold:float, min_scene:float):
    from scenedetect import open_video, SceneManager
    from scenedetect.detectors import AdaptiveDetector
    import cv2
    video=open_video(str(path))
    manager=SceneManager()
    manager.add_detector(AdaptiveDetector(adaptive_threshold=threshold,min_scene_len=max(1,int(min_scene*video.frame_rate))))
    manager.detect_scenes(video,show_progress=False)
    scenes=manager.get_scene_list()
    meta=probe(path); results=[]; picks=[]
    fps=float(meta.get("fps","24/1").split("/")[0])/max(1,float(meta.get("fps","24/1").split("/")[1])) if "/" in str(meta.get("fps")) else float(meta.get("fps") or 24)
    fps=max(1,fps)
    for ix,(start,end) in enumerate(scenes,1):
        start_s=float(start.get_seconds()); end_s=float(end.get_seconds())
        mid=max(start_s,min(end_s-0.04,(start_s+end_s)/2))
        frame_path=frame_dir/(path.stem+f"_scene_{ix:03d}.jpg")
        if not frame_path.exists():
            run([FFMPEG,"-y","-hide_banner","-loglevel","error","-ss",f"{mid:.3f}","-i",str(path),
                 "-frames:v","1","-vf","scale=720:405:force_original_aspect_ratio=decrease",
                 "-q:v","3",str(frame_path)],timeout=120)
        score={}
        cap=cv2.VideoCapture(str(frame_path))
        ok,frame=cap.read(); cap.release()
        if ok: score=quality_score(frame)
        scene={"scene_id":f"{path.stem}:{ix:03d}","source":str(path),"start_s":round(start_s,3),
          "end_s":round(end_s,3),"duration_s":round(end_s-start_s,3),"midpoint_s":round(mid,3),
          "keyframe":str(frame_path),**score,"vision_status":"not_analyzed"}
        results.append(scene); picks.append((frame_path,f"{path.name} · {start_s:.1f}-{end_s:.1f}s · Q{score.get('technical_score','?')}"))
    return results,picks,meta

def main():
    ap=argparse.ArgumentParser(description="Non-destructive media inventory and scene analysis")
    ap.add_argument("--source",default=str(ROOT))
    ap.add_argument("--threshold",type=float,default=3.0)
    ap.add_argument("--min-scene",type=float,default=1.2)
    ap.add_argument("--limit",type=int,default=0,help="debug limit; 0 means all videos")
    args=ap.parse_args()
    source=Path(args.source).resolve()
    if source!=ROOT and ROOT not in source.parents: raise SystemExit("Source must be inside C:\\davinci ai")
    stamp=datetime.now().strftime("%Y%m%d_%H%M%S")
    out=OUT/"analysis"/stamp; frames=out/"keyframes"; frames.mkdir(parents=True,exist_ok=True)
    # This source library is intentionally scanned at one level only; never re-ingest renders/proxies.
    files=sorted([p for p in source.iterdir() if p.is_file() and not p.name.startswith(".") and p.suffix.lower() in VIDEO|PHOTO],key=lambda p:p.name.lower())
    videos=[p for p in files if p.suffix.lower() in VIDEO]
    if args.limit: videos=videos[:args.limit]
    assets=[]; all_scenes=[]; contacts=[]; errors=[]
    for i,p in enumerate(files,1):
        try:
            st=p.stat()
            row={"filename":p.name,"path":str(p),"kind":"video" if p.suffix.lower() in VIDEO else "photo",
               "size_bytes":st.st_size,"modified":datetime.fromtimestamp(st.st_mtime).isoformat(timespec="seconds")}
            if p.suffix.lower() in VIDEO:
                row.update(probe(p))
                if p in videos:
                    scenes,picks,meta=analyze_video(p,frames,args.threshold,args.min_scene)
                    row["scene_count"]=len(scenes); all_scenes.extend(scenes); contacts.extend(picks)
            else:
                row.update(image_info(p))
                # Photo thumbs are derived copies; originals are read-only.
                thumb=frames/(p.stem+"_photo.jpg")
                from PIL import Image,ImageOps
                try:
                    import pillow_heif
                    pillow_heif.register_heif_opener()
                except Exception: pass
                with Image.open(p) as im:
                    im=ImageOps.exif_transpose(im).convert("RGB"); im.thumbnail((720,720)); im.save(thumb,quality=92)
                contacts.append((thumb,p.name+" · PHOTO"))
            assets.append(row)
            print(f"[{i}/{len(files)}] {p.name}",flush=True)
        except Exception as e:
            errors.append({"path":str(p),"error":str(e)[:500]})
            print("ERROR",p.name,str(e)[:240],flush=True)
    sheet=make_contact_sheet(contacts,out/"contact_sheet.jpg")
    report={"created":datetime.now().isoformat(timespec="seconds"),"source":str(source),
      "assets_seen":len(files),"assets_analyzed":len(assets),"videos_scene_analyzed":len(videos),
      "photos":sum(x["kind"]=="photo" for x in assets),"scene_count":len(all_scenes),
      "errors":errors,"assets":assets,"scenes":all_scenes,"contact_sheet":sheet}
    (out/"analysis.json").write_text(json.dumps(report,indent=2,ensure_ascii=False),encoding="utf-8")
    (OUT/"analysis"/"LATEST.json").write_text(json.dumps({"report":str(out/"analysis.json"),"contact_sheet":sheet,
      "asset_count":len(assets),"scene_count":len(all_scenes)},indent=2),encoding="utf-8")
    print("ANALYSIS_COMPLETE",json.dumps({k:report[k] for k in ("assets_seen","assets_analyzed","videos_scene_analyzed","photos","scene_count","contact_sheet","errors")},ensure_ascii=False),flush=True)

if __name__=="__main__": main()
