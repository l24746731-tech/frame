from pathlib import Path
root=Path(r'C:\davinci ai\_VideoProductionStudio\_StudioEngine\ComfyUI\custom_nodes\ComfyUI_Nvidia_VFX_Nodes')
for p in root.rglob('*.py'):
 try:s=p.read_text(encoding='utf-8',errors='ignore')
 except:continue
 if 'RTXVideoFrameGeneration' in s:
  lines=s.splitlines(); hits=[i for i,x in enumerate(lines) if 'RTXVideoFrameGeneration' in x]
  print('FILE',p)
  for i in hits:
   print('\n'.join(f'{j+1}: {lines[j]}' for j in range(max(0,i-12),min(len(lines),i+100))))
wf=root/'example_workflows'/'rtx_video_frame_generation.json'
import json
d=json.loads(wf.read_text(encoding='utf-8'))
for n in d.get('nodes',[]):
 if n.get('type')=='RTXVideoFrameGeneration': print('NODE10',json.dumps(n,indent=2)[:12000])