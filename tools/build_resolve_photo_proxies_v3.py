from pathlib import Path
import importlib.util, subprocess, json, time
WORK=Path(r'C:\davinci ai\_VideoProductionStudio')
spec=importlib.util.spec_from_file_location('edits',WORK/'tools'/'render_travel_edits.py')
m=importlib.util.module_from_spec(spec); spec.loader.exec_module(m)
FF=r'C:\Users\AMITH REDDY YANALA\AppData\Local\Microsoft\WinGet\Links\ffmpeg.exe'
FP=r'C:\Users\AMITH REDDY YANALA\AppData\Local\Microsoft\WinGet\Links\ffprobe.exe'
OUT=WORK/'05_MakeMyClip'/'photo_proxies_v2'
items={}
for edit in m.EDITS:
  orientation='landscape' if edit['width']>edit['height'] else 'portrait'
  for seg in edit['segments']:
    if seg['kind']=='photo':
      stem=Path(seg['file']).stem
      src=m.PHOTO_DIR/(stem+'.jpg')
      if not src.exists():
        alt=m.PHOTO_DIR/(stem+' - Copy.jpg')
        if alt.exists(): src=alt
      if src.exists(): items[(stem,orientation)]=(src,orientation,int(edit['fps']))
print('Required project still proxies:',len(items),flush=True)
results=[]
for i,((stem,orientation),(src,_,fps)) in enumerate(items.items(),1):
  W,H=(1920,1080) if orientation=='landscape' else (1080,1920)
  dest=OUT/orientation/(stem+'.mp4'); dest.parent.mkdir(parents=True,exist_ok=True)
  valid=False
  if dest.exists() and dest.stat().st_size>50000:
    try:
      p=subprocess.run([FP,'-v','error','-show_entries','format=duration','-of','json',str(dest)],capture_output=True,text=True,timeout=20)
      valid=p.returncode==0 and float(json.loads(p.stdout)['format']['duration'])>=5.8
    except Exception: valid=False
  if valid:
    results.append(str(dest)); continue
  if orientation=='landscape':
    vf=(f'split=2[bg][fg];[bg]scale={W}:{H}:force_original_aspect_ratio=increase,crop={W}:{H},gblur=sigma=22,eq=brightness=-0.15:saturation=0.78[bb];[fg]scale={W-80}:{H-80}:force_original_aspect_ratio=decrease[ff];[bb][ff]overlay=(W-w)/2:(H-h)/2,setsar=1,fps={fps},format=yuv420p')
  else:
    vf=(f'split=2[bg][fg];[bg]scale={W}:{H}:force_original_aspect_ratio=increase,crop={W}:{H},gblur=sigma=26,eq=brightness=-0.16:saturation=0.75[bb];[fg]scale={W-44}:{H-80}:force_original_aspect_ratio=decrease[ff];[bb][ff]overlay=(W-w)/2:(H-h)/2,setsar=1,fps={fps},format=yuv420p')
  cmd=[FF,'-y','-hide_banner','-loglevel','error','-loop','1','-framerate',str(fps),'-t','6.0','-i',str(src),'-vf',vf,'-an','-c:v','h264_nvenc','-preset','p4','-cq','25','-b:v','0','-pix_fmt','yuv420p','-movflags','+faststart',str(dest)]
  p=subprocess.run(cmd,capture_output=True,text=True,timeout=300)
  if p.returncode:
    cmd[cmd.index('-c:v')+1]='libx264'; pos=cmd.index('-preset')+1; cmd[pos]='ultrafast'; pos=cmd.index('-cq'); cmd[pos:pos+3]=['-crf','24']
    p=subprocess.run(cmd,capture_output=True,text=True,timeout=480)
  if p.returncode or not dest.exists() or dest.stat().st_size<50000:
    print('ERROR',stem,orientation,(p.stderr or '')[-400:],flush=True); continue
  results.append(str(dest)); print(f'PROXY {i}/{len(items)} {orientation} {stem}',flush=True)
manifest=OUT/'project_manifest.json'; manifest.write_text(json.dumps(results,indent=2),encoding='utf-8')
print('PROXY_BATCH_DONE',len(results),'/',len(items),flush=True)
