import json
for path,names in [(r'C:\davinci ai\_VideoProductionStudio\Morning\12_Reports\comfy_vfx_node_schemas.json',['RTXVideoFrameGeneration','CreateVideo','SaveVideo']),(r'C:\davinci ai\_VideoProductionStudio\Morning\12_Reports\comfy_vfx_node_schemas_plus_vhs.json',['VHS_VideoCombine'])]:
 d=json.load(open(path,encoding='utf-8'))
 for n in names:
  if n not in d: continue
  x=d[n]
  print('\n###',n,'INPUT_ORDER',x.get('input_order'))
  inp=x.get('input',{})
  for k,v in inp.get('required',{}).items(): print('REQ',k, v[:2] if isinstance(v,list) else v)
  for k,v in inp.get('optional',{}).items(): print('OPT',k,v[:2] if isinstance(v,list) else v)