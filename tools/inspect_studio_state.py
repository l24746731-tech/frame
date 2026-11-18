import json
from pathlib import Path
W=Path(r"C:\davinci ai\_VideoProductionStudio")
A=json.loads((W/"01_Analysis"/"analysis_overview.json").read_text(encoding="utf-8"))
P=json.loads((W/"edit_plan.json").read_text(encoding="utf-8"))
R=json.loads((W/"render_results_partial.json").read_text(encoding="utf-8"))
M=json.loads((W/"makemyclip_project_results_partial.json").read_text(encoding="utf-8"))
print("ASSETS",A.get("asset_count"),"VIDEOS",A.get("video_count"),"PHOTOS",A.get("photo_count"),"VIDEO_MIN",A.get("total_video_duration_min"))
print("VIDEO_SOURCES")
for v in A.get("video_manifest",[]):
    print(v.get("filename"),"|",round(v.get("duration_s",0),1),"s |",v.get("width"),"x",v.get("height"),"|",v.get("video_codec"),"|",v.get("color_transfer"),"| rot",v.get("rotation"))
print("EDIT_PLANS",len(P))
for e in P:
    seg=e.get("segments",[])
    videos=[s["file"] for s in seg if s.get("kind")=="video"]
    photos=[s["file"] for s in seg if s.get("kind")=="photo"]
    dur=sum(float(s.get("duration",0)) for s in seg)
    print("EDIT",e["id"],"|",e.get("type"),"|",e.get("title"),"|",e.get("style"),"|",e.get("music"),"|",e.get("width"),"x",e.get("height"),"|",len(seg),"segments",len(videos),"video",len(photos),"photo","raw_dur",round(dur,1))
    print("  SOURCES:",", ".join(videos+photos))
print("RENDER_RESULTS")
for x in R: print(x)
print("MAKEMYCLIP")
for x in M: print(x)
print("OUTPUT_FILES")
for folder in [W/"06_Exports"/"Long_Films",W/"06_Exports"/"Shorts"]:
    for f in sorted(folder.glob("*")):
        if f.is_file(): print(f.name, round(f.stat().st_size/1024/1024,2),"MB")
