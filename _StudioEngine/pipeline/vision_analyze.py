from __future__ import annotations
import argparse,base64,json,requests,time
from pathlib import Path

ENGINE=Path(r"C:\davinci ai\_VideoProductionStudio\_StudioEngine")
OLLAMA="http://127.0.0.1:11434/api/chat"

def main():
    ap=argparse.ArgumentParser()
    ap.add_argument("--analysis",required=True)
    ap.add_argument("--model",default="qwen3.5:4b")
    ap.add_argument("--max-scenes",type=int,default=100)
    args=ap.parse_args()
    src=Path(args.analysis)
    data=json.loads(src.read_text(encoding="utf-8"))
    scenes=data.get("scenes",[])[:args.max_scenes]
    for idx,scene in enumerate(scenes,1):
        if scene.get("vision_status")=="complete": continue
        image=Path(scene["keyframe"])
        if not image.exists():
            scene["vision_status"]="missing_keyframe"; continue
        encoded=base64.b64encode(image.read_bytes()).decode("ascii")
        prompt=("You are a documentary cinematography analyst. Describe only visible evidence. "
          "Return one compact JSON object with keys: summary, subjects, environment, shot_type, "
          "camera_motion_visible, lighting, dominant_colors, composition, focus_quality, "
          "emotional_tone, story_tags, editing_recommendation, confidence. "
          "Do not infer location, identity, culture, or events beyond what is visible. "
          "Use arrays for subjects, dominant_colors and story_tags. Include a specific editing recommendation.")
        payload={"model":args.model,"stream":False,"format":"json","options":{"temperature":0.15},
          "messages":[{"role":"user","content":prompt,"images":[encoded]}]}
        try:
            r=requests.post(OLLAMA,json=payload,timeout=240)
            r.raise_for_status()
            result=r.json().get("message",{}).get("content","")
            scene["vision"]=json.loads(result)
            scene["vision_status"]="complete"
        except Exception as e:
            scene["vision_status"]="error"; scene["vision_error"]=str(e)[:500]
        print(f"[{idx}/{len(scenes)}] {scene['scene_id']} {scene['vision_status']}",flush=True)
        data["scenes"]=data.get("scenes",[])
        if idx%5==0:
            src.write_text(json.dumps(data,indent=2,ensure_ascii=False),encoding="utf-8")
    src.write_text(json.dumps(data,indent=2,ensure_ascii=False),encoding="utf-8")
    print("VISION_ANALYSIS_COMPLETE",sum(x.get("vision_status")=="complete" for x in scenes),"of",len(scenes),flush=True)

if __name__=="__main__":main()
