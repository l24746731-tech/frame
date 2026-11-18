import json,shutil
from pathlib import Path
w=Path(r'C:\davinci ai\_VideoProductionStudio\05_MakeMyClip_v4\01_The_Way_to_the_Clouds')
s=w/'session.json'; shutil.copy2(s,w/'session_before_still_duration_patch.json')
data=json.loads(s.read_text(encoding='utf-8'))
n=0
for e in data.get('entries',[]):
 ref=e.get('result',{}).get('ref',{})
 p=ref.get('path','').lower()
 if p.endswith(('.jpg','.jpeg','.png','.heic')):
  ref['durationSec']=6.0
  n+=1
s.write_text(json.dumps(data,indent=2,ensure_ascii=False),encoding='utf-8')
print('patched still asset duration metadata:',n)
