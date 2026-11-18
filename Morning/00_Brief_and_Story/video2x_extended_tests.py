import json,subprocess,time
from pathlib import Path
root=Path(r"C:\davinci ai\_VideoProductionStudio")
tools=Path(r"C:\Tools\Obscura\VideoProductionStudio\tools\video2x-6.4.0")
exe=tools/"video2x.exe"
models=tools/"models"
morning=root/"Morning"
src=root/"_StudioEngine"/"ComfyUI"/"input"/"Morning_RIFE_Test_Source.mp4"
src_master=morning/"09_Exports"/"FFmpeg_StudioEngine"/"Longform_16x9"/"03_Monsoon_Miles.mp4"
interp=morning/"05_VFX_and_Generative"/"Frame_Generated"/"Video2X_RIFE_2x_60fps.mp4"
outdir=morning/"05_VFX_and_Generative"/"Frame_Generated"
report=morning/"12_Reports"/"video2x_extended_tests.json"
ffmpeg=r"C:\Users\AMITH REDDY YANALA\AppData\Local\Microsoft\WinGet\Links\ffmpeg.exe"
ffprobe=r"C:\Users\AMITH REDDY YANALA\AppData\Local\Microsoft\WinGet\Links\ffprobe.exe"
def probe(p):
 q=subprocess.run([ffprobe,"-v","error","-show_entries","format=duration,size:stream=codec_type,codec_name,width,height,avg_frame_rate,sample_rate,channels","-of","json",str(p)],capture_output=True,text=True,timeout=45)
 if q.returncode:raise RuntimeError(q.stderr)
 return json.loads(q.stdout)
def run(cmd,timeout=600):
 p=subprocess.run(cmd,capture_output=True,text=True,encoding="utf-8",errors="replace",timeout=timeout)
 return {"exit":p.returncode,"stdout":p.stdout[-2500:],"stderr":p.stderr[-2500:]}
state={"models_dir":str(models),"models":[{"name":str(p.relative_to(models)),"bytes":p.stat().st_size} for p in models.rglob("*") if p.is_file()],"start":time.strftime("%Y-%m-%dT%H:%M:%S")}
# Produce a slow-motion companion from Video2X's RIFE 60fps output, slowed to 30fps with matching half-speed source audio.
slow=outdir/"Video2X_RIFE_SlowMotion_2x.mp4"
cmd=[ffmpeg,"-hide_banner","-loglevel","error","-i",str(interp),"-ss","12","-t","4","-i",str(src_master),
 "-filter_complex","[0:v]setpts=2.0*PTS[v];[1:a]atempo=0.5[a]",
 "-map","[v]","-map","[a]","-r","30","-fps_mode","cfr","-c:v","libx264","-preset","fast","-crf","17","-pix_fmt","yuv420p","-c:a","aac","-b:a","192k","-shortest","-movflags","+faststart","-y",str(slow)]
state["video2x_slowmotion_command"]=run(cmd,240)
if slow.exists():
 state["video2x_slowmotion_output"]=str(slow);state["video2x_slowmotion_probe"]=probe(slow)
 dec=run([ffmpeg,"-hide_banner","-v","error","-i",str(slow),"-f","null","-"],180)
 state["video2x_slowmotion_decode"]=dec
# Independent 2x RealESRGAN upscale 1280x720 -> 2560x1440.
up=outdir/"Video2X_RealESRGAN_2x_1440p.mp4"
ucmd=[str(exe),"-i",str(src),"-o",str(up),"-s","2","-p","realesrgan","--realesrgan-model","realesrgan-plus","-d","1","-c","libx264","-e","crf=17","-e","preset=fast"]
state["realesrgan_model_candidates"]=[p.name for p in models.rglob("*") if p.is_file() and ("realesrgan" in p.name.lower() or "realesrgan" in str(p.parent).lower())]
if state["realesrgan_model_candidates"]:
 state["video2x_realesrgan_command"]=run(ucmd,600)
 if up.exists():
  state["video2x_realesrgan_output"]=str(up);state["video2x_realesrgan_probe"]=probe(up)
  state["video2x_realesrgan_decode"]=run([ffmpeg,"-hide_banner","-v","error","-i",str(up),"-f","null","-"],240)
 else:
  state["video2x_realesrgan_status"]="process ended without output"
else:
 state["video2x_realesrgan_status"]="model files not packaged; do not assume upscaling works"
# Interpret Video2X's exit crash as a process error only; a completed output with valid probe/decode is separately counted.
try:
 old=json.loads((morning/"12_Reports"/"video2x_rife_test.json").read_text(encoding="utf-8-sig"))
 state["video2x_rife_first_test"]={"exit_code":old.get("exit_code"),"output_exists":Path(old["output"]).exists(),"probe":old.get("probe"),"decode_pass":old.get("decode",{}).get("returncode")==0,"processing_logged_successfully":"Video processed successfully" in old.get("stdout","")}
except Exception as e:state["previous_test_read_error"]=repr(e)
state["completed"]=time.strftime("%Y-%m-%dT%H:%M:%S")
report.write_text(json.dumps(state,indent=2),encoding="utf-8")
print(json.dumps(state,indent=2,ensure_ascii=False)[:24000])
