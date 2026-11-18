import json, urllib.request
base='http://127.0.0.1:8188/object_info/'
names=['LoadVideo','GetVideoComponents','RTXVideoFrameGeneration','CreateVideo','SaveVideo']
out={}
for name in names:
 try:
  with urllib.request.urlopen(base+name,timeout=15) as r: d=json.load(r)
  out[name]=d.get(name,d)
 except Exception as e: out[name]={'error':repr(e)}
p=r'C:\davinci ai\_VideoProductionStudio\Morning\12_Reports\comfy_vfx_node_schemas.json'
open(p,'w',encoding='utf-8').write(json.dumps(out,indent=2))
for name,data in out.items():
 print('\n###',name)
 print(json.dumps(data.get('input',{}),indent=2)[:8000])
 print('OUTPUT',data.get('output_name'),data.get('output'))