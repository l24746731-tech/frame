import json,urllib.request
names=['VHS_VideoCombine','RTXVideoFrameGeneration','LoadVideo','GetVideoComponents']
out={}
for n in names:
 with urllib.request.urlopen('http://127.0.0.1:8188/object_info/'+n,timeout=15) as r: d=json.load(r)
 out[n]=d.get(n,d)
p=r'C:\davinci ai\_VideoProductionStudio\Morning\12_Reports\comfy_vfx_node_schemas_plus_vhs.json'
open(p,'w',encoding='utf-8').write(json.dumps(out,indent=2))
for n,d in out.items(): print('\n###',n, '\n',json.dumps(d.get('input',{}),indent=2)[:15000])