import asyncio,json,sqlite3,sys,time
from pathlib import Path
from datetime import datetime,timezone
AI=Path(r"C:\davinci ai\_VideoProductionStudio\_StudioEngine\AI_Director")
DB=Path(r"C:\davinci ai\_VideoProductionStudio\_StudioEngine\workspace\AI_Director\media_memory.sqlite3")
REPORT=Path(r"C:\davinci ai\_VideoProductionStudio\Morning\12_Reports\qwen3vl_travel_semantic_batch.json")
sys.path.insert(0,str(AI/"src"))
from aidirector.config import load_config
from aidirector.ai.providers.vision import OpenAICompatibleVisionProvider
from aidirector.ai.schemas import ImageInput,VisionContext,Provenance
from aidirector.memory.repository import MediaMemory
TARGETS=["IMG_3045.MOV","IMG_3063.MOV","IMG_3329.MOV"]
cfg=load_config(project_root=AI)
con=sqlite3.connect(DB);con.row_factory=sqlite3.Row
memory=MediaMemory(con)
assets=[]
for name in TARGETS:
 row=con.execute("select id,file_name from assets where file_name=? and kind='video'",(name,)).fetchone()
 if not row:continue
 asset=memory.get_asset(row["id"])
 candidates=[]
 for seg in memory.list_segments(asset.id):
  frames=memory.list_frames(seg.id)
  frames=[f for f in frames if Path(f.path).exists()]
  if not frames or seg.duration<2.0:continue
  tech=memory.get_technical_features(seg.id)
  sharp=tech.sharpness if tech and tech.sharpness is not None else 0.0
  clipped=tech.clipped_highlight_ratio if tech and tech.clipped_highlight_ratio is not None else 0.0
  # Prefer segments with valid technical data, long-enough shots and relatively high sharpness.
  score=(min(seg.duration,12.0)/12.0)*0.25 + min(max(sharp,0.0)/1000.0,1.0)*0.65 + (1.0-min(max(clipped,0.0),1.0))*0.1
  candidates.append((score,seg,frames))
 candidates.sort(key=lambda x:x[0],reverse=True)
 selected=None
 for item in candidates:
  if memory.get_semantic_annotation(item[1].id) is None:
   selected=item;break
 if selected:
  assets.append((asset,selected[1],selected[2],selected[0]))
con.close()
state={"started_at":datetime.now().astimezone().isoformat(),"model":cfg.models.vision.model,
 "json_mode":cfg.models.vision.extra.get("json_mode"),"targets":TARGETS,
 "selected":[{"asset":a.file_name,"segment":s.id,"duration":s.duration,"frame_count":len(fr),"score":round(score,4)} for a,s,fr,score in assets],
 "results":[]}
def save():REPORT.write_text(json.dumps(state,indent=2,ensure_ascii=False),encoding="utf-8")
save()
async def main():
 provider=OpenAICompatibleVisionProvider(cfg.models.vision)
 await provider.load()
 try:
  for idx,(asset,seg,frames,score) in enumerate(assets,1):
   start=time.time()
   # Use all up to three evenly spaced representative frames, not only the first frame.
   if len(frames)>3:
    inds=sorted(set([0,len(frames)//2,len(frames)-1]))
    frames=[frames[i] for i in inds]
   images=[ImageInput(path=Path(f.path),timestamp=f.timestamp) for f in frames]
   context=VisionContext(segment_id=seg.id,asset_name=asset.file_name,
     recorded_at=asset.metadata.creation_time,duration=seg.duration)
   row={"asset":asset.file_name,"segment_id":seg.id,"duration":seg.duration,
        "frames":[{"path":str(x.path),"timestamp":x.timestamp} for x in images],
        "score":score,"started_at":datetime.now().astimezone().isoformat()}
   try:
    analysis=await provider.analyze_segment(images,context)
    provenance=Provenance(provider=f"openai-compatible:{cfg.models.vision.model}",
       model=cfg.models.vision.model,prompt_version=getattr(provider,"prompt_version","vision-v1"),
       analysis_color_transform=memory.get_color_transform_id(asset.id,"analysis"),
       created_at=datetime.now(timezone.utc).isoformat())
    memory.save_semantic_annotation(seg.id,analysis,provenance)
    check=memory.get_semantic_annotation(seg.id)
    if check is None or check.model_dump()!=analysis.model_dump():
     raise RuntimeError("annotation read-back mismatch")
    row.update({"status":"PASS","seconds":round(time.time()-start,1),"analysis":analysis.model_dump(),
       "provenance":provenance.model_dump(),"readback_verified":True})
   except Exception as e:
    row.update({"status":"FAILED","seconds":round(time.time()-start,1),"error":repr(e)})
   state["results"].append(row);state["completed_segments"]=len(state["results"])
   state["completed_at"]=datetime.now().astimezone().isoformat()
   save()
 finally:
  await provider.unload()
asyncio.run(main())
state["semantic_annotations_total"]=con.execute("select count(*) from semantic_annotations").fetchone()[0]
state["finished_at"]=datetime.now().astimezone().isoformat()
save()
print(json.dumps(state,indent=2,ensure_ascii=False,default=str)[:24000])
