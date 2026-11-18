import json, subprocess, re, shutil, csv, time, math
from pathlib import Path
from PIL import Image, ImageDraw

base=Path(r"C:\davinci ai\_VideoProductionStudio\Morning")
export=base/"09_Exports"/"FFmpeg_StudioEngine"
report_dir=base/"12_Reports"; review=base/"11_Comparison_and_Review"
report_dir.mkdir(exist_ok=True); review.mkdir(exist_ok=True)
ffmpeg=shutil.which("ffmpeg") or r"C:\Users\AMITH REDDY YANALA\AppData\Local\Microsoft\WinGet\Links\ffmpeg.exe"
ffprobe=shutil.which("ffprobe") or r"C:\Users\AMITH REDDY YANALA\AppData\Local\Microsoft\WinGet\Links\ffprobe.exe"
videos=sorted(export.rglob("*.mp4"))
results=[]
frames=[]
for idx,f in enumerate(videos,1):
    item={"file":f.name,"path":str(f),"bytes":f.stat().st_size,"folder":f.parent.name}
    try:
        p=subprocess.run([ffprobe,"-v","error","-show_entries","format=duration,format_name:stream=codec_type,codec_name,width,height,avg_frame_rate,pix_fmt,sample_rate,channels,channel_layout,color_primaries,color_transfer,color_space","-of","json",str(f)],capture_output=True,text=True,timeout=90)
        if p.returncode: raise RuntimeError(p.stderr[:1000])
        meta=json.loads(p.stdout); item["format"]=meta.get("format",{})
        streams=meta.get("streams",[])
        v=next((x for x in streams if x.get("codec_type")=="video"),{})
        a=next((x for x in streams if x.get("codec_type")=="audio"),None)
        item["video"]=v; item["audio"]=a
        item["duration_s"]=float(meta.get("format",{}).get("duration",0))
        item["has_audio"]=a is not None
        item["decode_ok"]=False
        dec=subprocess.run([ffmpeg,"-hide_banner","-v","error","-i",str(f),"-f","null","-"],capture_output=True,text=True,timeout=max(180,int(item["duration_s"]*5)))
        item["decode_ok"]=dec.returncode==0 and not dec.stderr.strip()
        item["decode_error"]=dec.stderr[:1000] if dec.returncode or dec.stderr.strip() else None
        # Find sustained black intervals and sustained digital silence.
        qc=subprocess.run([ffmpeg,"-hide_banner","-nostats","-i",str(f),"-vf","blackdetect=d=2:pix_th=0.10","-af","silencedetect=noise=-50dB:d=2","-f","null","-"],capture_output=True,text=True,timeout=max(180,int(item["duration_s"]*5)))
        log=qc.stderr
        item["black_intervals"]=re.findall(r"black_start:([0-9.]+) black_end:([0-9.]+) black_duration:([0-9.]+)",log)
        item["silence_intervals"]=re.findall(r"silence_start:([0-9.]+)|silence_end:([0-9.]+) \| silence_duration:([0-9.]+)",log)
        item["analysis_exit_code"]=qc.returncode
        item["flags"]=[]
        if item["bytes"]<500000: item["flags"].append("suspiciously_small")
        if not item["has_audio"]: item["flags"].append("no_audio_stream")
        if not item["decode_ok"]: item["flags"].append("decode_error")
        if item["duration_s"]<10: item["flags"].append("shorter_than_10s")
        if item["black_intervals"]: item["flags"].append("sustained_black_detected_review")
        if item["silence_intervals"]: item["flags"].append("sustained_silence_detected_review")
        # Four frames at evenly spaced points; used for human visual review, not a substitute for playback.
        frame_paths=[]
        for j,frac in enumerate((0.12,0.38,0.64,0.88),1):
            t=max(0.05,item["duration_s"]*frac)
            jpg=review/f"{f.stem}_f{j}.jpg"
            snap=subprocess.run([ffmpeg,"-hide_banner","-loglevel","error","-ss",str(t),"-i",str(f),"-frames:v","1","-vf","scale=480:270:force_original_aspect_ratio=decrease,pad=480:270:(ow-iw)/2:(oh-ih)/2","-q:v","4","-y",str(jpg)],capture_output=True,text=True,timeout=60)
            if snap.returncode==0 and jpg.exists():
                frame_paths.append(str(jpg)); frames.append((jpg,f.name,f"{t:.1f}s"))
        item["review_frames"]=frame_paths
    except Exception as e:
        item["flags"]=["qc_exception"]; item["error"]=repr(e)
    results.append(item)
    print(f"[{idx}/{len(videos)}] {f.name} duration={item.get('duration_s')} decode={item.get('decode_ok')} flags={item.get('flags')}",flush=True)

# Contact sheet, one row per deliverable, 4 samples.
cols=4; cellw=490; cellh=300
sheet=Image.new("RGB",(cols*cellw,max(1,len(videos))*cellh),(18,20,24))
draw=ImageDraw.Draw(sheet)
for ri,item in enumerate(results):
    draw.text((ri//100,ri*cellh+2),item["file"],fill=(255,255,255))
    for ci,fp in enumerate(item.get("review_frames",[])[:4]):
        im=Image.open(fp).convert("RGB"); im.thumbnail((480,270))
        x=ci*cellw+5; y=ri*cellh+25
        sheet.paste(im,(x,y))
        draw.text((x+5,y+250),f"sample {ci+1}",fill=(255,255,255))
sheet.save(review/"video_contact_sheet_4frames.jpg",quality=90)
(report_dir/"v2_full_qc.json").write_text(json.dumps(results,indent=2),encoding="utf-8")
with (report_dir/"v2_full_qc.csv").open("w",newline="",encoding="utf-8-sig") as h:
    w=csv.writer(h); w.writerow(["file","folder","duration_s","bytes","width","height","fps","video_codec","pixel_format","audio_codec","sample_rate","channels","decode_ok","black_intervals","silence_intervals","flags"])
    for x in results:
        v=x.get("video") or {}; a=x.get("audio") or {}
        w.writerow([x["file"],x["folder"],x.get("duration_s"),x["bytes"],v.get("width"),v.get("height"),v.get("avg_frame_rate"),v.get("codec_name"),v.get("pix_fmt"),a.get("codec_name"),a.get("sample_rate"),a.get("channels"),x.get("decode_ok"),x.get("black_intervals"),x.get("silence_intervals"),";".join(x.get("flags",[]))])
summary={
 "videos_found":len(videos),
 "video_count_by_folder":{d:len(list((export/d).glob("*.mp4"))) for d in ("Longform_16x9","Shorts_9x16")},
 "decode_pass":sum(bool(x.get("decode_ok")) for x in results),
 "audio_streams":sum(bool(x.get("has_audio")) for x in results),
 "flagged":sum(bool(x.get("flags")) for x in results),
 "total_duration_s":round(sum(x.get("duration_s",0) for x in results),2),
 "total_bytes":sum(x["bytes"] for x in results),
 "completed_at":time.strftime("%Y-%m-%dT%H:%M:%S"),
 "contact_sheet":str(review/"video_contact_sheet_4frames.jpg")
}
(report_dir/"v2_full_qc_summary.json").write_text(json.dumps(summary,indent=2),encoding="utf-8")
print("QC_SUMMARY",json.dumps(summary),flush=True)
