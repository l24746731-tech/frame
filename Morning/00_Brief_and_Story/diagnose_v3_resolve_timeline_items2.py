import os,sys,json,traceback
from pathlib import Path
api=Path(r"C:\ProgramData\Blackmagic Design\DaVinci Resolve\Support\Developer\Scripting\Modules")
os.environ["RESOLVE_SCRIPT_LIB"]=r"C:\Program Files\Blackmagic Design\DaVinci Resolve\fusionscript.dll"
if str(api) not in sys.path:sys.path.insert(0,str(api))
out={}
try:
 import DaVinciResolveScript as dvr
 r=dvr.scriptapp("Resolve");pm=r.GetProjectManager()
 p=pm.LoadProject("Morning_V3_Directors_Cut_20261117")
 out["project_loaded"]=bool(p)
 out["timeline_count"]=p.GetTimelineCount()
 out["timelines"]=[]
 for i in range(1,p.GetTimelineCount()+1):
  t=p.GetTimelineByIndex(i)
  row={"index":i,"name":t.GetName(),"duration_frames":t.GetEndFrame()}
  for typ in ("video","audio"):
   try:
    n=t.GetTrackCount(typ);row[typ+"_track_count"]=n;row[typ+"_tracks"]=[]
    for tr in range(1,n+1):
     items=t.GetItemListInTrack(typ,tr) or []
     row[typ+"_tracks"].append([{"name":x.GetName(),"start":x.GetStart(),"end":x.GetEnd(),"duration":x.GetDuration()} for x in items])
   except Exception as e:row[typ+"_error"]=repr(e)
  out["timelines"].append(row)
except Exception as e:out["error"]=repr(e);out["traceback"]=traceback.format_exc()
path=Path(r"C:\davinci ai\_VideoProductionStudio\Morning\10_Cinematic_Studio_V3\06_Reports\resolve_timeline_readback_diagnostic.json")
path.write_text(json.dumps(out,indent=2,ensure_ascii=False),encoding="utf-8")
print(json.dumps(out,indent=2,ensure_ascii=False)[:18000])
