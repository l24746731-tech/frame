import sys,json,time,traceback
sys.path.append(r"C:\ProgramData\Blackmagic Design\DaVinci Resolve\Support\Developer\Scripting\Modules")
import DaVinciResolveScript as bmd
out={}
try:
 r=bmd.scriptapp("Resolve"); pm=r.GetProjectManager(); p=pm.GetCurrentProject()
 out["version"]=r.GetVersionString()
 out["current_before"]=p.GetName() if p else None
 out["timeline_count_before"]=p.GetTimelineCount() if p else None
 mp=p.GetMediaPool() if p else None; root=mp.GetRootFolder() if mp else None
 out["root_clips_before"]=len(root.GetClipList() or []) if root else None
 out["root_subfolders_before"]=len(root.GetSubFolderList() or []) if root else None
 if p and p.GetTimelineCount()==0 and out["root_clips_before"]==0 and out["root_subfolders_before"]==0 and p.GetName()=="Untitled Project 2":
  out["closed_blank_project"]=pm.CloseProject(p)
  time.sleep(1)
  out["current_after_close"]=pm.GetCurrentProject().GetName() if pm.GetCurrentProject() else None
  out["create_result"]=str(pm.CreateProject("Guwahati_Meghalaya_Edit_Suite"))
  time.sleep(2)
  p2=pm.GetCurrentProject()
  out["current_after_create"]=p2.GetName() if p2 else None
  out["project_list"]=pm.GetProjectListInCurrentFolder()
except Exception as e: out["error"]=str(e); out["trace"]=traceback.format_exc()
open(r"C:\davinci ai\_VideoProductionStudio\03_DaVinci_Resolve\create_project_result.json","w",encoding="utf-8").write(json.dumps(out,indent=2))
print(json.dumps(out,indent=2))
