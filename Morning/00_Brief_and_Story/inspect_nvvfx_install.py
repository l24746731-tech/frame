from pathlib import Path
p=Path(r'C:\davinci ai\_VideoProductionStudio\_StudioEngine\ComfyUI\.venv\Lib\site-packages\nvvfx')
for f in p.rglob('*.py'):
 s=f.read_text(encoding='utf-8',errors='ignore')
 if 'NV_VIDEO_EFFECTS_PATH' in s or 'videofx' in s.lower() or 'NvVFX_CreateEffect' in s:
  print('\nFILE',f)
  for i,line in enumerate(s.splitlines(),1):
   if any(k in line.lower() for k in ['nv_video_effects_path','videofx','nvvfx.dll','nvcvimage.dll','loadlibrary']):print(i,line[:500])
print('\nDLL FILES')
for f in p.rglob('*.dll'):print(f, f.stat().st_size)