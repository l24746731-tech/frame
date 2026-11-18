from __future__ import annotations
import argparse,json,statistics
from pathlib import Path

def main():
    ap=argparse.ArgumentParser()
    ap.add_argument("--analysis",required=True)
    ap.add_argument("--seconds",type=float,default=180)
    args=ap.parse_args()
    source=Path(args.analysis); data=json.loads(source.read_text(encoding="utf-8"))
    scenes=data.get("scenes",[])
    valid=[s for s in scenes if s.get("duration_s",0)>=1.5 and s.get("keyframe") and Path(s["keyframe"]).exists()]
    def score(s):
        q=float(s.get("technical_score",50))
        v=s.get("vision",{})
        confidence=float(v.get("confidence",0.5) or 0.5)*100
        return round(q*.65+confidence*.35,1)
    valid.sort(key=lambda x:(x["source"],x["start_s"]))
    # Select broadly across the chronology rather than taking only the first high-scoring shots.
    buckets={}
    for s in valid: buckets.setdefault(s["source"],[]).append(s)
    selected=[]
    per_file=max(1,round(args.seconds/max(8,len(valid))))
    for _,group in buckets.items():
        group.sort(key=score,reverse=True)
        selected.extend(group[:max(1,min(3,per_file))])
    selected.sort(key=lambda x:(x.get("vision",{}).get("story_tags",[""])[0] if x.get("vision") else "",x["source"],x["start_s"]))
    target=max(1,args.seconds)
    timeline=[]; cursor=0.0
    for i,s in enumerate(selected):
        if cursor>=target: break
        dur=min(float(s["duration_s"]),max(3.0,min(8.0,target-cursor)))
        if dur<2: break
        vision=s.get("vision",{})
        timeline.append({"order":len(timeline)+1,"source":s["source"],"source_in":s["start_s"],
          "source_out":round(s["start_s"]+dur,3),"timeline_in":round(cursor,3),
          "duration":round(dur,3),"track":"V1","transition":"cut",
          "scene_id":s["scene_id"],"technical_score":s.get("technical_score"),
          "story_tags":vision.get("story_tags",[]),"visual_summary":vision.get("summary",""),
          "editorial_note":vision.get("editing_recommendation","Review shot manually."),
          "approval_required":True})
        cursor+=dur
    plans=[]
    directions=[
      ("01_Cinematic_Documentary","Cinematic travel documentary","establishing, scenic, human moments, journey, reflective ending","measured, intentional, natural sound"),
      ("02_Adventure_Cut","Adventure travel film","movement, roads, action, scale, discovery","dynamic pacing, impacts, rhythmic cuts"),
      ("03_Emotional_Memories","Emotional travel story","people, details, candid moments, atmosphere","longer holds, restrained music, natural ambience"),
      ("04_Luxury_Travel","Luxury travel film","clean compositions, architecture, landscapes, detail","slow confident pacing, elegant titles"),
      ("05_Fast_Adventure","Fast-paced adventure montage","movement, strong visual changes, high-energy scenes","short cuts, beat-led timing, restrained effects")
    ]
    for name,title,logic,pacing in directions:
      plans.append({"id":name,"title":title,"direction":logic,"pacing":pacing,
        "sequence":timeline,"requires_human_review":True,
        "note":"This is a proposed EDL derived from scene metadata. It is not an executed Resolve timeline."})
    out=source.parent/"edit_decision_lists"
    out.mkdir(exist_ok=True)
    for plan in plans:(out/(plan["id"]+".json")).write_text(json.dumps(plan,indent=2,ensure_ascii=False),encoding="utf-8")
    print("EDL_PLANS_CREATED",len(plans), "selected scenes",len(timeline),"timeline seconds",round(cursor,1),flush=True)
    print(str(out),flush=True)

if __name__=="__main__":main()
