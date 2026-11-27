from __future__ import annotations
import argparse, base64, hashlib, json, os, re, subprocess, sys, time, urllib.request
from fractions import Fraction
from datetime import datetime
from pathlib import Path
from typing import Any

ROOT = Path(r"C:\davinci ai").resolve()
ENGINE = ROOT / "_VideoProductionStudio" / "_StudioEngine"
WORK = ENGINE / "workspace"
FFPROBE = r"C:\Users\AMITH REDDY YANALA\AppData\Local\Microsoft\WinGet\Links\ffprobe.exe"
FFMPEG = r"C:\Users\AMITH REDDY YANALA\AppData\Local\Microsoft\WinGet\Links\ffmpeg.exe"
VIDEO_EXT = {".mov", ".mp4", ".m4v", ".mkv", ".avi", ".webm", ".mts", ".mxf"}
PHOTO_EXT = {".heic", ".heif", ".jpg", ".jpeg", ".png", ".webp", ".tif", ".tiff", ".dng", ".cr2", ".nef", ".arw"}
def nowstamp(): return datetime.now().strftime("%Y%m%d_%H%M%S")
def inside(path: Path, root: Path = ROOT) -> bool:
    try: path.resolve().relative_to(root.resolve()); return True
    except Exception: return False
def run(cmd: list[str], timeout: int = 180) -> subprocess.CompletedProcess:
    return subprocess.run(cmd, capture_output=True, text=True, encoding="utf-8", errors="replace", timeout=timeout)
def probe(path: Path) -> dict[str, Any]:
    r = run([FFPROBE, "-v", "error", "-show_streams", "-show_format", "-of", "json", str(path)], 90)
    if r.returncode: return {"error": r.stderr[-800:]}
    d = json.loads(r.stdout); streams = d.get("streams", [])
    v = next((s for s in streams if s.get("codec_type") == "video"), {})
    a = next((s for s in streams if s.get("codec_type") == "audio"), {})
    f = d.get("format", {})
    try: fps = float(Fraction(v.get("avg_frame_rate") or v.get("r_frame_rate") or "0/1"))
    except Exception: fps = 0
    return {"duration_s": float(f.get("duration") or v.get("duration") or 0),
            "video_codec": v.get("codec_name"), "audio_codec": a.get("codec_name"),
            "width": v.get("width"), "height": v.get("height"), "fps": round(float(fps), 4) if fps else 0,
            "pixel_format": v.get("pix_fmt"), "color_primaries": v.get("color_primaries"),
            "color_transfer": v.get("color_transfer"), "color_space": v.get("color_space"),
            "bit_depth": v.get("bits_per_raw_sample"), "audio_channels": a.get("channels"),
            "sample_rate": a.get("sample_rate"), "has_audio": bool(a), "format_name": f.get("format_name"),
            "rotation": next((s.get("rotation", 0) for s in v.get("side_data_list", []) if "rotation" in s), 0)}
def sha256(path: Path) -> str:
    h = hashlib.sha256()
    with path.open("rb") as f:
        for chunk in iter(lambda: f.read(8 * 1024 * 1024), b""): h.update(chunk)
    return h.hexdigest()
def photo_info(path: Path) -> tuple[dict[str, Any], Any]:
    from PIL import Image, ImageOps
    try:
        import pillow_heif
        pillow_heif.register_heif_opener()
    except Exception: pass
    with Image.open(path) as src:
        image = ImageOps.exif_transpose(src)
        exif = src.getexif()
        info = {"width": image.width, "height": image.height, "format": src.format,
                "mode": src.mode, "camera_make": str(exif.get(271, "")),
                "camera_model": str(exif.get(272, "")),
                "date_taken": str(exif.get(36867) or exif.get(306) or ""),
                "orientation_applied": True}
        return info, image.convert("RGB").copy()
def detect_scenes(path: Path, duration: float, max_scenes: int = 12) -> tuple[list[dict[str, Any]], str | None]:
    try:
        from scenedetect import open_video, SceneManager, ContentDetector
        video = open_video(str(path))
        manager = SceneManager()
        manager.add_detector(ContentDetector(threshold=27.0, min_scene_len=12))
        manager.detect_scenes(video, show_progress=False)
        raw = manager.get_scene_list()
        fps = float(video.frame_rate) if video.frame_rate else 0
        scenes = []
        for ix, (start, end) in enumerate(raw):
            a, b = float(start.get_seconds()), float(end.get_seconds())
            if b <= a: continue
            scenes.append({"scene_index": ix, "start_s": round(a, 3), "end_s": round(b, 3),
                           "duration_s": round(b-a, 3), "start_frame": int(start.get_frames()),
                           "end_frame": int(end.get_frames()), "fps": round(fps, 4)})
        if not scenes and duration > 0:
            scenes = [{"scene_index": 0, "start_s": 0.0, "end_s": round(duration, 3),
                       "duration_s": round(duration, 3), "start_frame": 0, "end_frame": 0, "fps": fps}]
        if len(scenes) > max_scenes:
            step = (len(scenes)-1) / max(1, max_scenes-1)
            scenes = [scenes[round(i*step)] for i in range(max_scenes)]
        return scenes, None
    except Exception as exc:
        fallback = [{"scene_index": 0, "start_s": 0.0, "end_s": round(duration, 3),
                     "duration_s": round(duration, 3), "start_frame": 0, "end_frame": 0, "fps": 0}] if duration > 0 else []
        return fallback, f"{type(exc).__name__}: {exc}"
def extract_frame(source: Path, timestamp: float, dest: Path) -> bool:
    dest.parent.mkdir(parents=True, exist_ok=True)
    r = subprocess.run([FFMPEG, "-y", "-hide_banner", "-loglevel", "error", "-ss", f"{max(0,timestamp):.3f}",
                        "-i", str(source), "-frames:v", "1", "-vf", "scale='min(960,iw)':-2",
                        "-q:v", "3", str(dest)], capture_output=True, timeout=90)
    return r.returncode == 0 and dest.exists() and dest.stat().st_size > 0
def make_contact_sheet(tiles: list[tuple[Any, str]], dest: Path):
    from PIL import Image, ImageDraw
    if not tiles: return
    w, h, cols = 320, 220, 4
    sheet = Image.new("RGB", (w*cols, h*((len(tiles)+cols-1)//cols)), (15, 20, 28))
    draw = ImageDraw.Draw(sheet)
    for i, (im, label) in enumerate(tiles):
        x, y = (i % cols)*w, (i // cols)*h
        im.thumbnail((w, h-30))
        sheet.paste(im, (x+(w-im.width)//2, y+(h-30-im.height)//2))
        draw.text((x+7, y+h-23), label[:44], fill=(235,240,245))
    dest.parent.mkdir(parents=True, exist_ok=True)
    sheet.save(dest, quality=88)
def latest_scan() -> Path | None:
    base = WORK / "scans"
    if not base.exists(): return None
    dirs = sorted([p for p in base.iterdir() if p.is_dir()], key=lambda p:p.name, reverse=True)
    return dirs[0] if dirs else None
def analyse(args):
    source = Path(args.source).resolve()
    if not inside(source) or not source.is_dir(): raise ValueError("Source must be an existing folder inside C:\\davinci ai.")
    stamp = nowstamp(); out = WORK / "scans" / stamp
    frames = out / "keyframes"; thumbs = out / "thumbnails"
    frames.mkdir(parents=True, exist_ok=True); thumbs.mkdir(parents=True, exist_ok=True)
    paths = sorted((p for p in source.rglob("*") if p.is_file() and p.suffix.lower() in VIDEO_EXT | PHOTO_EXT
                    and not any(part.startswith(".") for part in p.relative_to(ROOT).parts)
                    and "_StudioEngine" not in p.parts), key=lambda p: str(p).lower())
    assets, scenes, tiles = [], [], []
    for i, path in enumerate(paths, 1):
        try:
            st = path.stat(); row = {"asset_id": f"A{i:04d}", "filename": path.name, "path": str(path),
                  "type": "video" if path.suffix.lower() in VIDEO_EXT else "photo",
                  "extension": path.suffix.lower(), "size_bytes": st.st_size,
                  "modified": datetime.fromtimestamp(st.st_mtime).isoformat(timespec="seconds")}
            if args.hash: row["sha256"] = sha256(path)
            if row["type"] == "photo":
                info, img = photo_info(path); row.update(info)
                thumb = thumbs / f"{i:04d}_{path.stem}.jpg"
                img.thumbnail((640, 420)); img.save(thumb, quality=88)
                tiles.append((img.copy(), path.name)); row["thumbnail"] = str(thumb)
            else:
                meta = probe(path); row.update(meta)
                if "error" in meta: raise RuntimeError(meta["error"])
                shots, error = detect_scenes(path, float(meta.get("duration_s") or 0), args.max_scenes_per_video)
                row["scene_count"] = len(shots)
                if error: row["scene_detection_note"] = error
                for s in shots:
                    midpoint = s["start_s"] + min(1.0, max(0.2, s["duration_s"]*0.2))
                    frame = frames / f"{i:04d}_s{s['scene_index']+1:03d}.jpg"
                    ok = extract_frame(path, midpoint, frame)
                    item = {**s, "asset_id": row["asset_id"], "source": str(path),
                            "representative_frame": str(frame) if ok else None,
                            "frame_extracted": ok, "scene_id": f"{row['asset_id']}_S{s['scene_index']+1:03d}"}
                    scenes.append(item)
                    if ok:
                        try:
                            from PIL import Image
                            with Image.open(frame) as im: tiles.append((im.convert("RGB").copy(), f"{path.name} · {s['start_s']:.1f}s"))
                        except Exception: pass
            assets.append(row)
        except Exception as exc:
            assets.append({"filename": path.name, "path": str(path), "type": "unknown",
                           "error": f"{type(exc).__name__}: {exc}"})
        print(f"[{i}/{len(paths)}] {path.name}", flush=True)
    make_contact_sheet(tiles, out / "contact_sheet.jpg")
    manifest = {"created_at": datetime.now().isoformat(timespec="seconds"), "source_root": str(source),
                "assets": assets, "asset_count": len(assets)}
    catalog = {"created_at": manifest["created_at"], "source_root": str(source),
               "scenes": scenes, "scene_count": len(scenes)}
    (out / "media_manifest.json").write_text(json.dumps(manifest, indent=2, ensure_ascii=False), encoding="utf-8")
    (out / "scene_catalog.json").write_text(json.dumps(catalog, indent=2, ensure_ascii=False), encoding="utf-8")
    report = {"created_at": manifest["created_at"], "source": str(source), "asset_count": len(assets),
              "video_count": sum(x.get("type") == "video" for x in assets),
              "photo_count": sum(x.get("type") == "photo" for x in assets),
              "scene_count": len(scenes), "errors": sum("error" in x for x in assets),
              "total_video_minutes": round(sum(x.get("duration_s",0) for x in assets if x.get("type")=="video")/60, 2),
              "manifest": str(out/"media_manifest.json"), "scene_catalog": str(out/"scene_catalog.json"),
              "contact_sheet": str(out/"contact_sheet.jpg") if tiles else None,
              "hashes_enabled": bool(args.hash)}
    (out / "studio_report.json").write_text(json.dumps(report, indent=2), encoding="utf-8")
    print(json.dumps(report, indent=2), flush=True)
    if report["errors"]:
        raise SystemExit(2)
def describe(args):
    scan = latest_scan()
    if not scan: raise RuntimeError("Run media analysis first; no scan catalog exists.")
    catalog_path = scan / "scene_catalog.json"
    catalog = json.loads(catalog_path.read_text(encoding="utf-8"))
    tags = []
    try:
        with urllib.request.urlopen("http://127.0.0.1:11434/api/tags", timeout=5) as r: tags = [m.get("name","") for m in json.loads(r.read()) .get("models", [])]
    except Exception as exc: raise RuntimeError(f"Ollama is not reachable at 127.0.0.1:11434: {exc}")
    if args.model not in tags: raise RuntimeError(f"Exact local model {args.model} is not installed. Available models: {tags}")
    scenes = catalog.get("scenes", [])[:args.max_scenes]
    results = []
    for idx, scene in enumerate(scenes, 1):
        frame = scene.get("representative_frame")
        if not frame or not Path(frame).is_file(): continue
        image64 = base64.b64encode(Path(frame).read_bytes()).decode("ascii")
        prompt = ("Analyze this single representative frame from travel footage. Return concise JSON with keys: "
                  "subjects, action, setting, camera_or_composition, lighting, color, mood, technical_quality, "
                  "story_role, suggested_use (opening/establishing/action/reaction/detail/transition/ending), "
                  "tags. Be factual; do not infer identities or invent events. Preserve visible details.")
        body = json.dumps({"model": args.model, "prompt": prompt, "images": [image64],
                           "stream": False, "format": "json", "keep_alive": "2m"}).encode()
        req = urllib.request.Request("http://127.0.0.1:11434/api/generate", data=body,
                                     headers={"Content-Type":"application/json"}, method="POST")
        with urllib.request.urlopen(req, timeout=240) as r: payload = json.loads(r.read())
        raw = payload.get("response", "")
        try: description = json.loads(raw)
        except Exception: description = {"raw_description": raw}
        results.append({"scene_id": scene.get("scene_id"), "source": scene.get("source"),
                        "start_s": scene.get("start_s"), "end_s": scene.get("end_s"),
                        "representative_frame": frame, "model": args.model, "description": description})
        print(f"[{idx}/{len(scenes)}] {scene.get('scene_id')}", flush=True)
    target = scan / "vision_descriptions.json"
    target.write_text(json.dumps({"model":args.model,"created_at":datetime.now().isoformat(timespec="seconds"),
                                  "count":len(results),"descriptions":results}, indent=2, ensure_ascii=False), encoding="utf-8")
    print(json.dumps({"vision_count":len(results),"path":str(target)}, indent=2), flush=True)
def build_edl(args):
    scan = latest_scan()
    if not scan: raise RuntimeError("Run media analysis first.")
    catalog = json.loads((scan/"scene_catalog.json").read_text(encoding="utf-8"))
    vision_path = scan/"vision_descriptions.json"
    vision = {}
    if vision_path.exists():
        for row in json.loads(vision_path.read_text(encoding="utf-8")).get("descriptions",[]):
            vision[row.get("scene_id")] = row.get("description",{})
    raw = catalog.get("scenes",[])
    profiles = {
      "cinematic_documentary": {"purpose":"A measured travel-documentary arc with establishing shots, human scale and visual breathing room.", "max_clip":7.5,"order":"narrative","transition":"dissolve"},
      "adventure_energy": {"purpose":"Momentum-led travel cut emphasizing movement, activity and changing environments.", "max_clip":3.5,"order":"energy","transition":"cut"},
      "emotional_memory": {"purpose":"Reflective memory film built around mood, reactions, atmosphere and details.", "max_clip":6.0,"order":"mood","transition":"dissolve"},
      "luxury_visual": {"purpose":"Clean visual travel edit prioritizing composition, light, strong landscapes and details.", "max_clip":5.5,"order":"visual","transition":"match_cut"},
      "vertical_social": {"purpose":"Fast vertical-first social sequence with immediate visual hooks and varied rhythm.", "max_clip":2.5,"order":"energy","transition":"cut"}
    }
    enriched=[]
    for s in raw:
        d=vision.get(s.get("scene_id"),{})
        tags=[str(x).lower() for x in d.get("tags",[])] if isinstance(d,dict) else []
        desc=json.dumps(d,ensure_ascii=False).lower()
        motion=sum(t in desc for t in ["action","moving","walking","running","vehicle","waterfall","river","driving","hiking"])
        scenic=sum(t in desc for t in ["mountain","landscape","valley","view","lake","forest","sunset","sky","water"])
        human=sum(t in desc for t in ["person","people","group","face","reaction","smiling"])
        mood=sum(t in desc for t in ["calm","serene","emotional","warm","peaceful","joyful"])
        dur=float(s.get("duration_s") or 0)
        enriched.append((s,d,{"energy":motion,"visual":scenic,"human":human,"mood":mood,"duration":dur}))
    variants={}
    for name, profile in profiles.items():
        if profile["order"]=="energy": ordered=sorted(enriched,key=lambda x:(x[2]["energy"], min(x[2]["duration"],5)),reverse=True)
        elif profile["order"]=="mood": ordered=sorted(enriched,key=lambda x:(x[2]["mood"],x[2]["human"],x[2]["visual"]),reverse=True)
        elif profile["order"]=="visual": ordered=sorted(enriched,key=lambda x:(x[2]["visual"],x[2]["mood"]),reverse=True)
        else: ordered=sorted(enriched,key=lambda x:(x[0]["source"],x[0]["start_s"]))
        clips=[]; cursor=0.0
        budget=args.seconds
        for s,d,sc in ordered:
            if cursor>=budget: break
            source_dur=max(0.5,float(s.get("duration_s") or 0))
            length=min(source_dur,profile["max_clip"],budget-cursor)
            if length<0.45: continue
            inpoint=float(s.get("start_s") or 0)+min(0.3,source_dur*0.05)
            outpoint=min(float(s.get("end_s") or inpoint+length),inpoint+length)
            if outpoint<=inpoint: continue
            reason=profile["purpose"]
            if isinstance(d,dict):
                role=d.get("story_role") or d.get("suggested_use")
                if role: reason+=f" Visual analysis: {role}."
            confidence=0.55 if not d else 0.78
            clips.append({"source":s["source"],"source_in_s":round(inpoint,3),"source_out_s":round(outpoint,3),
                          "timeline_start_s":round(cursor,3),"duration_s":round(outpoint-inpoint,3),
                          "track":"V1","purpose":reason,"transition_in":profile["transition"],
                          "audio_cue":"retain natural ambience under music; duck music for intelligible speech",
                          "subtitle_text":None,"confidence":confidence,"scene_id":s.get("scene_id"),
                          "orientation":"9:16" if name=="vertical_social" else "16:9",
                          "ai_generated":False})
            cursor += outpoint-inpoint
        actual_duration=round(cursor,3)
        shortfall=round(max(0.0,float(args.seconds)-actual_duration),3)
        variants[name]={"name":name,"description":profile["purpose"],"target_duration_s":args.seconds,
                        "actual_duration_s":actual_duration,"duration_shortfall_s":shortfall,
                        "duration_status":"TARGET_MET" if shortfall <= 0.5 else "SOURCE_LIMITED",
                        "frame_rate":24,"aspect_ratio":"9:16" if name=="vertical_social" else "16:9",
                        "write_status":"PROPOSAL_ONLY_NOT_APPLIED","clips":clips}
    out=WORK/"edl"/nowstamp(); out.mkdir(parents=True,exist_ok=True)
    all_clips=[c for variant in variants.values() for c in variant["clips"]]
    result={"created_at":datetime.now().isoformat(timespec="seconds"),"source_scan":str(scan),
            "source_media_immutable":True,"variants":variants,
            "validation":{"has_source_scenes":bool(raw),
                          "all_variants_have_clips":all(bool(v["clips"]) for v in variants.values()),
                          "source_exists":bool(all_clips) and all(Path(c["source"]).is_file() for c in all_clips),
                          "time_ranges_valid":bool(all_clips) and all(c["source_out_s"]>c["source_in_s"] for c in all_clips),
                          "timeline_nonnegative":bool(all_clips) and all(c["timeline_start_s"]>=0 for c in all_clips)}}
    target=out/"edit_decisions.json"; target.write_text(json.dumps(result,indent=2,ensure_ascii=False),encoding="utf-8")
    latest=WORK/"latest_edl.json"; latest.write_text(json.dumps({"path":str(target),"created_at":result["created_at"]},indent=2),encoding="utf-8")
    summary={"path":str(target),
             "variants":{k:{"clips":len(v["clips"]),"actual_duration_s":v["actual_duration_s"],
                            "duration_shortfall_s":v["duration_shortfall_s"],"duration_status":v["duration_status"]}
                         for k,v in variants.items()},
             "validation":result["validation"]}
    print(json.dumps(summary,indent=2),flush=True)
    if not all(result["validation"].values()):
        raise SystemExit(2)
def qc(args):
    folder=Path(args.source).resolve()
    if not inside(folder) or not folder.is_dir(): raise ValueError("QC folder must be inside C:\\davinci ai.")
    files=sorted(p for p in folder.rglob("*") if p.is_file() and p.suffix.lower() in VIDEO_EXT)
    rows=[]
    for i,p in enumerate(files,1):
        meta=probe(p); row={"path":str(p),"filename":p.name,**meta}
        row["readable"]=not bool(meta.get("error")) and bool(meta.get("video_codec")) and meta.get("duration_s",0)>0
        if args.deep and row["readable"]:
            filters=[]
            if meta.get("has_audio"): filters.append("-af")
            cmd=[FFMPEG,"-hide_banner","-nostats","-i",str(p),"-vf","blackdetect=d=0.5:pix_th=0.10"]
            if meta.get("has_audio"): cmd += ["-af","silencedetect=noise=-50dB:d=1.0"]
            cmd += ["-f","null","-"]
            r=subprocess.run(cmd,capture_output=True,text=True,encoding="utf-8",errors="replace",timeout=1800)
            log=r.stderr
            row["black_segments"]=re.findall(r"black_start:([\d.]+) black_end:([\d.]+) black_duration:([\d.]+)",log)
            row["silence_segments"]=re.findall(r"silence_start:([\d.]+).*?silence_end:([\d.]+).*?silence_duration:([\d.]+)",log,re.S)
            row["decode_exit_code"]=r.returncode
            row["decode_ok"]=r.returncode==0
        rows.append(row); print(f"[{i}/{len(files)}] QC {p.name}",flush=True)
    out=WORK/"qc"/nowstamp(); out.mkdir(parents=True,exist_ok=True)
    report={"created_at":datetime.now().isoformat(timespec="seconds"),"source":str(folder),
            "files_checked":len(rows),"readable_count":sum(bool(x.get("readable")) for x in rows),
            "decode_failures":sum(x.get("decode_ok") is False for x in rows),"checks":rows}
    (out/"qc_report.json").write_text(json.dumps(report,indent=2,ensure_ascii=False),encoding="utf-8")
    summary={"path":str(out/"qc_report.json"),"files_checked":len(rows),
             "readable_count":report["readable_count"],"decode_failures":report["decode_failures"]}
    print(json.dumps(summary,indent=2),flush=True)
    if not files or report["readable_count"] != len(files) or report["decode_failures"]:
        raise SystemExit(2)
def photo_upscale(args):
    source=Path(args.source).resolve()
    if not inside(source) or not source.is_dir():
        raise ValueError("Photo source must be a folder inside C:\\davinci ai.")
    exe=ENGINE/"tools"/"RealESRGAN"/"realesrgan-ncnn-vulkan.exe"
    if not exe.exists(): raise FileNotFoundError(f"Real-ESRGAN is not installed: {exe}")
    stamp=nowstamp()
    out=WORK/"photo_exports"/stamp
    temp=WORK/"photo_exports"/"_temp"/stamp
    out.mkdir(parents=True,exist_ok=True); temp.mkdir(parents=True,exist_ok=True)
    paths=sorted(p for p in source.rglob("*") if p.is_file() and p.suffix.lower() in PHOTO_EXT
                 and not any(part.startswith(".") for part in p.relative_to(ROOT).parts)
                 and "_StudioEngine" not in p.parts)
    if args.limit>0: paths=paths[:args.limit]
    try:
        import pillow_heif
        pillow_heif.register_heif_opener()
    except Exception: pass
    from PIL import Image, ImageOps
    rows=[]
    for i,path in enumerate(paths,1):
        try:
            with Image.open(path) as im:
                img=ImageOps.exif_transpose(im).convert("RGB")
                prepared=temp/f"{i:04d}_{path.stem}.jpg"
                img.save(prepared,quality=96,subsampling=0)
                w,h=img.size
            dest=out/f"{i:04d}_{path.stem}_{args.scale}x.png"
            cmd=[str(exe),"-i",str(prepared),"-o",str(dest),"-n","realesrgan-x4plus",
                 "-s",str(args.scale),"-t","512","-g",str(args.gpu)]
            result=run(cmd,900)
            ok=result.returncode==0 and dest.exists() and dest.stat().st_size>0
            if ok:
                with Image.open(dest) as enhanced:
                    ow,oh=enhanced.size
                rows.append({"source":str(path),"output":str(dest),"source_width":w,"source_height":h,
                             "output_width":ow,"output_height":oh,"scale":args.scale,"model":"realesrgan-x4plus",
                             "status":"complete","bytes":dest.stat().st_size})
            else:
                rows.append({"source":str(path),"status":"failed","error":result.stderr[-500:]})
        except Exception as exc:
            rows.append({"source":str(path),"status":"failed","error":f"{type(exc).__name__}: {exc}"})
        print(f"[{i}/{len(paths)}] {path.name} {rows[-1]['status']}",flush=True)
    report={"created_at":datetime.now().isoformat(timespec="seconds"),"source":str(source),
            "files_requested":len(paths),"completed":sum(r["status"]=="complete" for r in rows),
            "failed":sum(r["status"]!="complete" for r in rows),"results":rows}
    target=out/"photo_upscale_manifest.json"
    target.write_text(json.dumps(report,indent=2,ensure_ascii=False),encoding="utf-8")
    print(json.dumps({"manifest":str(target),"completed":report["completed"],"failed":report["failed"]},indent=2),flush=True)
    if not paths or report["failed"]:
        raise SystemExit(2)


def transcribe(args):
    from faster_whisper import WhisperModel
    import av

    # faster-whisper 1.2.1 still passes metadata_errors to av.open(), but
    # PyAV 19 removed that keyword. Apply a process-local compatibility shim
    # (this CLI process exits after the transcription batch; no package change).
    try:
        av_major = int(str(av.__version__).split(".", 1)[0])
    except (AttributeError, ValueError):
        av_major = 0
    if av_major >= 19:
        _av_open_original = av.open
        def _av_open_compatible(file, *open_args, **open_kwargs):
            open_kwargs.pop("metadata_errors", None)
            open_kwargs.pop("metadata_encoding", None)
            return _av_open_original(file, *open_args, **open_kwargs)
        av.open = _av_open_compatible

    source = Path(args.source).resolve()
    if not inside(source):
        raise ValueError("Source must be inside C:\\davinci ai.")
    if not source.is_dir():
        raise ValueError("Source folder does not exist.")
    extensions = VIDEO_EXT | {".mp3", ".wav", ".m4a", ".aac", ".flac", ".ogg", ".opus"}
    paths = sorted((x for x in source.rglob("*") if x.is_file() and x.suffix.lower() in extensions
                    and "_StudioEngine" not in x.parts and not any(y.startswith(".") for y in x.relative_to(ROOT).parts)),
                   key=lambda x: str(x).lower())
    if not paths:
        raise RuntimeError("No supported video/audio sources found.")
    if args.limit > 0:
        paths = paths[:args.limit]
    threads = min(8, max(2, (os.cpu_count() or 4) // 2))
    print(f"Loading cached faster-whisper {args.model} on CPU int8 ({threads} threads; offline-only)", flush=True)
    # Never trigger an implicit Hugging Face download from a Studio action.
    # The selected model must already exist in the local cache.
    model = WhisperModel(args.model, device="cpu", compute_type="int8",
                         cpu_threads=threads, num_workers=1, local_files_only=True)
    output = WORK / "transcripts" / nowstamp()
    output.mkdir(parents=True, exist_ok=True)
    results = []
    for index, path in enumerate(paths, 1):
        try:
            segments, info = model.transcribe(str(path), beam_size=5, vad_filter=True,
                                               word_timestamps=True,
                                               language=None if args.language == "auto" else args.language)
            rows = []
            for segment in segments:
                words = []
                for word in (segment.words or []):
                    words.append({"start_s": round(float(word.start), 3),
                                  "end_s": round(float(word.end), 3),
                                  "word": word.word,
                                  "probability": round(float(word.probability), 4)})
                rows.append({"start_s": round(float(segment.start), 3),
                             "end_s": round(float(segment.end), 3),
                             "text": segment.text.strip(),
                             "words": words,
                             "no_speech_probability": round(float(segment.no_speech_prob), 4)})
            results.append({"source": str(path), "language": info.language,
                            "language_probability": round(float(info.language_probability), 4),
                            "duration_s": round(float(info.duration), 3),
                            "segments": rows, "status": "complete"})
            print(f"[{index}/{len(paths)}] {path.name}: {len(rows)} transcript segments", flush=True)
        except Exception as exc:
            results.append({"source": str(path), "status": "error",
                            "error": f"{type(exc).__name__}: {exc}"})
            print(f"[{index}/{len(paths)}] {path.name}: ERROR {exc}", flush=True)
    target = output / "transcripts.json"
    target.write_text(json.dumps({"created_at": datetime.now().isoformat(timespec="seconds"),
                                  "model": args.model, "device": "cpu", "compute_type": "int8",
                                  "language_requested": args.language, "files": results}, indent=2,
                                 ensure_ascii=False), encoding="utf-8")
    completed = sum(x.get("status") == "complete" for x in results)
    errors = sum(x.get("status") == "error" for x in results)
    print(json.dumps({"path": str(target), "files": len(results),
                      "completed": completed, "errors": errors}, indent=2), flush=True)
    if errors:
        raise SystemExit(2)

def main():
    p=argparse.ArgumentParser(description="Non-destructive local video/photo studio pipeline")
    sub=p.add_subparsers(dest="command",required=True)
    a=sub.add_parser("analyze"); a.add_argument("--source",required=True); a.add_argument("--hash",action="store_true"); a.add_argument("--max-scenes-per-video",type=int,default=12); a.set_defaults(func=analyse)
    v=sub.add_parser("vision"); v.add_argument("--model",default="qwen3.5:4b"); v.add_argument("--max-scenes",type=int,default=80); v.set_defaults(func=describe)
    e=sub.add_parser("edl"); e.add_argument("--seconds",type=float,default=180); e.set_defaults(func=build_edl)
    q=sub.add_parser("qc"); q.add_argument("--source",required=True); q.add_argument("--deep",action="store_true"); q.set_defaults(func=qc)
    t=sub.add_parser("transcribe"); t.add_argument("--source",required=True); t.add_argument("--model",default="base"); t.add_argument("--language",default="auto"); t.add_argument("--limit",type=int,default=0); t.set_defaults(func=transcribe)
    u=sub.add_parser("upscale"); u.add_argument("--source",required=True); u.add_argument("--limit",type=int,default=6); u.add_argument("--scale",type=int,choices=[2,3,4],default=2); u.add_argument("--gpu",type=int,default=1); u.set_defaults(func=photo_upscale)
    args=p.parse_args(); args.func(args)
if __name__=="__main__":
    try: main()
    except Exception as exc:
        print(f"ERROR: {type(exc).__name__}: {exc}",file=sys.stderr,flush=True); raise
