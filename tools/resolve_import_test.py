import sys,json,traceback,os
sys.path.append(r"C:\ProgramData\Blackmagic Design\DaVinci Resolve\Support\Developer\Scripting\Modules")
import DaVinciResolveScript as bmd
out={}
try:
 r=bmd.scriptapp("Resolve"); pm=r.GetProjectManager(); before=pm.GetCurrentProject()
 out["version"]=r.GetVersionString(); out["before"]=before.GetName() if before else None
 name="GM_TravelStudio_ImportTest"
 p=pm.CreateProject(name)
 out["create_return"]=str(p); p=pm.GetCurrentProject(); out["current_after"]=p.GetName() if p else None
 if p:
  mp=p.GetMediaPool()
  xml=r"C:\davinci ai\_VideoProductionStudio\05_MakeMyClip\smoke\smoke.xmeml"
  res=mp.ImportTimelineFromFile(xml)
  out["import_return"]=str(res)
  out["timeline_count"]=p.GetTimelineCount()
  if p.GetTimelineCount():
   t=p.GetTimelineByIndex(1); out["timeline_name"]=t.GetName(); out["duration_frames"]=t.GetEndFrame()-t.GetStartFrame()
  out["save"]=pm.SaveProject()
  out["export"]=pm.ExportProject(name,r"C:\davinci ai\_VideoProductionStudio\03_DaVinci_Resolve\GM_TravelStudio_ImportTest.drp")
except Exception as e: out["error"]=str(e); out["trace"]=traceback.format_exc()
path=r"C:\davinci ai\_VideoProductionStudio\03_DaVinci_Resolve\import_test_result.json"
open(path,"w",encoding="utf-8").write(json.dumps(out,indent=2))
print(json.dumps(out,indent=2))
