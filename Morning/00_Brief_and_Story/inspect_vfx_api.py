import json,urllib.request
base='http://127.0.0.1:8188/object_info/'
for n in ['VHS_LoadVideoFFmpeg','VHS_LoadVideo','VHS_VideoInfo','VHS_VideoCombine','RTXVideoFrameGeneration']:
 try:
  with urllib.request.urlopen(base+n,timeout=15) as r:d=json.load(r).get(n,{})
  print('\n###',n,'ORDER',d.get('input_order'))
  for grp in ('required','optional'):
   for k,v in d.get('input',{}).get(grp,{}).items(): print(grp,k,repr(v)[:2200])
 except Exception as e:print('ERR',n,e)
wf=r'C:\davinci ai\_VideoProductionStudio\_StudioEngine\ComfyUI\custom_nodes\ComfyUI_Nvidia_VFX_Nodes\example_workflows\rtx_video_frame_generation.json'
d=json.load(open(wf,encoding='utf-8'))
print('\nWORKFLOW_NODE_TYPES')
for n in d.get('nodes',[]):
 if 'RTXVideoFrameGeneration' in n.get('type','') or 'LoadVideo' in n.get('type','') or 'VideoCombine' in n.get('type',''): print(n.get('id'),n.get('type'),'widgets',n.get('widgets_values'),'inputs',n.get('inputs'))
