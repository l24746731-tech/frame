import subprocess,json,av,os
p=r'C:\davinci ai\_VideoProductionStudio\_StudioEngine\ComfyUI\input\Morning_SlowMo_Source.mp4'
ffprobe=r'C:\Users\AMITH REDDY YANALA\AppData\Local\Microsoft\WinGet\Links\ffprobe.exe'
print('EXISTS',os.path.exists(p),'SIZE',os.path.getsize(p) if os.path.exists(p) else 0)
r=subprocess.run([ffprobe,'-v','error','-show_format','-show_streams','-of','json',p],capture_output=True,text=True)
print('FFPROBE_RC',r.returncode,'ERROR',r.stderr[:1000],'JSON',r.stdout[:4000])
try:
 c=av.open(p); print('AV_STREAMS',[(s.type,s.codec_context.name,s.frames,s.duration,s.time_base) for s in c.streams]); c.close()
except Exception as e: print('AV_ERROR',repr(e))