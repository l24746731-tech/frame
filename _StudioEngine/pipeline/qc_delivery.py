from __future__ import annotations
import argparse,json,subprocess
from pathlib import Path

FFPROBE=r"C:\Users\AMITH REDDY YANALA\AppData\Local\Microsoft\WinGet\Links\ffprobe.exe"
FFMPEG=r"C:\Users\AMITH REDDY YANALA\AppData\Local\Microsoft\WinGet\Links\ffmpeg.exe"

def run(args,timeout=180):
    p=subprocess.run(args,capture_output=True,text=True,encoding="utf-8",errors="replace",timeout=timeout)
    return p

def inspect(path):
    p=run([FFPROBE,"-v","error","-show_streams","-show_format","-of","json",str(path)])
    if p.returncode: return {"path":str(path),"ok":False,"error":p.stderr[-1200:]}
    d=json.loads(p.stdout); v=next((x for x in d.get("streams",[]) if x.get("codec_type")=="video"),{})
    a=next((x for x in d.get("streams",[]) if x.get("codec_type")=="audio"),{})
    f=d.get("format",{}); dur=float(f.get("duration") or 0)
    problems=[]
    if not v: problems.append("missing video stream")
    if not a: problems.append("missing audio stream")
    if dur<=0: problems.append("zero/unknown duration")
    if v.get("codec_name") not in ("h264","hevc","prores","av1"): problems.append("unusual video codec")
    # Black-frame and silence scans are non-destructive QC diagnostics.
    black=run([FFMPEG,"-hide_banner","-i",str(path),"-vf","blackdetect=d=1.0:pix_th=0.10","-an","-f","null","-"],timeout=900)
    silence=run([FFMPEG,"-hide_banner","-i",str(path),"-af","silencedetect=n=-45dB:d=2.0","-vn","-f","null","-"],timeout=900)
    black_events=[x.strip() for x in black.stderr.splitlines() if "black_start:" in x]
    silence_events=[x.strip() for x in silence.stderr.splitlines() if "silence_start:" in x]
    return {"path":str(path),"duration_s":round(dur,3),"width":v.get("width"),"height":v.get("height"),
      "fps":v.get("avg_frame_rate"),"video_codec":v.get("codec_name"),"audio_codec":a.get("codec_name"),
      "sample_rate":a.get("sample_rate"),"audio_channels":a.get("channels"),
      "black_events":black_events,"silence_events":silence_events,"problems":problems,"ok":not problems}

def main():
    ap=argparse.ArgumentParser()
    ap.add_argument("folder")
    args=ap.parse_args()
    folder=Path(args.folder).resolve()
    files=sorted(folder.rglob("*.mp4"))
    rows=[]
    for i,p in enumerate(files,1):
        try: row=inspect(p)
        except Exception as e: row={"path":str(p),"ok":False,"error":str(e)}
        rows.append(row);print(f"[{i}/{len(files)}] {p.name} {'PASS' if row.get('ok') else 'FAIL'}",flush=True)
    report={"folder":str(folder),"count":len(rows),"passed":sum(r.get("ok",False) for r in rows),"files":rows}
    dest=folder/"QC_REPORT.json";dest.write_text(json.dumps(report,indent=2),encoding="utf-8")
    print("QC_REPORT",dest,flush=True)

if __name__=="__main__":main()
