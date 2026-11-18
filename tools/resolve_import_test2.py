import sys,json,time,traceback,os
sys.path.append(r"C:\ProgramData\Blackmagic Design\DaVinci Resolve\Support\Developer\Scripting\Modules")
import DaVinciResolveScript as bmd
out={}
try:
 r=bmd.scriptapp("Resolve"); pm=r.GetProjectManager(); p=pm.GetCurrentProject()
 out["version"]=r.GetVersionString(); out["before"]=p.GetName() if p else None
 if p and p.GetTimelineCount()==0:
  out["rename"]=p.SetName("Guwahati_Meghalaya_Edit_Suite")
  out["name_after"]=p.GetName()
  out["save_before_import"]=pm.SaveProject()
  mp=p.GetMediaPool()
  xml=r"C:\davinci ai\_VideoProductionStudio\05_MakeMyClip\smoke2\smoke2.fcpxml"
  out["xml_exists"]=os.path.exists(xml)
  out["import_fcpxml_return"]=str(mp.ImportTimelineFromFile(xml))
  time.sleep(3)
  out["timeline_count"]=p.GetTimelineCount()
  out["timelines"]=[]
  for i in range(1,p.GetTimelineCount()+1):
   t=p.GetTimelineByIndex(i)
   if t: out["timelines"].append({"name":t.GetName(),"start":t.GetStartFrame(),"end":t.GetEndFrame(),"fps":t.GetSetting("timelineFrameRate")})
  out["save_after_import"]=pm.SaveProject()
  out["export"]=pm.ExportProject(p.GetName(),r"C:\davinci ai\_VideoProductionStudio\03_DaVinci_Resolve\Guwahati_Meghalaya_Edit_Suite_test.drp")
except Exception as e: out["error"]=str(e); out["trace"]=traceback.format_exc()
open(r"C:\davinci ai\_VideoProductionStudio\03_DaVinci_Resolve\resolve_import_test2.json","w",encoding="utf-8").write(json.dumps(out,indent=2))
print(json.dumps(out,indent=2))
