from __future__ import annotations
import argparse,json,subprocess
from pathlib import Path
from faster_whisper import WhisperModel

def main():
    ap=argparse.ArgumentParser()
    ap.add_argument("--media",required=True)
    ap.add_argument("--model",default="small")
    ap.add_argument("--device",default="cpu",choices=["cpu","cuda"])
    ap.add_argument("--compute-type",default="int8")
    args=ap.parse_args()
    media=Path(args.media); out=Path(r"C:\davinci ai\_VideoProductionStudio\_StudioEngine\workspace\transcripts")
    out.mkdir(parents=True,exist_ok=True)
    model=WhisperModel(args.model,device=args.device,compute_type=args.compute_type)
    segments,info=model.transcribe(str(media),beam_size=5,vad_filter=True)
    rows=[]
    for seg in segments:
        rows.append({"start":round(seg.start,3),"end":round(seg.end,3),"text":seg.text.strip()})
    result={"media":str(media),"language":info.language,"language_probability":info.language_probability,
      "segments":rows}
    dest=out/(media.stem+".json");dest.write_text(json.dumps(result,indent=2,ensure_ascii=False),encoding="utf-8")
    print("TRANSCRIPT",dest,"segments",len(rows),flush=True)

if __name__=="__main__":main()
