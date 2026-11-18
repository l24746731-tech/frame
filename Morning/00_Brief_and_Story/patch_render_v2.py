from pathlib import Path
p=Path(r'C:\davinci ai\_VideoProductionStudio\tools\render_travel_edits.py')
out=Path(r'C:\davinci ai\_VideoProductionStudio\Morning\00_Brief_and_Story\render_morning_v2.py')
s=p.read_text(encoding='utf-8')
s=s.replace('OUT_LONG=WORK/"06_Exports"/"Long_Films"','OUT_LONG=WORK/"Morning"/"09_Exports"/"FFmpeg_StudioEngine"/"Longform_16x9"',1)
s=s.replace('OUT_SHORT=WORK/"06_Exports"/"Shorts"','OUT_SHORT=WORK/"Morning"/"09_Exports"/"FFmpeg_StudioEngine"/"Shorts_9x16"',1)
s=s.replace('TITLES=WORK/"08_Deliverables"/"titles"','TITLES=WORK/"Morning"/"08_Captions_and_Graphics"/"titles"',1)
s=s.replace('LUTDIR=WORK/"07_Project_Files"/"LUTs"','LUTDIR=WORK/"Morning"/"05_VFX_and_Generative"/"Creative_LUTs"',1)
s=s.replace('LOGS=WORK/"logs"','LOGS=WORK/"Morning"/"12_Reports"/"ffmpeg_render_logs"',1)
a=s.index('    # Scale to destination.')
b=s.index('    if seg["kind"]=="photo":',a)
replacement='''    # Full-bleed V2 crop: no blurred duplicate background or undersized inset.\n    layout=f"scale={W}:{H}:force_original_aspect_ratio=increase,crop={W}:{H}"\n'''
s=s[:a]+replacement+s[b:]
needle='            s["meta"]=m\n            if s["start"]<0 or s["start"]>=m["duration"]-0.1:'
insert='            s["meta"]=m\n            if edit["type"]=="long" and (m["width"]/max(1,m["height"])) < 1.0:\n                dropped.append({"segment":s,"reason":"portrait video reserved for vertical/social edits"}); continue\n            if s["start"]<0 or s["start"]>=m["duration"]-0.1:'
if needle not in s: raise SystemExit('portrait skip anchor missing')
s=s.replace(needle,insert,1)
needle='    make_luts()\n    (WORK/"edit_plan.json").write_text(json.dumps(EDITS,indent=2,ensure_ascii=False),encoding="utf-8")'
insert='    make_luts()\n    for e in EDITS: e["crossfade"] = 0.22 if e["type"] == "long" else 0.14\n    (WORK/"Morning"/"00_Brief_and_Story"/"morning_edit_plan_v2.json").write_text(json.dumps(EDITS,indent=2,ensure_ascii=False),encoding="utf-8")'
if needle not in s: raise SystemExit('crossfade anchor missing')
s=s.replace(needle,insert,1)
s=s.replace('(WORK/"render_results_partial.json")','(WORK/"Morning"/"12_Reports"/"render_results_partial_v2.json")')
s=s.replace('(WORK/"render_results.json")','(WORK/"Morning"/"12_Reports"/"render_results_v2.json")')
out.parent.mkdir(parents=True,exist_ok=True); out.write_text(s,encoding='utf-8')
print('CREATED',out,'full_bleed_crop=True','portrait_video_excluded_from_landscape=True','crossfade=0.22/0.14')