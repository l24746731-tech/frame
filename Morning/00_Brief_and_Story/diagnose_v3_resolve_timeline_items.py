import os,sys,json,traceback
from pathlib import Path
from datetime import datetime
api=Path(r"C:\ProgramData\Blackmagic Design\DaVinci Resolve\Support\Developer\Scripting\Modules")
os.environ["RESOLVE_SCRIPT_LIB"]=r"C:\Program Files\Blackmagic Design\DaVinci Resolve\fusionscript.dll"
if str(api) not in sys.path:sys.path.insert(0,str(api))
out={"time":datetime.now().astimezone().isoformat()}
try:
 import DaVinciResolveScript as dvr
 r=dvr.scriptapp("Resolve")
 if not r:raise RuntimeError("Resolve not attached")
 pm=r.GetProjectManager()
 name="Morning_V3_Directors_Cut_20261117"
 p=pm.LoadProject(name)
 out["project_loaded"]=bool(p)
 if p:
  out["timeline_count"]=p.GetTimelineCount()
  out["timelines"]=[]
  for i,t in enumerate(p.GetTimelineList() or [],1):
   row={"index":i,"name":t.GetName(),"duration":t.GetEndFrame()}
   for typ in ("video","audio"):
    try:
     count=t.GetTrackCount(typ);row[typ+"_tracks"]=count
     row[typ+"_items"]=[]
     for ti in range(1,count+1):
      items=t.GetItemListInTrack(typ,ti) or []
      row[typ+"_items"].append([{"name":x.GetName(),"start":x.GetStart(),"end":x.GetEnd(),
       "duration":x.GetDuration(),"type":x.GetMediaPoolItem().GetClipProperty("Type") if x.GetMediaPoolItem() else None} for x in items])
    except Exception as e:row[typ+"_error"]=repr(e)
   out["timelines"].append(row)
except Exception as e:out.update({"error":repr(e),"traceback":traceback.format_exc()})
path=Path(r"C:\davinci ai\_VideoProductionStudio\Morning\10_Cinematic_Studio_V3\06_Reports\resolve_timeline_readback_diagnostic.json")
path.write_text(json.dumps(out,indent=2,ensure_ascii=False),encoding="utf-8")
print(json.dumps(out,indent=2,ensure_ascii=False)[:24000])
