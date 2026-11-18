from pathlib import Path
import json, math, subprocess, sys
ROOT=Path(r'C:\davinci ai\_VideoProductionStudio')
PLAN=json.loads((ROOT/'edit_plan.json').read_text(encoding='utf-8'))
FF=r'C:\Users\AMITH REDDY YANALA\AppData\Local\Microsoft\WinGet\Links\ffmpeg.exe'
OUT=ROOT/'03_DaVinci_Resolve'/'music_beds'; OUT.mkdir(parents=True,exist_ok=True)
for e in PLAN:
    src=ROOT/'02_Audio'/(e['music']+'.mp3')
    if not src.exists():
        print('MISSING_MUSIC',e['id'],src,flush=True); continue
    dest=OUT/(e['id']+'.m4a')
    # Derive exact duration from the rendered MP4 so the Resolve bed lines up with the approved master.
    folder='Long_Films' if e['type']=='long' else 'Shorts'
    video=ROOT/'06_Exports'/folder/(e['id']+'.mp4')
    probe=subprocess.run([r'C:\Users\AMITH REDDY YANALA\AppData\Local\Microsoft\WinGet\Links\ffprobe.exe','-v','error','-show_entries','format=duration','-of','default=nw=1:nk=1',str(video)],capture_output=True,text=True)
    if probe.returncode or not probe.stdout.strip(): print('MISSING_VIDEO',e['id'],flush=True); continue
    duration=float(probe.stdout.strip())
    vol=float(e.get('music_volume',0.6)); db=20*math.log10(max(vol,0.001))
    fade_out=max(0.5,duration-3.0)
    af=f'volume={db:.2f}dB,afade=t=in:st=0:d=1.5,afade=t=out:st={fade_out:.3f}:d={min(3.0,duration/3):.3f}'
    cmd=[FF,'-y','-hide_banner','-loglevel','error','-stream_loop','-1','-i',str(src),'-t',f'{duration:.3f}','-vn','-af',af,'-c:a','aac','-b:a','192k','-ar','48000','-ac','2','-movflags','+faststart',str(dest)]
    p=subprocess.run(cmd,capture_output=True,text=True,timeout=240)
    if p.returncode: print('AUDIO_ERROR',e['id'],p.stderr[-500:],flush=True)
    else: print('MUSIC_BED',e['id'],f'{duration:.2f}s',f'{vol:.2f}',flush=True)
print('MUSIC_BEDS_BATCH_DONE',flush=True)
