import subprocess,json,shutil,hashlib,traceback,time
from pathlib import Path
root=Path(r"C:\davinci ai\_VideoProductionStudio\Morning")
source=Path(r"C:\davinci ai\IMG_3045.MOV")
outdir=root/"10_Cinematic_Studio_V3"/"02_VFX_Assets"/"Hyperlapse"
outdir.mkdir(parents=True,exist_ok=True)
out=outdir/"V3_Monsoon_Road_Hyperlapse_4x_Stabilized.mp4"
ff=r"C:\Users\AMITH REDDY YANALA\AppData\Local\Microsoft\WinGet\Links\ffmpeg.exe"
fp=r"C:\Users\AMITH REDDY YANALA\AppData\Local\Microsoft\WinGet\Links\ffprobe.exe"
report={"source":str(source),"source_range":{"start_seconds":86.0,"duration_seconds":24.0},"method":"FFmpeg deshake + 4x speedup + Rec.709 HLG tone-map","output":str(out)}
def run(cmd,timeout=900):
 return subprocess.run(cmd,capture_output=True,text=True,encoding="utf-8",errors="replace",timeout=timeout)
if not source.exists():raise FileNotFoundError(source)
vf=("zscale=transferin=arib-std-b67:primariesin=bt2020:matrixin=bt2020nc:rangein=tv:transfer=linear:npl=203,"
    "format=gbrpf32le,zscale=primaries=bt709,tonemap=hable:desat=2,"
    "zscale=transfer=bt709:primaries=bt709:matrix=bt709:range=tv,format=yuv420p,"
    "deshake=rx=16:ry=16:blocksize=8:contrast=125:search=exhaustive:edge=mirror,"
    "setpts=0.25*(PTS-STARTPTS),fps=24,scale=1920:1080:force_original_aspect_ratio=increase,crop=1920:1080,"
    "eq=contrast=1.055:saturation=1.05,vignette=PI/8,setsar=1")
cmd=[ff,"-hide_banner","-loglevel","warning","-ss","86","-i",str(source),"-t","24","-an","-vf",vf,
     "-c:v","libx264","-preset","veryfast","-crf","18","-pix_fmt","yuv420p","-r","24",
     "-color_primaries","bt709","-color_trc","bt709","-colorspace","bt709","-movflags","+faststart","-y",str(out)]
p=run(cmd,timeout=1200)
report["render_exit"]=p.returncode;report["stderr"]=p.stderr[-5000:]
if p.returncode!=0 or not out.exists():raise RuntimeError("Hyperlapse render failed: "+p.stderr[-3000:])
q=run([fp,"-v","error","-show_entries","format=duration,size:stream=codec_type,codec_name,width,height,avg_frame_rate,color_primaries,color_transfer,color_space","-of","json",str(out)],90)
if q.returncode:raise RuntimeError(q.stderr)
report["probe"]=json.loads(q.stdout)
dec=run([ff,"-hide_banner","-v","error","-i",str(out),"-f","null","-"],900)
report["full_decode_pass"]=dec.returncode==0 and not dec.stderr.strip()
report["decode_error"]=dec.stderr[-1000:]
report["bytes"]=out.stat().st_size
report["sha256"]=hashlib.sha256(out.read_bytes()).hexdigest()
report["completed_at"]=time.strftime("%Y-%m-%dT%H:%M:%S")
(rep:=outdir/"V3_Monsoon_Road_Hyperlapse_4x_Stabilized.json").write_text(json.dumps(report,indent=2,ensure_ascii=False),encoding="utf-8")
print(json.dumps(report,indent=2,ensure_ascii=False))
if not report["full_decode_pass"]:raise RuntimeError("Hyperlapse failed full decode")
